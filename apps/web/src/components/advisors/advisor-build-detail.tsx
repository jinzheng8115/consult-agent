"use client";

import React, { useEffect, useState } from "react";

import {
  getAdvisorBuild,
  publishAdvisorBuild,
  type AdvisorBuildStatus,
  type AdvisorBuildDarwinDimension,
  type AdvisorBuildSlotSummaryItem,
  type EnhancedAdvisorProfile,
} from "../../lib/api";

const STEP_LABELS: Record<string, string> = {
  queued: "排队中",
  intake: "整理需求",
  source_collect: "读取资料",
  profile_generate: "生成画像",
  synthesize_skill: "生成顾问",
  synthesize_skill_fallback: "基础模板兜底",
  validate: "校验结构",
  repair: "自动修复",
  ready_for_review: "等待确认",
  published: "已发布",
  failed: "生成失败",
};

const STATUS_LABELS: Record<AdvisorBuildStatus["status"], string> = {
  queued: "排队中",
  running: "生成中",
  needs_review: "等待确认",
  failed: "生成失败",
  published: "已发布",
};

const QUALITY_LABELS: Record<NonNullable<AdvisorBuildStatus["research_preview"]>["qualityTier"], string> =
  {
    strong: "高质量研究",
    medium: "中等研究",
    weak: "基础研究",
  };

const RESEARCH_MODE_LABELS: Record<string, string> = {
  public_figure: "公开人物增强",
  known_topic_or_brand: "主题线索增强",
  custom_or_fictional: "自定义信息草稿",
};

const RESEARCH_SLOT_LABELS: Record<string, string> = {
  identity: "身份背景 · identity",
  signature_beliefs: "核心信念 · signature_beliefs",
  beliefs: "关键判断 · beliefs",
  tone: "表达风格 · tone",
  methods: "方法论 · methods",
  use_cases: "适用场景 · use_cases",
  writings: "公开表达 · writings",
  decisions: "关键判断 · decisions",
  external_views: "外部视角 · external_views",
  expression_dna: "表达基因 · expression_dna",
  conversations: "对话片段 · conversations",
};

const SLOT_STATUS_LABELS: Record<string, string> = {
  completed: "已完成",
  ok: "已完成",
  degraded: "降级",
  missing: "缺失",
};

const DISTILLATION_LABELS: Array<{
  key: "coreMentalModels" | "decisionHeuristics" | "voiceProfile" | "boundaryNotes";
  label: string;
}> = [
  { key: "coreMentalModels", label: "核心心智模型" },
  { key: "decisionHeuristics", label: "决策启发式" },
  { key: "voiceProfile", label: "表达风格" },
  { key: "boundaryNotes", label: "适用边界" },
];

function getStepLabel(step: string) {
  return STEP_LABELS[step] ?? step;
}

function getStatusLabel(status: AdvisorBuildStatus["status"]) {
  return STATUS_LABELS[status] ?? status;
}

function getQualityLabel(tier?: string | null) {
  if (tier === "strong" || tier === "medium" || tier === "weak") {
    return QUALITY_LABELS[tier];
  }

  return tier ?? "暂未评级";
}

function getResearchModeLabel(mode?: string | null) {
  if (!mode) {
    return null;
  }

  return RESEARCH_MODE_LABELS[mode] ?? mode;
}

function getResearchSlotLabel(slot: string) {
  return RESEARCH_SLOT_LABELS[slot] ?? slot;
}

function getSlotStatusLabel(status?: string) {
  if (!status) {
    return "已记录";
  }

  return SLOT_STATUS_LABELS[status] ?? status;
}

function getEffectiveResearchTier(build: AdvisorBuildStatus) {
  return build.research_preview?.score?.overallTier ?? build.research_preview?.qualityTier;
}

function formatPercent(value?: number) {
  if (typeof value !== "number" || !Number.isFinite(value)) {
    return null;
  }

  const normalized = value <= 1 ? value * 100 : value;
  return `${Math.max(0, Math.min(100, Math.round(normalized)))}%`;
}

function formatScore(value?: number) {
  if (typeof value !== "number" || !Number.isFinite(value)) {
    return null;
  }

  return `${Math.round(value)}/100`;
}

function renderScorePill(
  label: string,
  value: string,
  tone: "default" | "success" | "muted" = "default",
) {
  return (
    <span className="advisor-build-score-pill" data-tone={tone}>
      <span className="advisor-build-score-pill-label">{label}</span>
      <strong className="advisor-build-score-pill-value">{value}</strong>
      <span className="sr-only">{`${label} ${value}`}</span>
    </span>
  );
}

function getDarwinOutcomeText(build: AdvisorBuildStatus) {
  const report = build.darwin_preview;
  if (!report?.enabled) {
    return null;
  }
  if (report.applied) {
    return "已应用优化";
  }
  if (report.attempted) {
    return "已评估，未保留改写";
  }
  return "已评估";
}

function getDarwinOutcomeDescription(build: AdvisorBuildStatus) {
  const report = build.darwin_preview;
  if (!report?.enabled) {
    return null;
  }
  if (report.applied) {
    return "系统判断这版 Skill 还有模板味，所以做了一次定向增强，并保留了更好的版本。";
  }
  if (report.attempted) {
    return "系统尝试过优化，但新版本没有明显更好，所以保留了当前草稿。";
  }
  return "系统已做静态评分，这版顾问 Skill 不需要额外改写。";
}

function getTopDarwinWeaknesses(
  dimensions: AdvisorBuildDarwinDimension[] | undefined | null,
) {
  if (!Array.isArray(dimensions)) {
    return [];
  }

  return dimensions
    .filter((item) => item.label)
    .slice(0, 3);
}

function profileList(
  profile: EnhancedAdvisorProfile,
  key: keyof EnhancedAdvisorProfile,
) {
  const value = profile[key];
  return Array.isArray(value) ? value.filter(Boolean) : [];
}

function uniqueList(values: string[]) {
  return Array.from(new Set(values.map((item) => item.trim()).filter(Boolean)));
}

function buildSlotItems(build: AdvisorBuildStatus): AdvisorBuildSlotSummaryItem[] {
  const slotSummary = build.slot_summary;
  if (!slotSummary) {
    return [];
  }

  if (slotSummary.items?.length) {
    return slotSummary.items.map((item) => ({
      ...item,
      key: item.key?.trim() || undefined,
      status: item.status?.trim() || undefined,
      highlights: uniqueList((item.highlights ?? []).map((value) => String(value))),
    }));
  }

  const completedItems = (slotSummary.completedSlots ?? []).map((slot) => ({
    key: slot,
    status: "completed",
    highlights: [],
  }));
  const degradedItems = (slotSummary.degradedSlots ?? [])
    .filter((slot) => !(slotSummary.completedSlots ?? []).includes(slot))
    .map((slot) => ({
      key: slot,
      status: "degraded",
      highlights: [],
    }));

  return [...completedItems, ...degradedItems];
}

function hasFallbackDraft(build: AdvisorBuildStatus) {
  return (
    build.current_step === "synthesize_skill_fallback" ||
    build.events.some((event) => event.step === "synthesize_skill_fallback")
  );
}

function hasGeneratedDraft(build: AdvisorBuildStatus) {
  if (build.artifact_preview?.trim()) {
    return true;
  }

  const draftSteps = new Set([
    "synthesize_skill",
    "synthesize_skill_fallback",
    "validate",
    "repair",
    "ready_for_review",
    "published",
  ]);

  return (
    draftSteps.has(build.current_step) ||
    build.events.some((event) => draftSteps.has(event.step))
  );
}

function getDraftState(build: AdvisorBuildStatus) {
  if (hasFallbackDraft(build)) {
    return {
      title: "基础模板兜底草稿",
      description: "这是一个基础模板兜底草稿，建议发布前补充资料并复核画像边界。",
    };
  }

  if (build.research_preview?.mode === "public_figure") {
    return {
      title: "公开人物增强草稿",
      description: "系统已经整理公开人物线索，但仍建议你核对关键判断与适用边界。",
    };
  }

  if (build.research_preview?.mode === "known_topic_or_brand") {
    return {
      title: "主题线索草稿",
      description: "系统已按主题线索整理草稿，发布前适合再补充代表性资料或方法论来源。",
    };
  }

  return {
    title: "基础信息草稿",
    description: "当前草稿主要基于你提供的信息生成，补充更多上下文会让顾问画像更稳定。",
  };
}

function getQualityWarningLabel(warning: string) {
  const normalized = String(warning || "");
  if (normalized.includes("边界") || normalized.includes("notBestFor")) {
    return "边界";
  }
  if (
    normalized.includes("来源") ||
    normalized.includes("研究") ||
    normalized.includes("覆盖")
  ) {
    return "资料";
  }
  if (
    normalized.includes("模型") ||
    normalized.includes("超时") ||
    normalized.includes("模板") ||
    normalized.includes("生成")
  ) {
    return "生成";
  }
  return "提醒";
}

export function AdvisorBuildDetail({ buildId }: { buildId: string }) {
  const [build, setBuild] = useState<AdvisorBuildStatus | null>(null);
  const [message, setMessage] = useState("");
  const [isPublishing, setIsPublishing] = useState(false);

  useEffect(() => {
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout> | null = null;

    async function load() {
      try {
        const nextBuild = await getAdvisorBuild(buildId);
        if (cancelled) {
          return;
        }
        setBuild(nextBuild);
        if (nextBuild.status === "queued" || nextBuild.status === "running") {
          timer = setTimeout(load, 1400);
        }
      } catch (error) {
        if (!cancelled) {
          setMessage(error instanceof Error ? error.message : "读取任务失败。");
        }
      }
    }

    load();
    return () => {
      cancelled = true;
      if (timer) {
        clearTimeout(timer);
      }
    };
  }, [buildId]);

  async function handlePublish() {
    if (!build || isPublishing) {
      return;
    }

    setIsPublishing(true);
    setMessage("");
    try {
      const result = await publishAdvisorBuild(build.id);
      window.location.href = result.detail_url;
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "发布失败，请稍后再试。");
    } finally {
      setIsPublishing(false);
    }
  }

  if (!build) {
    return (
      <section className="advisor-build-status-card">
        <p className="eyebrow">创建中</p>
        <h2>正在读取任务</h2>
        <p>我在确认这次顾问创建任务的状态。</p>
      </section>
    );
  }

  const canPublish = build.status === "needs_review" && build.validation?.ok;
  const publishHelp =
    build.status === "failed"
      ? "这次生成没有完成。你可以返回顾问列表重新创建，或调整资料后再试。"
      : build.status === "published"
        ? "这位顾问已经发布，可以直接进入详情页。"
        : build.status !== "needs_review"
          ? "顾问还在生成中，完成校验后才能发布。"
          : build.validation?.ok
            ? "确认预览内容没问题后，就可以发布到顾问列表。"
            : `暂时不能发布：${build.validation?.errors.join("；") || "结构校验还没有通过。"}`;
  const profile = build.profile_preview ?? {};
  const expertise = profileList(profile, "expertise");
  const questions = profileList(profile, "exampleQuestions");
  const previewQuestions = questions.slice(0, 1);
  const categories = profileList(profile, "categories");
  const bestFor = profileList(profile, "bestFor");
  const notBestFor = profileList(profile, "notBestFor");
  const routingKeywords = profileList(profile, "routingKeywords");
  const conversationStarters = profileList(profile, "conversationStarters");
  const qualityWarnings = uniqueList([
    ...profileList(profile, "qualityWarnings"),
    ...(build.validation?.warnings ?? []),
  ]);
  const draftState = getDraftState(build);
  const researchPreview = build.research_preview ?? null;
  const effectiveResearchTier = getEffectiveResearchTier(build);
  const researchModeLabel = getResearchModeLabel(researchPreview?.mode);
  const researchPlan = researchPreview?.plan ?? null;
  const researchScore = researchPreview?.score ?? null;
  const researchWarnings = uniqueList(researchScore?.warnings ?? []);
  const slotSummary = build.slot_summary ?? null;
  const slotItems = buildSlotItems(build);
  const completedSlotCount = slotSummary?.completedSlots?.length ?? 0;
  const degradedSlotCount = slotSummary?.degradedSlots?.length ?? 0;
  const distillationSummary = build.distillation_summary ?? null;
  const distillationSections = DISTILLATION_LABELS.map(({ key, label }) => ({
    key,
    label,
    values: uniqueList((distillationSummary?.[key] ?? []).map((item) => String(item))),
  })).filter((section) => section.values.length > 0);
  const darwinPreview = build.darwin_preview ?? null;
  const darwinBefore = darwinPreview?.before ?? null;
  const darwinAfter = darwinPreview?.after ?? null;
  const darwinCurrentScore =
    darwinAfter?.overallScore ?? darwinBefore?.overallScore ?? darwinPreview?.overallScore;
  const darwinWeaknesses = getTopDarwinWeaknesses(
    darwinAfter?.weakestDimensions?.length
      ? darwinAfter.weakestDimensions
      : darwinBefore?.weakestDimensions ?? darwinPreview?.weakestDimensions,
  );
  const darwinOutcomeText = getDarwinOutcomeText(build);
  const darwinOutcomeDescription = getDarwinOutcomeDescription(build);
  const showResearchSummary = Boolean(researchPreview);
  const showResearchDetails = Boolean(researchPlan || researchScore);
  const showSlotSummary = Boolean(slotSummary && slotItems.length);
  const showDistillationSummary = Boolean(distillationSections.length);
  const showDarwinSummary = Boolean(darwinPreview?.enabled);
  const showDraftState = hasGeneratedDraft(build);
  const showProfileDetails =
    questions.length > previewQuestions.length ||
    bestFor.length > 0 ||
    notBestFor.length > 0 ||
    routingKeywords.length > 0 ||
    conversationStarters.length > 0;
  const researchMetrics = [
    {
      label: "覆盖度",
      value: formatPercent(researchScore?.coverageScore),
    },
    {
      label: "来源质量",
      value: formatPercent(researchScore?.sourceQualityScore),
    },
    {
      label: "一致性",
      value: formatPercent(researchScore?.consistencyScore),
    },
    {
      label: "具体性",
      value: formatPercent(researchScore?.specificityScore),
    },
    {
      label: "幻觉风险",
      value: formatPercent(researchScore?.hallucinationRisk),
    },
  ].filter((item) => item.value);
  const topQualityWarnings = qualityWarnings.slice(0, 2);

  return (
    <section className="advisor-build-detail">
      <div className="advisor-build-status-card">
        <p className="eyebrow">创建进度</p>
        <div className="advisor-build-status-head">
          <div>
            <h2>{build.name}</h2>
            <p>
              当前步骤：<strong>{getStepLabel(build.current_step)}</strong>
            </p>
          </div>
          <span data-status={build.status}>{getStatusLabel(build.status)}</span>
        </div>
        <div className="advisor-build-progress" data-status={build.status}>
          <i />
        </div>
        {showResearchSummary || showDraftState ? (
          <div className="advisor-build-research-summary">
            {showResearchSummary && researchPreview ? (
              <div className="advisor-build-research-stat">
                <p className="eyebrow">研究质量</p>
                <strong>{getQualityLabel(effectiveResearchTier)}</strong>
                <p>{researchPreview.sourceCount} 个来源</p>
              </div>
            ) : null}
            {showDraftState ? (
              <div className="advisor-build-research-stat">
                <p className="eyebrow">当前草稿状态</p>
                <strong>{draftState.title}</strong>
                <p>{draftState.description}</p>
              </div>
            ) : null}
            {researchModeLabel ? (
              <div className="advisor-build-chip-row">
                <span>{researchModeLabel}</span>
                {researchPreview?.artifacts.length ? (
                  <span>{researchPreview.artifacts.length} 份研究工件</span>
                ) : null}
              </div>
            ) : null}
          </div>
        ) : null}
        {showDarwinSummary ? (
          <div className="advisor-build-research-summary advisor-build-darwin-summary">
            <div className="advisor-build-research-stat">
              <p className="eyebrow">Darwin Lite</p>
              <strong>{darwinOutcomeText ?? "已评估"}</strong>
              <p>{darwinOutcomeDescription ?? "系统已完成这版 Skill 的静态评分。"}</p>
            </div>
            <div className="advisor-build-chip-row">
              {formatScore(darwinCurrentScore) ? (
                <span>当前评分 {formatScore(darwinCurrentScore)}</span>
              ) : null}
              {formatScore(darwinBefore?.overallScore) && darwinPreview?.applied ? (
                <span>
                  从 {formatScore(darwinBefore?.overallScore)} 提升到 {formatScore(darwinAfter?.overallScore)}
                </span>
              ) : null}
            </div>
          </div>
        ) : null}
        {build.error ? <p className="advisor-selection-alert">{build.error}</p> : null}
      </div>

      <div className="advisor-build-panel-grid">
        <article className="advisor-build-panel">
          <h3>路由画像</h3>
          <p>{String(profile.routerSummary ?? "画像生成后会显示在这里。")}</p>
          {[...categories, ...expertise].length ? (
            <div className="advisor-build-chip-row">
              {categories.map((item) => (
                <span key={`category-${item}`}>{String(item)}</span>
              ))}
              {expertise.map((item) => (
                <span key={`expertise-${item}`}>{String(item)}</span>
              ))}
            </div>
          ) : null}
          {previewQuestions.length ? (
            <ul className="advisor-build-question-list">
              {previewQuestions.map((item) => (
                <li key={String(item)}>{String(item)}</li>
              ))}
            </ul>
          ) : null}
          {showProfileDetails ? (
            <details className="advisor-build-inline-disclosure">
              <summary>
                展开更多画像细节
                <span>
                  {bestFor.length + notBestFor.length + routingKeywords.length + conversationStarters.length}
                  {" "}项补充信息
                </span>
              </summary>
              <div className="advisor-build-inline-disclosure-body">
                {questions.length > previewQuestions.length ? (
                  <>
                    <h4>更多示例问题</h4>
                    <ul className="advisor-build-question-list">
                      {questions.slice(previewQuestions.length).map((item) => (
                        <li key={`question-${item}`}>{String(item)}</li>
                      ))}
                    </ul>
                  </>
                ) : null}
                {bestFor.length ? (
                  <>
                    <h4>适合咨询的问题</h4>
                    <ul className="advisor-build-question-list">
                      {bestFor.map((item) => (
                        <li key={`best-for-${item}`}>{String(item)}</li>
                      ))}
                    </ul>
                  </>
                ) : null}
                {notBestFor.length ? (
                  <>
                    <h4>不适合处理的问题</h4>
                    <ul className="advisor-build-question-list">
                      {notBestFor.map((item) => (
                        <li key={`not-best-for-${item}`}>{String(item)}</li>
                      ))}
                    </ul>
                  </>
                ) : null}
                {routingKeywords.length ? (
                  <>
                    <h4>路由关键词</h4>
                    <div className="advisor-build-chip-row">
                      {routingKeywords.map((item) => (
                        <span key={`routing-keyword-${item}`}>{String(item)}</span>
                      ))}
                    </div>
                  </>
                ) : null}
                {conversationStarters.length ? (
                  <>
                    <h4>开场问题</h4>
                    <ul className="advisor-build-question-list">
                      {conversationStarters.map((item) => (
                        <li key={`conversation-starter-${item}`}>{String(item)}</li>
                      ))}
                    </ul>
                  </>
                ) : null}
              </div>
            </details>
          ) : null}
        </article>

        <article className="advisor-build-panel">
          <h3>发布前确认</h3>
          {topQualityWarnings.length ? (
            <div className="advisor-build-warning-stack">
              {topQualityWarnings.map((warning) => (
                <p className="advisor-selection-alert" key={warning}>
                  {warning}
                </p>
              ))}
            </div>
          ) : (
            <p className="advisor-build-ok">当前没有高优先级质量提醒。</p>
          )}
          {build.validation ? (
            <p className={build.validation.ok ? "advisor-build-ok" : "advisor-selection-alert"}>
              {build.validation.ok
                ? "结构校验已通过，可以发布。"
                : `仍需处理：${build.validation.errors.join("；")}`}
            </p>
          ) : null}
          <p>{publishHelp}</p>
        </article>

        {showSlotSummary ? (
          <article className="advisor-build-panel">
            <h3>调研摘要</h3>
            <p>
              已完成 {completedSlotCount} 个维度
              {degradedSlotCount ? `，另有 ${degradedSlotCount} 个维度降级或缺失。` : "，当前没有缺失维度。"}
            </p>
            <ul className="advisor-build-question-list">
              {slotItems.map((item) => (
                <li key={`${item.key}-${item.status}`}>
                  <strong>{getResearchSlotLabel(String(item.key ?? "未命名槽位"))}</strong>
                  <span>{getSlotStatusLabel(item.status)}</span>
                  {typeof item.sourceCount === "number" ? <p>{item.sourceCount} 个来源</p> : null}
                  {item.highlights?.length ? <p>{item.highlights.join("；")}</p> : null}
                </li>
              ))}
            </ul>
          </article>
        ) : null}

        {showDistillationSummary ? (
          <article className="advisor-build-panel">
            <h3>提炼摘要</h3>
            <p>这是系统从各个研究维度里抽出来的稳定信号，方便你快速判断这版顾问像不像。</p>
            <div className="advisor-build-inline-disclosure-body">
              {distillationSections.map((section) => (
                <React.Fragment key={section.key}>
                  <h4>{section.label}</h4>
                  <div className="advisor-build-chip-row">
                    {section.values.map((item) => (
                      <span key={`${section.key}-${item}`}>{item}</span>
                    ))}
                  </div>
                </React.Fragment>
              ))}
            </div>
          </article>
        ) : null}

        {showDarwinSummary ? (
          <article className="advisor-build-panel">
            <h3>Skill 优化评分</h3>
            <p>{darwinOutcomeDescription ?? "系统已完成这版 Skill 的静态评分。"}</p>
            <div className="advisor-build-chip-row">
              {formatScore(darwinCurrentScore) ? (
                renderScorePill("当前", formatScore(darwinCurrentScore) as string, "success")
              ) : null}
              {formatScore(darwinBefore?.overallScore) ? (
                renderScorePill("原稿", formatScore(darwinBefore?.overallScore) as string, "muted")
              ) : null}
              {formatScore(darwinAfter?.overallScore) && darwinPreview?.applied ? (
                renderScorePill("优化后", formatScore(darwinAfter?.overallScore) as string, "success")
              ) : null}
            </div>
            {darwinWeaknesses.length ? (
              <ul className="advisor-build-question-list">
                {darwinWeaknesses.map((item) => (
                  <li key={`${item.key}-${item.label}`}>
                    <strong>{item.label}</strong>
                    <span>{typeof item.rawScore === "number" ? `${item.rawScore}/10` : "待优化"}</span>
                    <p>{item.suggestion ?? "系统判断这一项还可以更像真实顾问。"} </p>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="advisor-build-ok">当前没有明显短板，结构已经比较稳定。</p>
            )}
          </article>
        ) : null}
      </div>

      {showResearchDetails ? (
        <details className="advisor-build-panel advisor-build-disclosure">
          <summary className="advisor-build-disclosure-summary">
            <div>
              <h3>研究细节与评分</h3>
              <p>查看研究模式、槽位、质量评分和完整提醒。</p>
            </div>
            <span>
              {researchModeLabel ?? "研究详情"}
              {researchPreview ? ` · ${researchPreview.sourceCount} 个来源` : ""}
            </span>
          </summary>
          <div className="advisor-build-disclosure-body">
            <div className="advisor-build-research-detail-grid">
              {researchPlan ? (
                <section className="advisor-build-research-summary">
                  <p className="eyebrow">研究计划</p>
                  <strong>
                    {getResearchModeLabel(researchPlan.advisorType) ??
                      researchPlan.advisorType ??
                      "未标注类型"}
                  </strong>
                  {researchPlan.advisorType ? (
                    <p>计划类型：{researchPlan.advisorType}</p>
                  ) : null}
                  {typeof researchPlan.publicWebEnabled === "boolean" ? (
                    <p>
                      {researchPlan.publicWebEnabled
                        ? "已启用公开网络研究，会优先读取外部公开资料。"
                        : "未启用公开网络研究，本轮主要依赖你提供的输入信息。"}
                    </p>
                  ) : null}
                  {researchPlan.slots?.length ? (
                    <div className="advisor-build-chip-row">
                      {researchPlan.slots.map((slot) => (
                        <span key={slot}>{getResearchSlotLabel(slot)}</span>
                      ))}
                    </div>
                  ) : (
                    <p>这次研究还没有返回明确的采样槽位。</p>
                  )}
                </section>
              ) : null}

              {researchScore ? (
                <section className="advisor-build-research-summary">
                  <p className="eyebrow">质量评分</p>
                  <div className="advisor-build-research-tier">
                    <strong>{researchScore.overallTier ?? "未评分"}</strong>
                    <p>{getQualityLabel(researchScore.overallTier)}</p>
                  </div>
                  {researchMetrics.length ? (
                    <dl className="advisor-build-research-metrics">
                      {researchMetrics.map((item) => (
                        <div key={item.label}>
                          <dt>{item.label}</dt>
                          <dd>{item.value}</dd>
                        </div>
                      ))}
                    </dl>
                  ) : null}
                  {researchWarnings.length ? (
                    <ul className="advisor-build-research-warning-list">
                      {researchWarnings.map((warning) => (
                        <li key={warning}>{warning}</li>
                      ))}
                    </ul>
                  ) : null}
                </section>
              ) : null}
            </div>
          </div>
        </details>
      ) : null}

      {showDarwinSummary ? (
        <details className="advisor-build-panel advisor-build-disclosure">
          <summary className="advisor-build-disclosure-summary">
            <div>
              <h3>Darwin Lite 评分明细</h3>
              <p>查看静态评分、低分项和这次是否保留了优化结果。</p>
            </div>
            <span>{formatScore(darwinCurrentScore) ?? "已评估"}</span>
          </summary>
          <div className="advisor-build-disclosure-body">
            <div className="advisor-build-research-detail-grid">
              <section className="advisor-build-research-summary">
                <p className="eyebrow">优化结论</p>
                <strong>{darwinOutcomeText ?? "已评估"}</strong>
                <p>{darwinOutcomeDescription ?? "系统已完成这版 Skill 的静态评分。"}</p>
                <div className="advisor-build-chip-row">
                  {formatScore(darwinBefore?.overallScore) ? (
                    renderScorePill("原稿", formatScore(darwinBefore?.overallScore) as string, "muted")
                  ) : null}
                  {formatScore(darwinAfter?.overallScore) ? (
                    renderScorePill("候选", formatScore(darwinAfter?.overallScore) as string)
                  ) : null}
                  {darwinPreview?.threshold
                    ? renderScorePill("阈值", `${darwinPreview.threshold}/100`, "muted")
                    : null}
                </div>
                {darwinPreview?.reason ? <p>保留原因：{darwinPreview.reason}</p> : null}
                {darwinPreview?.error ? (
                  <p className="advisor-selection-alert">优化异常：{darwinPreview.error}</p>
                ) : null}
              </section>

              {(darwinAfter?.dimensions?.length || darwinBefore?.dimensions?.length) ? (
                <section className="advisor-build-research-summary">
                  <p className="eyebrow">维度评分</p>
                  <dl className="advisor-build-research-metrics">
                    {(darwinAfter?.dimensions?.length ? darwinAfter.dimensions : darwinBefore?.dimensions ?? []).map(
                      (item) => (
                        <div key={`${item.key}-${item.label}`}>
                          <dt>{item.label ?? item.key ?? "未命名维度"}</dt>
                          <dd>
                            {typeof item.rawScore === "number"
                              ? `${item.rawScore}/10`
                              : typeof item.weightedScore === "number"
                                ? `${item.weightedScore}`
                                : "-"}
                          </dd>
                        </div>
                      ),
                    )}
                  </dl>
                </section>
              ) : null}
            </div>
          </div>
        </details>
      ) : null}

      <details className="advisor-build-panel advisor-build-disclosure">
        <summary className="advisor-build-disclosure-summary">
          <div>
            <h3>资料读取与来源摘要</h3>
            <p>查看本轮研究读取到的来源和摘要。</p>
          </div>
          <span>
            {researchPreview ? `${researchPreview.sourceCount} 个来源` : "暂无来源"}
          </span>
        </summary>
        <div className="advisor-build-disclosure-body">
          {researchPreview ? (
            <p>
              {build.sources.length
                ? `本轮研究共整理 ${researchPreview.sourceCount} 个来源，下面展示当前已读取的摘要。`
                : researchPreview.sourceCount
                  ? `本轮研究已整理 ${researchPreview.sourceCount} 个来源，详细摘要还在继续补齐。`
                  : "当前还没有可展示的研究来源。"}
            </p>
          ) : null}
          {build.sources.length ? (
            <ul className="advisor-build-source-list">
              {build.sources.map((source) => (
                <li key={source.url}>
                  <strong>{source.title || source.url}</strong>
                  <span>{source.status === "ok" ? "已读取" : "读取失败"}</span>
                  <p>{source.summary}</p>
                </li>
              ))}
            </ul>
          ) : (
            <p>没有提供参考链接，系统会基于你填写的信息生成。</p>
          )}
        </div>
      </details>

      <details className="advisor-build-panel advisor-build-disclosure">
        <summary className="advisor-build-disclosure-summary">
          <div>
            <h3>生成日志</h3>
            <p>查看每一步执行记录和系统消息。</p>
          </div>
          <span>{build.events.length} 条记录</span>
        </summary>
        <div className="advisor-build-disclosure-body">
          <ol className="advisor-build-event-list">
            {build.events.map((event) => (
              <li key={`${event.at}-${event.step}`}>
                <time>{new Date(event.at).toLocaleString("zh-CN")}</time>
                <span>{getStepLabel(event.step)}</span>
                <p>{event.message}</p>
              </li>
            ))}
          </ol>
        </div>
      </details>

      <details className="advisor-build-panel advisor-build-disclosure">
        <summary className="advisor-build-disclosure-summary">
          <div>
            <h3>Skill 预览</h3>
            <p>查看最终生成的 Skill 草稿全文。</p>
          </div>
          <span>{build.artifact_preview?.trim() ? "已生成草稿" : "草稿未就绪"}</span>
        </summary>
        <div className="advisor-build-disclosure-body">
          {qualityWarnings.length > topQualityWarnings.length ? (
            <div className="advisor-build-preview-note">
              <div className="advisor-build-preview-note-head">
                <div>
                  <p className="eyebrow">补充建议</p>
                  <strong>这版草稿还可以继续优化</strong>
                </div>
                <span>{qualityWarnings.length} 条提醒</span>
              </div>
              <p className="advisor-build-preview-note-copy">
                这些提醒不会阻止你预览或发布，但如果你希望顾问更像真实人物、边界更稳，建议后续继续补资料优化。
              </p>
              <ul className="advisor-build-warning-list">
                {qualityWarnings.map((warning, index) => (
                  <li key={warning}>
                    <span className="advisor-build-warning-index">{String(index + 1).padStart(2, "0")}</span>
                    <div className="advisor-build-warning-content">
                      <span className="advisor-build-warning-label">
                        {getQualityWarningLabel(warning)}
                      </span>
                      <p>{warning}</p>
                    </div>
                  </li>
                ))}
              </ul>
            </div>
          ) : null}
          <pre className="advisor-build-preview">
            {build.artifact_preview ?? "顾问内容生成后会显示在这里。"}
          </pre>
        </div>
      </details>

      <div className="advisor-build-actions">
        <a className="advisor-selection-clear" href="/advisors">
          返回顾问列表
        </a>
        {build.status === "published" ? (
          <a className="advisor-selection-start" href={`/personas/${build.slug}`}>
            查看已发布顾问
          </a>
        ) : (
          <button
            className="advisor-selection-start"
            disabled={!canPublish || isPublishing}
            onClick={handlePublish}
            type="button"
          >
            {isPublishing ? "正在发布…" : "发布这位顾问"}
          </button>
        )}
      </div>

      {message ? (
        <p className="advisor-selection-alert" role="alert">
          {message}
        </p>
      ) : null}
    </section>
  );
}
