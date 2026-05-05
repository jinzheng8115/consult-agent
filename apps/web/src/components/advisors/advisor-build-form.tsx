"use client";

import React, { useMemo, useRef, useState } from "react";

import {
  type AdvisorCreateCandidate,
  type AdvisorCreatePrefill,
  createAdvisorBuild,
  requestAdvisorCreateIntake,
  uploadAdvisorSource,
} from "../../lib/api";

type AdvisorBuildFormProps = {
  onCreated?: (buildId: string) => void;
};

type BuildFormView = "idle" | "analyzing" | "candidate_choice" | "draft_confirm";
type IntakeCreationType = "persona" | "direction";

type CreationTypeCopy = {
  title: string;
  summary: string;
  promptLabel: string;
  promptPlaceholder: string;
  useCaseLabel: string;
  useCasePlaceholder: string;
  intro: string;
  advancedHint: string;
  emptyPromptMessage: string;
};

const CREATION_TYPE_COPY: Record<IntakeCreationType, CreationTypeCopy> = {
  persona: {
    title: "创建人物顾问",
    summary: "适合你已经知道想复刻谁的思维方式，只需要补一句身份说明或使用场景。",
    promptLabel: "想创建哪位人物顾问？",
    promptPlaceholder: "例如：段永平、Jeff Cavaliere（油管健身博主）",
    useCaseLabel: "你最希望 TA 帮你处理什么场景？",
    useCasePlaceholder: "可选。例如：帮我拆投资判断、训练动作、产品策略。",
    intro: "推荐写法：`人物名（身份说明）`。如果你已经知道具体人物，系统会直接整理成顾问初稿。",
    advancedHint: "这部分不是必须，但会提升人物还原度、边界和研究质量。",
    emptyPromptMessage: "先输入你想创建的人物顾问。",
  },
  direction: {
    title: "创建方向顾问",
    summary: "适合你只知道想解决什么问题，还不确定应该抽象成哪一类顾问。",
    promptLabel: "你想创建什么方向顾问？",
    promptPlaceholder: "例如：我总是在加密货币里追涨杀跌，想做一个顾问帮我纠偏",
    useCaseLabel: "这个顾问最常出现在哪些场景？",
    useCasePlaceholder: "可选。例如：帮我复盘最近几次交易、判断创业方向、校准内容策略。",
    intro: "推荐直接描述你的问题、场景和限制条件。系统会先给出 1 个主推荐方向，再给 2 个备选。",
    advancedHint: "可继续补充边界、标签和参考资料，帮助候选方向更贴近你的真实需求。",
    emptyPromptMessage: "先输入你想创建的顾问方向。",
  },
};

function parseList(value: string) {
  return value
    .split(/[\n,，、]/)
    .map((item) => item.trim())
    .filter(Boolean);
}

function parseSourceTexts(value: string) {
  return value
    .split(/\n{2,}/)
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
  const [creationType, setCreationType] = useState<IntakeCreationType | null>(null);
  const [name, setName] = useState("");
  const [focus, setFocus] = useState("");
  const [useCase, setUseCase] = useState("");
  const [notes, setNotes] = useState("");
  const [referenceUrls, setReferenceUrls] = useState("");
  const [sourceTexts, setSourceTexts] = useState("");
  const [sourceFiles, setSourceFiles] = useState<File[]>([]);
  const [bestFor, setBestFor] = useState("");
  const [notBestFor, setNotBestFor] = useState("");
  const [categories, setCategories] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [message, setMessage] = useState("");
  const [showAdvanced, setShowAdvanced] = useState(false);
  const [prefill, setPrefill] = useState<AdvisorCreatePrefill | null>(null);
  const [normalizedNeed, setNormalizedNeed] = useState("");
  const [candidates, setCandidates] = useState<AdvisorCreateCandidate[]>([]);
  const lastAppliedPrefillRef = useRef<AdvisorCreatePrefill | null>(null);
  const isAnalyzing = view === "analyzing";
  const activeCopy = creationType ? CREATION_TYPE_COPY[creationType] : null;
  const orderedCandidates = useMemo(
    () =>
      [...candidates].sort((left, right) => {
        if (left.candidateRank === right.candidateRank) {
          return left.name.localeCompare(right.name, "zh-Hans-CN");
        }
        return left.candidateRank === "primary" ? -1 : 1;
      }),
    [candidates],
  );

  function invalidateDraft() {
    setCandidates([]);
    setNormalizedNeed("");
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

  function handleCreationTypeChange(nextType: IntakeCreationType) {
    setMessage("");
    if (creationType !== nextType && (view === "draft_confirm" || view === "candidate_choice")) {
      invalidateDraft();
    }
    setCreationType(nextType);
  }

  function applyPrefill(nextPrefill: AdvisorCreatePrefill) {
    const previousPrefill = lastAppliedPrefillRef.current;
    const directionChanged =
      previousPrefill !== null &&
      serializePrefillText(previousPrefill.name) !== serializePrefillText(nextPrefill.name);

    setPrefill(nextPrefill);
    setNormalizedNeed("");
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

    if (!creationType) {
      setMessage("先选择你要创建的人物顾问或方向顾问。");
      return;
    }

    const trimmedName = name.trim();
    if (!trimmedName) {
      setMessage(activeCopy?.emptyPromptMessage ?? "先补充创建内容。");
      return;
    }

    setIsSubmitting(true);
    setMessage("");
    setCandidates([]);
    setNormalizedNeed("");
    setPrefill(null);
    setView("analyzing");
    try {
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

      setNormalizedNeed(result.normalizedNeed);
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
      setMessage(activeCopy?.emptyPromptMessage ?? "先补充创建内容。");
      setView("idle");
      return;
    }

    setIsSubmitting(true);
    setMessage("");
    try {
      const uploadedSourceIds = sourceFiles.length > 0
        ? (
          await Promise.all(sourceFiles.map((file) => uploadAdvisorSource(file)))
        ).flatMap((result) => result.items.map((item) => item.sourceId))
        : [];
      const build = await createAdvisorBuild({
        name: trimmedName,
        focus: focus.trim() || undefined,
        use_case: useCase.trim() || undefined,
        notes: notes.trim() || undefined,
        reference_urls: parseList(referenceUrls),
        best_for: parseList(bestFor),
        not_best_for: parseList(notBestFor),
        categories: parseList(categories),
        source_ids: uploadedSourceIds,
        source_texts: parseSourceTexts(sourceTexts),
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
            <h2>先选择你要创建的顾问类型</h2>
            <p>人物顾问和方向顾问走的是两条不同链路。先定类型，后面的判断和研究才会更稳定。</p>
          </div>
        </div>

        <div className="advisor-build-type-grid">
          {(["persona", "direction"] as IntakeCreationType[]).map((option) => {
            const copy = CREATION_TYPE_COPY[option];
            const isActive = creationType === option;
            return (
              <button
                key={option}
                aria-label={copy.title}
                aria-pressed={isActive}
                className={`advisor-build-type-card${isActive ? " is-active" : ""}`}
                onClick={() => handleCreationTypeChange(option)}
                type="button"
              >
                <span>{option === "persona" ? "人物顾问" : "方向顾问"}</span>
                <strong>{copy.title}</strong>
                <p>{copy.summary}</p>
              </button>
            );
          })}
        </div>
      </section>

      {activeCopy ? (
        <>
          <section className="advisor-build-stage advisor-build-stage-secondary">
            <div className="advisor-build-stage-head">
              <div>
                <p className="advisor-build-stage-eyebrow">第二步</p>
                <h2>{activeCopy.title}</h2>
                <p>{activeCopy.summary}</p>
              </div>
            </div>

            <div className="advisor-build-intro advisor-build-intro-compact">
              <p>{activeCopy.intro}</p>
            </div>

            <div className="advisor-build-field">
              <label htmlFor="advisor-build-name">{activeCopy.promptLabel}</label>
              <input
                disabled={isAnalyzing || isSubmitting}
                id="advisor-build-name"
                onChange={(event) => updateName(event.target.value)}
                placeholder={activeCopy.promptPlaceholder}
                type="text"
                value={name}
              />
            </div>

            <div className="advisor-build-field">
              <label htmlFor="advisor-build-use-case">{activeCopy.useCaseLabel}</label>
              <textarea
                disabled={isAnalyzing || isSubmitting}
                id="advisor-build-use-case"
                onChange={(event) => updateUseCase(event.target.value)}
                placeholder={activeCopy.useCasePlaceholder}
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
                    <p className="advisor-build-stage-eyebrow">补充资料</p>
                    <h2>让研究和草稿更贴近你的真实需求</h2>
                    <p>{activeCopy.advancedHint}</p>
                  </div>
                </div>

                <div className="advisor-build-field">
                  <label htmlFor="advisor-build-focus">聚焦方向</label>
                  <input
                    disabled={isAnalyzing || isSubmitting}
                    id="advisor-build-focus"
                    onChange={(event) => setFocus(event.target.value)}
                    placeholder="例如：产品战略、交易纪律、内容增长"
                    type="text"
                    value={focus}
                  />
                </div>

                <div className="advisor-build-field">
                  <label htmlFor="advisor-build-source-texts">补充资料文本</label>
                  <textarea
                    disabled={isAnalyzing || isSubmitting}
                    id="advisor-build-source-texts"
                    onChange={(event) => setSourceTexts(event.target.value)}
                    placeholder="可粘贴你手工整理的摘要、访谈摘录、会议笔记。用空行分隔多段资料。"
                    rows={5}
                    value={sourceTexts}
                  />
                  <small>适合补充你已经整理好的文本资料，系统会和链接研究一起使用。</small>
                </div>

                <div className="advisor-build-field">
                  <label htmlFor="advisor-build-source-files">上传资料文件</label>
                  <input
                    accept=".txt,.md,.pdf,.doc,.docx"
                    disabled={isAnalyzing || isSubmitting}
                    id="advisor-build-source-files"
                    multiple
                    onChange={(event) => setSourceFiles(Array.from(event.target.files ?? []))}
                    type="file"
                  />
                  <small>
                    支持上传访谈、笔记或整理文档。文件会先上传为 staged source，再随创建请求一起提交。
                  </small>
                  {sourceFiles.length > 0 ? (
                    <p>{`已选择 ${sourceFiles.length} 个文件：${sourceFiles.map((file) => file.name).join("，")}`}</p>
                  ) : null}
                </div>

                <div className="advisor-build-field">
                  <label htmlFor="advisor-build-reference-urls">参考链接</label>
                  <textarea
                    disabled={isAnalyzing || isSubmitting}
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
                      disabled={isAnalyzing || isSubmitting}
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
                      disabled={isAnalyzing || isSubmitting}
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
                    disabled={isAnalyzing || isSubmitting}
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
                    disabled={isAnalyzing || isSubmitting}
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
        </>
      ) : null}

      {view === "candidate_choice" ? (
        <section aria-label="候选顾问方向" className="advisor-build-stage advisor-build-stage-secondary">
          <div className="advisor-build-stage-head advisor-build-stage-head-inline">
            <div>
              <p className="advisor-build-stage-eyebrow">第三步</p>
              <h2>先选一个更合适的方向</h2>
              <p>系统已经先做过语义判断。主推荐最贴近你的原始需求，其余两个提供修正空间。</p>
            </div>
          </div>
          {normalizedNeed ? (
            <div className="advisor-build-intro advisor-build-candidate-summary">
              <p>{normalizedNeed}</p>
            </div>
          ) : null}
          <div className="advisor-build-candidate-grid">
            {orderedCandidates.map((candidate) => {
              const isPrimary = candidate.candidateRank === "primary";
              return (
                <article
                  key={candidate.key}
                  className={`advisor-build-launchpad-card advisor-build-candidate-card${isPrimary ? " is-primary" : ""}`}
                >
                  <div className="advisor-build-candidate-copy">
                    <div className="advisor-build-candidate-badge-row">
                      <span className={`advisor-build-candidate-badge${isPrimary ? " is-primary" : ""}`}>
                        {isPrimary ? "主推荐" : "备选方向"}
                      </span>
                    </div>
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
              );
            })}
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
              <p className="advisor-build-stage-eyebrow">第三步</p>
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
