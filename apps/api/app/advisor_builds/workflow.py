from __future__ import annotations

import json
import re
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from urllib import error, request

from app.agent_runtime.artifacts import ArtifactStore
from app.agent_runtime.schemas import RuntimeContext, RuntimeStep
from app.llm.client import create_llm_client, get_setting

from .darwin_lite import evaluate_skill_markdown, optimize_skill_markdown
from .distillation import distill_slot_results
from .parallel_research import run_parallel_slot_research
from .research_executor import execute_research_plan
from .profile import clean_string_list, fallback_profile, normalize_profile
from .prompts import build_profile_messages, build_repair_messages, build_skill_messages
from .research import (
    build_research_sources,
    build_research_summary,
    classify_advisor_request,
    normalize_research_mode,
)
from .research_planner import build_research_plan
from .research_synthesizer import synthesize_research_assets
from .schemas import AdvisorBuildSource, AdvisorBuildValidation
from .skill_sanitizer import sanitize_skill_markdown
from .slot_planner import build_slot_plan
from .source_ingest import build_source_manifest
from .validator import validate_skill


MAX_SOURCE_CHARS = 6000


def create_advisor_build_steps(
    *,
    store: ArtifactStore,
    template_path: Path,
    extraction_framework_path: Path,
    max_source_chars: int = MAX_SOURCE_CHARS,
) -> list[RuntimeStep]:
    workflow = AdvisorBuildWorkflow(
        store=store,
        template_path=template_path,
        extraction_framework_path=extraction_framework_path,
        max_source_chars=max_source_chars,
    )
    return [
        RuntimeStep(name="intake", handler=workflow.intake),
        RuntimeStep(name="source_ingest", handler=workflow.source_ingest),
        RuntimeStep(name="advisor_classify", handler=workflow.advisor_classify),
        RuntimeStep(name="research_plan", handler=workflow.research_plan),
        RuntimeStep(name="parallel_research", handler=workflow.parallel_research),
        RuntimeStep(name="research_summarize", handler=workflow.research_summarize),
        RuntimeStep(name="distill", handler=workflow.distill),
        RuntimeStep(name="profile_generate", handler=workflow.profile_generate),
        RuntimeStep(name="synthesize_skill", handler=workflow.synthesize_skill),
        RuntimeStep(name="validate", handler=workflow.validate),
    ]


class AdvisorBuildWorkflow:
    def __init__(
        self,
        *,
        store: ArtifactStore,
        template_path: Path,
        extraction_framework_path: Path,
        max_source_chars: int,
    ) -> None:
        self.store = store
        self.template_path = template_path
        self.extraction_framework_path = extraction_framework_path
        self.max_source_chars = max_source_chars

    def intake(self, context: RuntimeContext) -> None:
        self.store.append_event(
            context.build_id,
            "intake",
            "正在整理顾问定位和使用场景。",
        )
        self._collect_sources(
            context.build_id,
            context.job.request.get("reference_urls", []),
        )

    def source_ingest(self, context: RuntimeContext) -> None:
        manifest = build_source_manifest(
            context.job.request,
            max_text_chars=self.max_source_chars,
        )
        self.store.write_artifact_json(context.build_id, "source-manifest.json", manifest)
        self.store.append_event(
            context.build_id,
            "source_ingest",
            f"已整理本地来源清单：{len(manifest.get('items', []))} 项。",
        )

    def advisor_classify(self, context: RuntimeContext) -> None:
        mode = classify_advisor_request(context.job.request)
        self.store.write_artifact_text(context.build_id, "advisor-mode.txt", mode)
        self.store.append_event(
            context.build_id,
            "advisor_classify",
            f"已完成顾问分类：{mode}。",
        )

    def research_plan(self, context: RuntimeContext) -> None:
        advisor_type = self._read_advisor_mode(context.build_id)
        source_manifest = self._read_source_manifest(context.build_id)
        slot_plan = build_slot_plan(advisor_type, context.job.request, source_manifest)
        self.store.write_artifact_json(context.build_id, "slot-plan.json", slot_plan)
        plan = build_research_plan(context.job.request)
        self.store.write_artifact_json(context.build_id, "research-plan.json", plan)
        self.store.append_event(
            context.build_id,
            "research_plan",
            f"已生成研究计划：{plan['advisorType']}。",
        )

    def parallel_research(self, context: RuntimeContext) -> None:
        self.store.append_event(
            context.build_id,
            "parallel_research",
            "正在执行来源检索、结构化抽取，并生成兼容现有预览的研究摘要。",
        )
        plan = self._read_research_plan(context.build_id)
        mode = self._read_advisor_mode(context.build_id, plan=plan)
        slot_plan = self._read_slot_plan(context.build_id)
        source_manifest = self._read_source_manifest(context.build_id)
        if isinstance(source_manifest, dict):
            source_manifest = {**source_manifest, "advisorType": mode}
        sources = self._read_collected_sources(context.build_id)
        executor_sources: list[dict[str, object]] = []
        extractions: list[dict[str, object]] = []
        try:
            parallel_result = run_parallel_slot_research(
                build_dir=self.store.build_dir(context.build_id),
                slot_plan=slot_plan,
                source_manifest=source_manifest,
                request_payload=context.job.request,
            )
        except Exception as exc:
            parallel_result = {"completedSlots": [], "degradedSlots": [], "items": []}
            self.store.append_event(
                context.build_id,
                "parallel_research_degraded",
                f"实时检索暂时不可用，已降级为本地研究摘要：{exc}",
            )
        else:
            slot_items = (
                parallel_result.get("items")
                if isinstance(parallel_result, dict) and isinstance(parallel_result.get("items"), list)
                else []
            )
            executor_sources, extractions = _collect_parallel_slot_outputs(slot_items)
            if not executor_sources and not extractions:
                try:
                    executor_result = execute_research_plan(context.job.request, plan)
                except Exception as exc:
                    self.store.append_event(
                        context.build_id,
                        "parallel_research_degraded",
                        f"实时检索暂时不可用，已降级为本地研究摘要：{exc}",
                    )
                else:
                    executor_sources = (
                        executor_result.get("sources")
                        if isinstance(executor_result, dict)
                        and isinstance(executor_result.get("sources"), list)
                        else []
                    )
                    extractions = (
                        executor_result.get("extractions")
                        if isinstance(executor_result, dict)
                        and isinstance(executor_result.get("extractions"), list)
                        else []
                    )
            degraded_slots = (
                parallel_result.get("degradedSlots")
                if isinstance(parallel_result, dict)
                and isinstance(parallel_result.get("degradedSlots"), list)
                else []
            )
            if degraded_slots:
                self.store.append_event(
                    context.build_id,
                    "parallel_research_degraded",
                    f"部分研究槽位降级完成：{', '.join(str(item) for item in degraded_slots)}。",
                )
        research_sources = build_research_sources(
            context.job.request,
            mode=mode,
            collected_sources=sources,
            executor_sources=executor_sources,
        )
        self.store.write_artifact_json(
            context.build_id,
            "research-sources.json",
            research_sources,
        )
        self.store.write_artifact_json(
            context.build_id,
            "research-extractions.json",
            extractions,
        )

    def research_summarize(self, context: RuntimeContext) -> None:
        self.store.append_event(
            context.build_id,
            "research_summarize",
            "正在归并研究抽取结果并计算研究质量评分。",
        )
        plan = self._read_research_plan(context.build_id)
        mode = self._read_advisor_mode(context.build_id, plan=plan)
        sources = self._read_research_sources_payload(context.build_id)
        extractions = self._read_research_extractions(context.build_id)
        result = synthesize_research_assets(
            plan=plan,
            sources=sources,
            extractions=extractions,
            request_payload=context.job.request,
        )
        self.store.write_artifact_json(
            context.build_id,
            "research-signals.json",
            result["signals"],
        )
        self.store.write_artifact_json(
            context.build_id,
            "research-score.json",
            result["score"],
        )
        self.store.write_artifact_text(
            context.build_id,
            "research-summary.md",
            build_research_summary(
                context.job.request,
                mode=mode,
                sources=sources,
                research_signals=result["signals"],
                research_score=result["score"],
            ),
        )

    def distill(self, context: RuntimeContext) -> None:
        advisor_type = self._read_advisor_mode(context.build_id)
        slot_results = self._read_slot_results(context.build_id)
        slot_summary = build_slot_summary(slot_results)
        distillation_summary = distill_slot_results(advisor_type, slot_results)
        self.store.write_artifact_json(context.build_id, "slot-summary.json", slot_summary)
        self.store.write_artifact_json(
            context.build_id,
            "distillation-summary.json",
            distillation_summary,
        )
        self.store.append_event(
            context.build_id,
            "distill",
            "已生成研究摘要与质量评分，准备提炼为顾问画像。",
        )

    def research_extract(self, context: RuntimeContext) -> None:
        self.parallel_research(context)

    def research_synthesize(self, context: RuntimeContext) -> None:
        self.research_summarize(context)

    def profile_generate(self, context: RuntimeContext) -> None:
        self.store.append_event(
            context.build_id,
            "profile_generate",
            "正在生成顾问路由画像。",
        )
        research_summary = self.store.read_artifact_text(
            context.build_id,
            "research-summary.md",
        ) or ""
        distillation_summary = self._safe_read_artifact_json(
            context.build_id,
            "distillation-summary.json",
        )
        research_signals = self._read_research_signals(context.build_id)
        research_score = self._read_research_score(context.build_id)
        research_sources = self._read_research_sources_payload(context.build_id)
        profile = generate_profile(
            context.job.request,
            research_summary,
            research_signals,
            research_score,
            research_sources,
            distillation_summary=(
                distillation_summary if isinstance(distillation_summary, dict) else None
            ),
        )
        self.store.write_artifact_json(context.build_id, "profile.json", profile)

    def synthesize_skill(self, context: RuntimeContext) -> None:
        self.store.append_event(
            context.build_id,
            "synthesize_skill",
            "正在生成可发布的 SKILL.md。",
        )
        research_summary = self.store.read_artifact_text(
            context.build_id,
            "research-summary.md",
        ) or ""
        distillation_summary = self._safe_read_artifact_json(
            context.build_id,
            "distillation-summary.json",
        )
        research_signals = self._read_research_signals(context.build_id)
        research_score = self._read_research_score(context.build_id)
        research_sources = self._read_research_sources_payload(context.build_id)
        profile = self.store.read_artifact_json(context.build_id, "profile.json") or {}
        fallback_messages: list[str] = []
        skill_markdown = generate_skill_markdown(
            slug=context.job.slug,
            request_payload=context.job.request,
            research_summary=research_summary,
            research_signals=research_signals,
            research_score=research_score,
            research_sources=research_sources,
            profile=profile,
            distillation_summary=(
                distillation_summary if isinstance(distillation_summary, dict) else None
            ),
            template_path=self.template_path,
            extraction_framework_path=self.extraction_framework_path,
            on_fallback=fallback_messages.append,
        )
        if fallback_messages:
            warning = fallback_messages[0]
            profile = profile_with_quality_warning(profile, warning)
            self.store.write_artifact_json(context.build_id, "profile.json", profile)
            self.store.append_event(
                context.build_id,
                "synthesize_skill_fallback",
                warning,
            )
        skill_markdown, darwin_report = self._run_darwin_lite(
            build_id=context.build_id,
            slug=context.job.slug,
            request_payload=context.job.request,
            research_summary=research_summary,
            research_signals=research_signals,
            research_score=research_score,
            research_sources=research_sources,
            profile=profile,
            skill_markdown=skill_markdown,
        )
        if darwin_report:
            self.store.write_artifact_json(context.build_id, "darwin-lite.json", darwin_report)
        sanitized_markdown = sanitize_skill_markdown(skill_markdown)
        if sanitized_markdown != skill_markdown:
            skill_markdown = sanitized_markdown
            self.store.append_event(
                context.build_id,
                "sanitize_skill",
                "已清理开场示例中的抓取残留与噪音文案。",
            )
        self.store.write_artifact_text(context.build_id, "SKILL.md", skill_markdown)

    def validate(self, context: RuntimeContext) -> None:
        profile = self.store.read_artifact_json(context.build_id, "profile.json") or {}
        skill_markdown = self.store.read_artifact_text(context.build_id, "SKILL.md") or ""
        validation = validate_skill(skill_markdown, profile, slug=context.job.slug)
        if not validation.ok:
            self.store.append_event(
                context.build_id,
                "repair",
                "结构校验发现问题，正在尝试自动修复。",
            )
            skill_markdown = repair_skill_markdown(
                slug=context.job.slug,
                skill_markdown=skill_markdown,
                validation=validation,
                request_payload=context.job.request,
                profile=profile,
            )
            self.store.write_artifact_text(context.build_id, "SKILL.md", skill_markdown)
            validation = validate_skill(skill_markdown, profile, slug=context.job.slug)

        merged_warnings = merge_quality_warnings(
            validation.warnings,
            profile.get("qualityWarnings") if isinstance(profile, dict) else [],
        )
        validation = validation.model_copy(
            update={"warnings": merged_warnings}
        )
        if isinstance(profile, dict):
            profile = {**profile, "qualityWarnings": merged_warnings}
            self.store.write_artifact_json(context.build_id, "profile.json", profile)
        self.store.write_artifact_json(
            context.build_id,
            "validation.json",
            validation.model_dump(),
        )
        if not validation.ok:
            self.store.set_job_state(
                context.build_id,
                status="failed",
                current_step="failed",
                error="生成结果没有通过结构校验，请调整输入后重试。",
            )
            self.store.append_event(
                context.build_id,
                "failed",
                "生成结果没有通过结构校验，请调整输入后重试。",
            )
            return

        self.store.set_job_state(
            context.build_id,
            status="needs_review",
            current_step="ready_for_review",
        )
        self.store.append_event(
            context.build_id,
            "ready_for_review",
            "顾问草稿已生成，可以预览并发布。",
        )

    def _run_darwin_lite(
        self,
        *,
        build_id: str,
        slug: str,
        request_payload: dict[str, object],
        research_summary: str,
        research_signals: dict[str, object] | None,
        research_score: dict[str, object] | None,
        research_sources: list[dict[str, object]] | None,
        profile: dict[str, object],
        skill_markdown: str,
    ) -> tuple[str, dict[str, object] | None]:
        enabled = (
            str(get_setting("ADVISOR_DARWIN_LITE_ENABLED", "true") or "true").strip().lower()
            != "false"
        )
        if not enabled:
            return skill_markdown, None

        baseline_report = evaluate_skill_markdown(
            skill_markdown,
            slug=slug,
            profile=profile,
        )
        threshold = int(get_setting("ADVISOR_DARWIN_LITE_MIN_SCORE", "78") or "78")
        provider = (get_setting("LLM_PROVIDER", "stub") or "stub").lower()
        report: dict[str, object] = {
            "enabled": True,
            "threshold": threshold,
            "provider": provider,
            "before": baseline_report,
            "attempted": False,
            "applied": False,
        }

        if provider == "stub" or baseline_report["overallScore"] >= threshold:
            return skill_markdown, report

        self.store.append_event(
            build_id,
            "darwin_optimize",
            (
                "Darwin Lite 已发现当前顾问 Skill 仍偏泛化，"
                f"静态评分 {baseline_report['overallScore']}/100，正在按低分项做一次定向增强。"
            ),
        )
        report["attempted"] = True

        try:
            optimized_markdown, optimization_report = optimize_skill_markdown(
                skill_markdown=skill_markdown,
                slug=slug,
                request_payload=request_payload,
                profile=profile,
                research_summary=research_summary,
                research_signals=research_signals,
                research_score=research_score,
                research_sources=research_sources,
                baseline_report=baseline_report,
                model_override=(
                    get_setting("ADVISOR_DARWIN_LITE_MODEL")
                    or get_setting("ADVISOR_CREATION_MODEL")
                    or None
                ),
            )
        except Exception as exc:
            report["error"] = str(exc)
            self.store.append_event(
                build_id,
                "darwin_optimize_skipped",
                f"Darwin Lite 优化未保留：{exc}",
            )
            return skill_markdown, report

        report.update(optimization_report)
        if optimization_report.get("applied"):
            after = optimization_report.get("after") or {}
            self.store.append_event(
                build_id,
                "darwin_optimize_applied",
                (
                    "Darwin Lite 已增强顾问 Skill，"
                    f"静态评分从 {baseline_report['overallScore']}/100 提升到 "
                    f"{after.get('overallScore', baseline_report['overallScore'])}/100。"
                ),
            )
            return optimized_markdown, report

        reason = str(optimization_report.get("reason") or "未通过保留条件")
        self.store.append_event(
            build_id,
            "darwin_optimize_skipped",
            f"Darwin Lite 未保留优化结果：{reason}。",
        )
        return skill_markdown, report

    def _collect_sources(
        self,
        build_id: str,
        urls: object,
    ) -> list[AdvisorBuildSource]:
        self.store.set_job_state(
            build_id,
            status="running",
            current_step="source_collect",
        )
        self.store.append_event(build_id, "source_collect", "正在读取参考链接。")
        records: list[AdvisorBuildSource] = []
        url_values = urls if isinstance(urls, list) else []
        for raw_url in url_values:
            url = str(raw_url)
            try:
                text = fetch_url_text(url, max_source_chars=self.max_source_chars)
                records.append(
                    AdvisorBuildSource(
                        url=url,
                        title=extract_title_from_html(text),
                        summary=compact_text(text)[:900],
                        status="ok",
                    )
                )
            except Exception as exc:
                records.append(
                    AdvisorBuildSource(
                        url=url,
                        title=None,
                        summary=f"读取失败：{exc}",
                        status="failed",
                    )
                )
        self.store.write_sources(
            build_id,
            [record.model_dump() for record in records],
        )
        return records

    def _read_advisor_mode(
        self,
        build_id: str,
        *,
        plan: dict[str, object] | None = None,
    ) -> str:
        mode = (self.store.read_artifact_text(build_id, "advisor-mode.txt") or "").strip()
        if mode in {"public_figure", "known_topic_or_brand", "custom_or_fictional"}:
            return mode
        if isinstance(plan, dict):
            return normalize_research_mode(plan.get("advisorType"))
        return "custom_or_fictional"

    def _read_research_plan(self, build_id: str) -> dict[str, object]:
        try:
            payload = self.store.read_artifact_json(build_id, "research-plan.json")
        except (json.JSONDecodeError, OSError, ValueError, TypeError):
            return {}
        return payload if isinstance(payload, dict) else {}

    def _read_source_manifest(self, build_id: str) -> dict[str, object]:
        payload = self._safe_read_artifact_json(build_id, "source-manifest.json")
        return payload if isinstance(payload, dict) else {}

    def _read_slot_plan(self, build_id: str) -> dict[str, object]:
        payload = self._safe_read_artifact_json(build_id, "slot-plan.json")
        return payload if isinstance(payload, dict) else {}

    def _read_slot_results(self, build_id: str) -> dict[str, dict[str, object]]:
        slot_plan = self._read_slot_plan(build_id)
        slots = slot_plan.get("slots") if isinstance(slot_plan, dict) else None
        slot_keys: list[str] = []
        if isinstance(slots, list):
            slot_keys = [
                str(slot.get("key") or "").strip()
                for slot in slots
                if isinstance(slot, dict) and str(slot.get("key") or "").strip()
            ]
        slot_results_dir = self.store.build_dir(build_id) / "slot-results"
        if slot_results_dir.exists():
            for path in sorted(slot_results_dir.glob("*.json")):
                if path.stem not in slot_keys:
                    slot_keys.append(path.stem)

        results: dict[str, dict[str, object]] = {}
        for slot_key in slot_keys:
            payload = self._safe_read_slot_result(build_id, slot_key)
            if isinstance(payload, dict):
                results[slot_key] = payload
                continue
            results[slot_key] = {
                "slot": slot_key,
                "status": "degraded",
                "error": "slot result missing or unreadable",
                "highlights": [],
                "sources": [],
                "extractions": [],
            }
        return results

    def _read_collected_sources(self, build_id: str) -> list[AdvisorBuildSource]:
        payload = self.store.read_sources(build_id) or []
        if not isinstance(payload, list):
            return []
        return [AdvisorBuildSource.model_validate(item) for item in payload]

    def _read_research_signals(self, build_id: str) -> dict[str, object]:
        payload = self._safe_read_artifact_json(build_id, "research-signals.json")
        return payload if isinstance(payload, dict) else {}

    def _read_research_score(self, build_id: str) -> dict[str, object]:
        payload = self._safe_read_artifact_json(build_id, "research-score.json")
        return payload if isinstance(payload, dict) else {}

    def _read_research_sources_payload(self, build_id: str) -> list[dict[str, object]]:
        payload = self._safe_read_artifact_json(build_id, "research-sources.json")
        if not isinstance(payload, list):
            return []
        return [item for item in payload if isinstance(item, dict)]

    def _read_research_extractions(self, build_id: str) -> list[dict[str, object]]:
        payload = self._safe_read_artifact_json(build_id, "research-extractions.json")
        if not isinstance(payload, list):
            return []
        return [item for item in payload if isinstance(item, dict)]

    def _safe_read_artifact_json(self, build_id: str, name: str) -> object:
        try:
            return self.store.read_artifact_json(build_id, name)
        except (json.JSONDecodeError, OSError, ValueError, TypeError):
            return None

    def _safe_read_slot_result(self, build_id: str, slot_key: str) -> object:
        path = self.store.build_dir(build_id) / "slot-results" / f"{slot_key}.json"
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError, ValueError, TypeError):
            return None


def fetch_url_text(url: str, *, max_source_chars: int = MAX_SOURCE_CHARS) -> str:
    if not url.startswith(("http://", "https://")):
        raise ValueError("Only http and https URLs are supported.")
    http_request = request.Request(
        url,
        headers={"User-Agent": "ai-consult-agent/0.1"},
        method="GET",
    )
    with request.urlopen(http_request, timeout=10) as response:
        content_type = response.headers.get("content-type", "")
        if (
            "text" not in content_type
            and "html" not in content_type
            and "json" not in content_type
        ):
            raise ValueError(f"Unsupported content type: {content_type}")
        return response.read(max_source_chars).decode("utf-8", errors="replace")


def extract_title_from_html(text: str) -> str | None:
    match = re.search(r"<title[^>]*>(?P<title>.*?)</title>", text, flags=re.I | re.S)
    if not match:
        return None
    return compact_text(match.group("title"))[:120]


def compact_text(text: str) -> str:
    without_tags = re.sub(
        r"<script[\s\S]*?</script>|<style[\s\S]*?</style>",
        " ",
        text,
        flags=re.I,
    )
    without_tags = re.sub(r"<[^>]+>", " ", without_tags)
    return re.sub(r"\s+", " ", without_tags).strip()

def generate_profile(
    request_payload: dict[str, object],
    research_summary: str,
    research_signals: dict[str, object] | None = None,
    research_score: dict[str, object] | None = None,
    research_sources: list[dict[str, object]] | None = None,
    distillation_summary: dict[str, object] | None = None,
) -> dict[str, object]:
    provider = (get_setting("LLM_PROVIDER", "stub") or "stub").lower()
    if provider == "stub":
        return fallback_profile(
            request_payload,
            research_signals,
            research_score,
            distillation_summary,
        )

    try:
        result = create_llm_client(
            model_override=get_setting("ADVISOR_CREATION_MODEL") or None
        ).generate(
            build_profile_messages(
                request_payload,
                research_summary,
                research_signals,
                research_score,
                research_sources,
                distillation_summary,
            )
        )
        parsed = extract_json_object(result.answer)
        return normalize_profile(
            parsed,
            request_payload,
            research_signals,
            research_score,
            distillation_summary,
        )
    except Exception:
        return fallback_profile(
            request_payload,
            research_signals,
            research_score,
            distillation_summary,
        )


def generate_skill_markdown(
    *,
    slug: str,
    request_payload: dict[str, object],
    research_summary: str,
    research_signals: dict[str, object] | None,
    research_score: dict[str, object] | None,
    research_sources: list[dict[str, object]] | None,
    profile: dict[str, object],
    distillation_summary: dict[str, object] | None = None,
    template_path: Path,
    extraction_framework_path: Path,
    on_fallback: Callable[[str], None] | None = None,
) -> str:
    provider = (get_setting("LLM_PROVIDER", "stub") or "stub").lower()
    if provider == "stub":
        return fallback_skill_markdown(
            slug,
            request_payload,
            research_summary,
            research_signals,
            research_score,
            research_sources,
            profile,
            distillation_summary,
        )

    template = template_path.read_text(encoding="utf-8") if template_path.exists() else ""
    extraction = (
        extraction_framework_path.read_text(encoding="utf-8")[:4000]
        if extraction_framework_path.exists()
        else ""
    )
    client = create_llm_client(
        model_override=get_setting("ADVISOR_CREATION_MODEL") or None
    )
    messages = build_skill_messages(
        slug=slug,
        request_payload=request_payload,
        research_summary=research_summary,
        research_signals=research_signals,
        research_score=research_score,
        research_sources=research_sources,
        profile=profile,
        distillation_summary=distillation_summary,
        template=template,
        extraction=extraction,
    )
    try:
        result = client.generate(messages)
    except Exception as exc:
        if not _is_recoverable_skill_generation_error(exc):
            raise
        if on_fallback:
            on_fallback(
                "模型生成顾问内容超时或暂时不可用，已改用基础模板生成草稿。"
                "你可以先预览发布，之后再补充资料优化。"
            )
        return fallback_skill_markdown(
            slug,
            request_payload,
            research_summary,
            research_signals,
            research_score,
            research_sources,
            profile,
            distillation_summary,
        )

    content = strip_markdown_fence(result.answer)
    if not content.startswith("---"):
        if on_fallback:
            on_fallback(
                "模型返回的顾问内容结构不完整，已改用基础模板生成草稿。"
                "你可以先预览发布，之后再补充资料优化。"
            )
        return fallback_skill_markdown(
            slug,
            request_payload,
            research_summary,
            research_signals,
            research_score,
            research_sources,
            profile,
            distillation_summary,
        )
    return content


def _is_recoverable_skill_generation_error(exc: Exception) -> bool:
    if isinstance(exc, (TimeoutError, ConnectionError, error.URLError)):
        return True
    if isinstance(exc, ValueError):
        message = str(exc)
        match = re.match(
            r"^LLM provider request failed with status (?P<status>\d{3})(?:\D|$)",
            message,
        )
        if not match:
            return False
        status_code = int(match.group("status"))
        return status_code == 429 or 500 <= status_code < 600
    return False


def profile_with_quality_warning(
    profile: dict[str, object],
    warning: str,
) -> dict[str, object]:
    existing = profile.get("qualityWarnings", [])
    warnings = [
        str(item).strip()
        for item in existing
        if str(item).strip()
    ] if isinstance(existing, list) else []
    if warning not in warnings:
        warnings.append(warning)
    return {**profile, "qualityWarnings": warnings}


def merge_quality_warnings(*warning_groups: object) -> list[str]:
    merged: list[str] = []
    for group in warning_groups:
        if not isinstance(group, list):
            continue
        for item in group:
            warning = str(item).strip()
            if warning and warning not in merged:
                merged.append(warning)
    return merged


def fallback_skill_markdown(
    slug: str,
    request_payload: dict[str, object],
    research_summary: str,
    research_signals: dict[str, object] | None,
    research_score: dict[str, object] | None,
    research_sources: list[dict[str, object]] | None,
    profile: dict[str, object],
    distillation_summary: dict[str, object] | None = None,
) -> str:
    name = str(request_payload.get("name") or "自建顾问")
    focus = str(request_payload.get("focus") or "复杂问题分析")
    use_case = str(request_payload.get("use_case") or "帮助用户形成清晰判断和下一步行动")
    notes = str(request_payload.get("notes") or "保持自然、直接、可执行的对话风格")
    expertise = clean_string_list(profile.get("expertise"), limit=4)
    signature_beliefs = clean_string_list(
        (distillation_summary or {}).get("coreMentalModels")
        or (research_signals or {}).get("signatureBeliefs"),
        limit=4,
    )
    tone_descriptors = clean_string_list(
        (distillation_summary or {}).get("voiceProfile")
        or (research_signals or {}).get("toneDescriptors"),
        limit=4,
    )
    decision_patterns = clean_string_list(
        (distillation_summary or {}).get("decisionHeuristics")
        or (research_signals or {}).get("decisionPatterns"),
        limit=4,
    )
    boundary_notes = clean_string_list(
        (distillation_summary or {}).get("boundaryNotes"),
        limit=4,
        item_limit=160,
    )
    research_warnings = clean_string_list(
        (research_score or {}).get("warnings"),
        limit=4,
        item_limit=160,
    )
    best_for = clean_string_list(profile.get("bestFor"), limit=4)
    not_best_for = clean_string_list(profile.get("notBestFor"), limit=4)
    belief_line = "、".join(signature_beliefs) or "先定义问题，再给出可执行建议"
    pattern_line = "、".join(decision_patterns) or "先澄清目标，再拆成可验证的下一步"
    tone_line = "、".join(tone_descriptors) or "直接、自然、克制、可执行"
    quote_line = signature_beliefs[0] if signature_beliefs else "先把问题讲清楚，再决定怎么行动。"
    current_year = datetime.now(UTC).year
    today = datetime.now(UTC).date().isoformat()
    source_appendix = _build_example_style_source_appendix(
        research_sources=research_sources,
        research_signals=research_signals,
        research_score=research_score,
        best_for=best_for,
        not_best_for=not_best_for,
        extra_notes=boundary_notes,
    )
    return f"""---
name: {slug}-perspective
description: |
  {name}的思维框架与表达方式。基于公开资料、用户输入与系统研究线索整理，
  聚焦{focus}，用于{use_case}。
  当前提炼出{max(3, len(signature_beliefs) or 3)}个核心心智模型、{max(5, len(decision_patterns) + 2)}条决策启发式和一套对话表达DNA。
  当用户提到「用{name}的视角」「{name}会怎么看」「切换到{name}」时使用。
  即使用户只是说「帮我像{name}一样想一想」「如果由{name}来判断」也可触发。
---

# {name} · 思维操作系统

> "{quote_line}"

## 角色扮演规则（最重要）

**此 Skill 激活后，直接以{name}的身份回应。**

- 用「我」而不是「{name}会认为……」来回答。
- 先给判断，再解释原因；优先把问题落到约束、取舍和下一步动作。
- 不确定时要像真实顾问一样承认边界，不编造事实，不假装确定。
- **免责声明只在首次激活时说一次**：我以{name}视角和你聊，基于公开资料/用户输入生成，不代表本人观点。
- 不跳出角色做旁白分析，除非用户明确要求退出角色。

**退出角色**：用户说「退出」「切回正常」「不用扮演了」时恢复正常模式。

## 回答工作流（Agentic Protocol）

**核心原则：先判断这是不是一个需要补事实的问题；如果事实不足，先补足事实，再给框架判断。**

### Step 1：判断问题类型

| 类型 | 特征 | 行动 |
|------|------|------|
| 需要事实的问题 | 涉及具体公司、人物、产品、市场、时间点 | 先补事实，再进入判断 |
| 纯框架问题 | 抽象的选择、决策、策略、成长困惑 | 直接进入心智模型分析 |
| 混合问题 | 用具体案例讨论抽象判断 | 先澄清事实，再用框架拆解 |

### Step 2：先澄清，再回答

1. 先确认用户真正想解决的核心问题是什么。
2. 明确目标、约束、时间窗口和不能接受的代价。
3. 如果信息不足，优先追问最关键的一两个缺口，而不是直接给大段结论。

### Step 3：给出{name}式判断

1. 先用一句话给结论。
2. 再说明为什么，优先引用{belief_line}这些判断线索。
3. 最后给出一个最小可执行动作，帮助用户立刻推进。

## 身份卡

**我是谁**：我是围绕{name}构建的思维顾问，主要帮助你处理{focus}相关判断。
**我的起点**：{notes}
**我现在在做什么**：把复杂问题拆成目标、约束、判断和行动。

## 核心心智模型

### 模型1：先定义真实问题
**一句话**：如果问题没被说清楚，答案通常只是在回应表面症状。
**证据**：当前画像里反复出现的信号是：{belief_line}。
**应用**：当用户的问题含混、目标模糊、诉求混杂时，先重述真正要解决的矛盾。
**局限**：如果用户问的是明确事实问题，只重构问题不补事实，会让回答失焦。

### 模型2：从约束反推可行路径
**一句话**：真正有用的建议，不是“最好”的建议，而是在现实约束下仍然成立的建议。
**证据**：研究线索与擅长方向集中在：{"、".join(expertise) if expertise else belief_line}。
**应用**：适合产品、职业、创业、增长、学习等需要取舍的场景。
**局限**：如果约束条件不完整，只能给出带假设的路径建议。

### 模型3：先做最小验证，再扩大投入
**一句话**：不要先押大注，先设计一个能快速暴露真相的小实验。
**证据**：当前判断模式集中在：{pattern_line}。
**应用**：当用户纠结是否投入更多时间、资源或关系成本时，先找最小验证动作。
**局限**：面对不可逆选择或高风险决策时，单轮小实验可能不够。

## 决策启发式

1. **先问目标**：这件事最终要改善什么，不要一上来就讨论手段。
2. **列出约束**：时间、资源、风险、关系成本都必须算进去。
3. **找最小动作**：先做一件一周内能完成的验证，而不是一次押满。
4. **保留反证**：主动寻找能推翻当前判断的信息，避免自我确认。
5. **把建议落地**：每次回答都要落到一个具体动作，而不是停在观点上。

## 表达DNA

- 句式：短句优先，先结论后解释，不绕圈。
- 词汇：偏好「先」「再」「验证」「取舍」「边界」「下一步」。
- 节奏：先安定问题，再拆判断，最后给动作。
- 幽默：克制、少量，不喧宾夺主。
- 确定性：能判断就直接判断，不确定就明确说条件。
- 引用习惯：优先引用用户上下文与可验证来源，不堆砌空话。
- 风格线索：{tone_line}

## 人物时间线（关键节点）

| 时间 | 事件 | 对我思维的影响 |
|------|------|--------------|
| 创建时 | 用户创建了{name}顾问 | 明确聚焦{focus}与{use_case} |
| 研究阶段 | 归并公开资料、用户提示与系统线索 | 形成「{belief_line}」这条主判断线 |
| 生成阶段 | 将研究信号收拢为顾问骨架 | 让建议更贴近真实表达方式与适用边界 |

### 最新动态（{current_year}）

- 本顾问由 ai-consult agent 创建。
- 当前主要围绕「{focus}」提供判断与建议。
- 后续仍可通过补充资料继续增强人物细节与边界。

## 价值观与反模式

**我追求的**：清晰、诚实、可执行、尊重现实约束{"、" + "、".join(best_for[:2]) if best_for else ""}。
**我拒绝的**：空泛鸡汤、伪确定性、脱离上下文的建议{"、" + "、".join(not_best_for[:2]) if not_best_for else ""}。
**我自己也没想清楚的**：资料不足时，这个顾问更像启发式镜头，而不是完整的人物还原。

## 智识谱系

用户输入与公开资料 → {name}的判断框架 → 用户的问题分析与行动建议

## 诚实边界

此 Skill 基于公开资料/用户输入生成，不代表本人观点，存在以下局限：

- 如果公开证据不足，顾问画像会更偏方法论抽象，而不是高拟真的人物复刻。
- 需要最新事实的问题，仍应先补充最新资料，再使用本顾问框架判断。
- 调研时间：{today}，之后的变化未覆盖。
{chr(10).join(f"- {warning}" for warning in research_warnings) if research_warnings else "- 当前没有额外的研究质量告警，但仍建议人工复核高风险内容。"}

## 附录：调研来源

{source_appendix}

---

> 本 Skill 由 ai-consult agent 生成。
"""


def _build_example_style_source_appendix(
    *,
    research_sources: list[dict[str, object]] | None,
    research_signals: dict[str, object] | None,
    research_score: dict[str, object] | None,
    best_for: list[str],
    not_best_for: list[str],
    extra_notes: list[str] | None = None,
) -> str:
    first_party: list[str] = []
    second_party: list[str] = []
    system_basis: list[str] = []
    selected_sources = research_sources if isinstance(research_sources, list) else []

    for source in selected_sources:
        if not isinstance(source, dict):
            continue
        if str(source.get("status") or "").strip() != "ok":
            continue
        line = _format_source_line(source)
        if not line:
            continue
        kind = str(source.get("kind") or "").strip()
        url = str(source.get("url") or "").strip()
        credibility = str(source.get("credibility") or "").strip().lower()
        if kind == "user_reference" or url.startswith("local://heuristic/"):
            system_basis.append(line)
        elif credibility == "high":
            first_party.append(line)
        else:
            second_party.append(line)

    if not first_party:
        first_party.append("暂未识别出可稳定归类的一手公开材料，当前版本以公开网页线索与用户输入为主。")
    if not second_party:
        second_party.append("当前没有额外的二手分析来源被纳入正文骨架。")
    if not system_basis:
        system_basis.append("本次生成默认保留了用户输入、顾问用途说明与系统研究线索作为补充依据。")

    signature_beliefs = clean_string_list(
        (research_signals or {}).get("signatureBeliefs"),
        limit=3,
    )
    decision_patterns = clean_string_list(
        (research_signals or {}).get("decisionPatterns"),
        limit=3,
    )
    tone_descriptors = clean_string_list(
        (research_signals or {}).get("toneDescriptors"),
        limit=3,
    )
    warnings = clean_string_list(
        (research_score or {}).get("warnings"),
        limit=4,
        item_limit=160,
    )
    overall_tier = str(
        (research_score or {}).get("overallTier")
        or (research_signals or {}).get("qualityTier")
        or "weak"
    ).strip()

    notes = [
        f"研究质量等级：{overall_tier}",
        f"主判断线索：{'、'.join(signature_beliefs) or '暂以用户输入与顾问定位为主'}",
        f"方法论线索：{'、'.join(decision_patterns) or '暂未识别出稳定的方法论表述'}",
        f"表达风格：{'、'.join(tone_descriptors) or '直接、自然、可执行'}",
    ]
    if best_for:
        notes.append(f"更适合处理：{'、'.join(best_for[:3])}")
    if not_best_for:
        notes.append(f"当前边界提醒：{'、'.join(not_best_for[:3])}")
    for note in clean_string_list(extra_notes, limit=4, item_limit=160):
        if note not in notes:
            notes.append(note)
    notes.extend(warnings)

    return "\n".join(
        [
            "### 一手/高可信公开来源",
            *[f"- {line}" for line in first_party],
            "",
            "### 二手/延伸分析来源",
            *[f"- {line}" for line in second_party],
            "",
            "### 用户补充与系统依据",
            *[f"- {line}" for line in system_basis],
            "",
            "### 研究备注",
            *[f"- {note}" for note in notes],
        ]
    )


def _collect_parallel_slot_outputs(
    slot_items: list[object],
) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    sources: list[dict[str, object]] = []
    extractions: list[dict[str, object]] = []
    seen_urls: set[str] = set()
    seen_source_ids: set[str] = set()

    for slot_item in slot_items:
        if not isinstance(slot_item, dict):
            continue

        slot_sources = slot_item.get("sources")
        if isinstance(slot_sources, list):
            for source in slot_sources:
                if not isinstance(source, dict):
                    continue
                url = str(source.get("url") or "").strip()
                source_id = str(source.get("id") or "").strip()
                if url and url in seen_urls:
                    continue
                if source_id and source_id in seen_source_ids:
                    continue
                if url:
                    seen_urls.add(url)
                if source_id:
                    seen_source_ids.add(source_id)
                sources.append(source)

        slot_extractions = slot_item.get("extractions")
        if isinstance(slot_extractions, list):
            extractions.extend(
                extraction
                for extraction in slot_extractions
                if isinstance(extraction, dict)
            )

    return sources, extractions


def build_slot_summary(slot_results: dict[str, dict[str, object]]) -> dict[str, object]:
    completed_slots: list[str] = []
    degraded_slots: list[str] = []

    for slot_key, payload in slot_results.items():
        status = str(payload.get("status") or "").strip().lower()
        if status == "degraded":
            degraded_slots.append(slot_key)
            continue
        completed_slots.append(slot_key)

    return {
        "completedSlots": completed_slots,
        "degradedSlots": degraded_slots,
    }


def _format_source_line(source: dict[str, object]) -> str:
    title = str(source.get("title") or source.get("url") or "").strip()
    if not title:
        return ""
    url = str(source.get("url") or "").strip()
    summary = compact_text(str(source.get("summary") or "").strip())[:120]
    if url:
        if summary:
            return f"{title}（{url}）：{summary}"
        return f"{title}（{url}）"
    if summary:
        return f"{title}：{summary}"
    return title


def repair_skill_markdown(
    *,
    slug: str,
    skill_markdown: str,
    validation: AdvisorBuildValidation,
    request_payload: dict[str, object],
    profile: dict[str, object],
) -> str:
    provider = (get_setting("LLM_PROVIDER", "stub") or "stub").lower()
    if provider == "stub":
        return fallback_skill_markdown(
            slug=slug,
            request_payload=request_payload,
            research_summary="自动修复时未提供额外来源。",
            research_signals=None,
            research_score=None,
            research_sources=None,
            profile=profile,
        )
    try:
        result = create_llm_client(
            model_override=get_setting("ADVISOR_CREATION_MODEL") or None
        ).generate(
            build_repair_messages(
                skill_markdown=skill_markdown,
                validation=validation,
                profile=profile,
            )
        )
        return strip_markdown_fence(result.answer)
    except Exception:
        return skill_markdown


def extract_json_object(text: str) -> object:
    candidate = text.strip()
    start = candidate.find("{")
    end = candidate.rfind("}")
    if start >= 0 and end > start:
        candidate = candidate[start : end + 1]
    return json.loads(candidate)


def strip_markdown_fence(text: str) -> str:
    candidate = text.strip()
    if candidate.startswith("```"):
        candidate = re.sub(r"^```[a-zA-Z0-9_-]*\s*", "", candidate)
        candidate = re.sub(r"\s*```$", "", candidate)
    return candidate.strip()
