"use client";

import React, { useRef, useState } from "react";

import {
  type AdvisorCreateCandidate,
  type AdvisorCreatePrefill,
  createAdvisorBuild,
  requestAdvisorCreateIntake,
} from "../../lib/api";

type AdvisorBuildFormProps = {
  onCreated?: (buildId: string) => void;
};

type BuildFormView = "idle" | "analyzing" | "candidate_choice" | "draft_confirm";
type IntakeCreationType = "persona" | "direction";

const TEMP_DIRECTION_PREFIXES = ["我想", "想找", "想要", "帮我", "创建", "建立", "做一个"];
const TEMP_DIRECTION_REQUEST_MARKERS = [
  "想做一个顾问",
  "想做个顾问",
  "做一个顾问",
  "做个顾问",
  "帮我纠偏",
  "帮我改",
  "帮我提升",
  "帮我判断",
  "帮我复盘",
];
const TEMP_GENERIC_DIRECTION_TERMS = [
  "投资",
  "判断",
  "风险",
  "评估",
  "内容",
  "增长",
  "方向",
  "策略",
  "能力",
];

function looksLikeNameFragment(value: string) {
  if (/^[\u4e00-\u9fff·]{2,8}$/.test(value)) {
    return true;
  }
  if (/^[A-Za-z][A-Za-z .'-]{1,30}$/.test(value)) {
    return true;
  }
  return /^[A-Z][a-z]+(?: [A-Z][a-z]+){1,3}$/.test(value);
}

function inferTemporaryCreationType(query: string): IntakeCreationType {
  const normalized = query.trim();
  if (!normalized) {
    return "persona";
  }

  if (TEMP_DIRECTION_PREFIXES.some((prefix) => normalized.startsWith(prefix))) {
    return "direction";
  }

  if (TEMP_DIRECTION_REQUEST_MARKERS.some((marker) => normalized.includes(marker))) {
    return "direction";
  }

  if (normalized.includes("（") && normalized.includes("）")) {
    return "persona";
  }

  if (normalized.includes("(") && normalized.includes(")")) {
    return "persona";
  }

  if (/\s*[-—–]+\s*/.test(normalized) || normalized.endsWith("顾问")) {
    return "persona";
  }

  const firstToken = normalized.split(/\s+/, 1)[0]?.trim() || "";
  if (firstToken && firstToken !== normalized && looksLikeNameFragment(firstToken)) {
    return "persona";
  }

  if (TEMP_GENERIC_DIRECTION_TERMS.some((term) => normalized.includes(term))) {
    return "direction";
  }

  return "persona";
}

function parseList(value: string) {
  return value
    .split(/[\n,，、]/)
    .map((item) => item.trim())
    .filter(Boolean);
}

function mergePrefillText(currentValue: string, nextValue?: string) {
  const normalized = nextValue?.trim();
  return normalized ? normalized : currentValue;
}

function mergePrefillList(currentValue: string, nextValue?: string[]) {
  return nextValue && nextValue.length > 0 ? nextValue.join("，") : currentValue;
}

function serializePrefillText(value?: string) {
  return value?.trim() || "";
}

function serializePrefillList(value?: string[]) {
  return value && value.length > 0 ? value.join("，") : "";
}

function resolvePrefillText(
  currentValue: string,
  nextValue: string | undefined,
  previousValue: string,
  resetStaleValue: boolean,
) {
  const mergedValue = mergePrefillText(currentValue, nextValue);
  if (!resetStaleValue || mergedValue !== currentValue || currentValue !== previousValue) {
    return mergedValue;
  }
  return "";
}

function resolvePrefillList(
  currentValue: string,
  nextValue: string[] | undefined,
  previousValue: string,
  resetStaleValue: boolean,
) {
  const mergedValue = mergePrefillList(currentValue, nextValue);
  if (!resetStaleValue || mergedValue !== currentValue || currentValue !== previousValue) {
    return mergedValue;
  }
  return "";
}

export function AdvisorBuildForm({ onCreated }: AdvisorBuildFormProps = {}) {
  const [view, setView] = useState<BuildFormView>("idle");
  const [name, setName] = useState("");
  const [focus, setFocus] = useState("");
  const [useCase, setUseCase] = useState("");
  const [notes, setNotes] = useState("");
  const [referenceUrls, setReferenceUrls] = useState("");
  const [bestFor, setBestFor] = useState("");
  const [notBestFor, setNotBestFor] = useState("");
  const [categories, setCategories] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [message, setMessage] = useState("");
  const [showAdvanced, setShowAdvanced] = useState(false);
  const [prefill, setPrefill] = useState<AdvisorCreatePrefill | null>(null);
  const [candidates, setCandidates] = useState<AdvisorCreateCandidate[]>([]);
  const lastAppliedPrefillRef = useRef<AdvisorCreatePrefill | null>(null);
  const isAnalyzing = view === "analyzing";

  function invalidateDraft() {
    setCandidates([]);
    setPrefill(null);
    setView("idle");
    setMessage("");
  }

  function updateName(nextValue: string) {
    setName(nextValue);
    if (view === "draft_confirm" || view === "candidate_choice") {
      invalidateDraft();
    }
  }

  function updateUseCase(nextValue: string) {
    setUseCase(nextValue);
    if (view === "draft_confirm" || view === "candidate_choice") {
      invalidateDraft();
    }
  }

  function applyPrefill(nextPrefill: AdvisorCreatePrefill) {
    const previousPrefill = lastAppliedPrefillRef.current;
    const directionChanged =
      previousPrefill !== null &&
      serializePrefillText(previousPrefill.name) !== serializePrefillText(nextPrefill.name);

    setPrefill(nextPrefill);
    setName((currentValue) => mergePrefillText(currentValue, nextPrefill.name));
    setFocus((currentValue) =>
      resolvePrefillText(
        currentValue,
        nextPrefill.focus,
        serializePrefillText(previousPrefill?.focus),
        directionChanged,
      ),
    );
    setUseCase((currentValue) => mergePrefillText(currentValue, nextPrefill.useCase));
    setCategories((currentValue) =>
      resolvePrefillList(
        currentValue,
        nextPrefill.categories,
        serializePrefillList(previousPrefill?.categories),
        directionChanged,
      ),
    );
    setBestFor((currentValue) =>
      resolvePrefillList(
        currentValue,
        nextPrefill.bestFor,
        serializePrefillList(previousPrefill?.bestFor),
        directionChanged,
      ),
    );
    setNotBestFor((currentValue) =>
      resolvePrefillList(
        currentValue,
        nextPrefill.notBestFor,
        serializePrefillList(previousPrefill?.notBestFor),
        directionChanged,
      ),
    );
    setNotes((currentValue) => mergePrefillText(currentValue, nextPrefill.notes));
    lastAppliedPrefillRef.current = nextPrefill;
    setView("draft_confirm");
  }

  async function handleIntake(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmedName = name.trim();
    if (!trimmedName) {
      setMessage("先输入你想创建的人物、主题或顾问能力。");
      return;
    }

    setIsSubmitting(true);
    setMessage("");
    setCandidates([]);
    setPrefill(null);
    setView("analyzing");
    try {
      // Temporary bridge: preserve the old single-input create-page behavior
      // until Task 4 adds an explicit persona/direction selector.
      const creationType = inferTemporaryCreationType(trimmedName);
      const result = await requestAdvisorCreateIntake({
        query: trimmedName,
        creationType,
        useCase: useCase.trim() || undefined,
        notes: notes.trim() || undefined,
      });

      if (result.mode === "direct_build") {
        applyPrefill(result.prefill);
        return;
      }

      setCandidates(result.candidates);
      setView("candidate_choice");
    } catch (error) {
      setView("idle");
      setMessage(
        error instanceof Error
          ? error.message
          : "创建顾问入口判断失败，请检查后端是否已启动。",
      );
    } finally {
      setIsSubmitting(false);
    }
  }

  function applyCandidate(candidate: AdvisorCreateCandidate) {
    applyPrefill(candidate.prefill);
  }

  function resetToIdle() {
    invalidateDraft();
  }

  async function handleCreate(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmedName = name.trim();
    if (!trimmedName) {
      setMessage("先输入你想创建的人物、主题或顾问能力。");
      setView("idle");
      return;
    }

    setIsSubmitting(true);
    setMessage("");
    try {
      const build = await createAdvisorBuild({
        name: trimmedName,
        focus: focus.trim() || undefined,
        use_case: useCase.trim() || undefined,
        notes: notes.trim() || undefined,
        reference_urls: parseList(referenceUrls),
        best_for: parseList(bestFor),
        not_best_for: parseList(notBestFor),
        categories: parseList(categories),
      });
      if (onCreated) {
        onCreated(build.id);
      } else {
        window.location.href = `/advisor-builds/${build.id}`;
      }
    } catch (error) {
      setMessage(
        error instanceof Error
          ? error.message
          : "创建任务失败，请检查后端是否已启动。",
      );
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <form
      className="advisor-build-form"
      onSubmit={view === "draft_confirm" ? handleCreate : handleIntake}
    >
      <section className="advisor-build-stage advisor-build-stage-primary">
        <div className="advisor-build-stage-head">
          <div>
            <p className="advisor-build-stage-eyebrow">第一步</p>
            <h2>先告诉系统，你想生成谁</h2>
            <p>
              先描述你想创建的人物、主题或顾问方向。系统会先判断是直接生成初稿，还是先给你几个候选方向。
            </p>
          </div>
        </div>

        <div className="advisor-build-intro advisor-build-intro-compact">
          <p>推荐写法：`人物名（身份说明）`、`主题名 - 场景说明`，例如 `Jeff Cavaliere（油管健身博主）`、`AI 增长顾问 - 面向 SaaS 产品`。</p>
        </div>

        <div className="advisor-build-field">
          <label htmlFor="advisor-build-name">想创建谁？</label>
          <input
            disabled={isAnalyzing}
            id="advisor-build-name"
            onChange={(event) => updateName(event.target.value)}
            placeholder="例如：李想、Jeff Cavaliere（油管健身博主）、小红书增长顾问"
            type="text"
            value={name}
          />
        </div>

        <div className="advisor-build-field">
          <label htmlFor="advisor-build-use-case">希望 TA 主要帮你做什么？</label>
          <textarea
            disabled={isAnalyzing}
            id="advisor-build-use-case"
            onChange={(event) => updateUseCase(event.target.value)}
            placeholder="可选。例如：帮我判断产品方向、拆解训练计划、优化内容增长。"
            rows={3}
            value={useCase}
          />
        </div>
      </section>

      <div className="advisor-build-advanced advisor-build-stage advisor-build-stage-secondary">
        <button
          aria-expanded={showAdvanced}
          className="advisor-build-advanced-toggle"
          onClick={() => setShowAdvanced((current) => !current)}
          type="button"
        >
          {showAdvanced ? "收起补充资料和高级设置" : "展开补充资料和高级设置"}
        </button>
        {showAdvanced ? (
          <div className="advisor-build-advanced-panel">
            <div className="advisor-build-stage-head advisor-build-stage-head-inline">
              <div>
                <p className="advisor-build-stage-eyebrow">第二步</p>
                <h2>补充研究线索</h2>
                <p>这部分不是必须，但会明显提升人物还原度、适用边界和路由关键词质量。</p>
              </div>
            </div>

            <div className="advisor-build-field">
              <label htmlFor="advisor-build-focus">聚焦方向</label>
              <input
                disabled={isAnalyzing}
                id="advisor-build-focus"
                onChange={(event) => setFocus(event.target.value)}
                placeholder="例如：产品战略、职业选择、内容增长"
                type="text"
                value={focus}
              />
            </div>

            <div className="advisor-build-field">
              <label htmlFor="advisor-build-reference-urls">参考链接</label>
              <textarea
                disabled={isAnalyzing}
                id="advisor-build-reference-urls"
                onChange={(event) => setReferenceUrls(event.target.value)}
                placeholder="每行一个链接，最多 5 个。参考链接能提高准确度，但不是必须。"
                rows={4}
                value={referenceUrls}
              />
              <small>系统会尽量读取链接内容；读取失败也会继续基于你的输入生成。</small>
            </div>

            <div className="advisor-build-grid">
              <div className="advisor-build-field">
                <label htmlFor="advisor-build-best-for">适合咨询的问题</label>
                <textarea
                  disabled={isAnalyzing}
                  id="advisor-build-best-for"
                  onChange={(event) => setBestFor(event.target.value)}
                  placeholder="例如：产品取舍、增长策略、关键决策复盘"
                  rows={4}
                  value={bestFor}
                />
              </div>
              <div className="advisor-build-field">
                <label htmlFor="advisor-build-not-best-for">不适合处理的问题</label>
                <textarea
                  disabled={isAnalyzing}
                  id="advisor-build-not-best-for"
                  onChange={(event) => setNotBestFor(event.target.value)}
                  placeholder="例如：医疗诊断、法律结论、实时投资建议"
                  rows={4}
                  value={notBestFor}
                />
              </div>
            </div>

            <div className="advisor-build-field">
              <label htmlFor="advisor-build-categories">分类或标签</label>
              <input
                disabled={isAnalyzing}
                id="advisor-build-categories"
                onChange={(event) => setCategories(event.target.value)}
                placeholder="例如：产品、创业、增长"
                type="text"
                value={categories}
              />
              <small>可用换行、逗号、顿号分隔多个标签。</small>
            </div>

            <div className="advisor-build-field">
              <label htmlFor="advisor-build-notes">补充说明</label>
              <textarea
                disabled={isAnalyzing}
                id="advisor-build-notes"
                onChange={(event) => setNotes(event.target.value)}
                placeholder="可以写这位顾问的语气、禁区、你希望他重点帮助用户处理的问题。"
                rows={5}
                value={notes}
              />
            </div>
          </div>
        ) : null}
      </div>

      {view === "candidate_choice" ? (
        <section aria-label="候选顾问方向" className="advisor-build-stage advisor-build-stage-secondary">
          <div className="advisor-build-stage-head advisor-build-stage-head-inline">
            <div>
              <p className="advisor-build-stage-eyebrow">方向判断</p>
              <h2>先选一个更合适的顾问方向</h2>
              <p>这些候选只用于创建新的顾问初稿，不会跳转到现有顾问对话。</p>
            </div>
          </div>
          <div className="advisor-build-candidate-grid">
            {candidates.map((candidate) => (
              <article key={candidate.key} className="advisor-build-launchpad-card">
                <div className="advisor-build-candidate-copy">
                  <strong>{candidate.name}</strong>
                  <p className="advisor-build-candidate-core">{candidate.coreLens}</p>
                  <div className="advisor-build-candidate-section">
                    <h3>为什么适合你</h3>
                    <p>{candidate.whyFit}</p>
                  </div>
                  <div className="advisor-build-candidate-section">
                    <h3>适用边界</h3>
                    <p>{candidate.limitations}</p>
                  </div>
                </div>
                <div className="advisor-build-candidate-actions">
                  <button
                    className="advisor-build-candidate-cta"
                    type="button"
                    onClick={() => applyCandidate(candidate)}
                  >
                    按此方向创建
                  </button>
                </div>
              </article>
            ))}
          </div>
          <button
            className="advisor-build-candidate-reset"
            type="button"
            onClick={resetToIdle}
          >
            重新描述我的需求
          </button>
        </section>
      ) : null}

      {view === "draft_confirm" && prefill ? (
        <section className="advisor-build-stage advisor-build-stage-secondary" aria-label="顾问初稿确认">
          <div className="advisor-build-stage-head advisor-build-stage-head-inline">
            <div>
              <p className="advisor-build-stage-eyebrow">初稿确认</p>
              <h2>确认后开始生成</h2>
              <p>已为你整理出「{prefill.name}」的初稿信息，你还可以继续补充或修改后再生成。</p>
            </div>
          </div>
        </section>
      ) : null}

      <div className="advisor-build-actions">
        <a className="advisor-selection-clear" href="/advisors">
          返回顾问列表
        </a>
        <button
          className="advisor-selection-start"
          disabled={isSubmitting || view === "candidate_choice"}
          type="submit"
        >
          {isSubmitting
            ? view === "draft_confirm"
              ? "正在生成任务…"
              : "正在判断方向…"
            : view === "draft_confirm"
              ? "开始生成顾问"
              : "开始判断并生成"}
        </button>
      </div>

      {message ? (
        <p className="advisor-selection-alert" role="alert">
          {message}
        </p>
      ) : null}
    </form>
  );
}
