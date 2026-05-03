"use client";

import React, { useMemo, useState } from "react";

import { requestAdvisorRouting } from "../../lib/api";
import type { AdvisorCatalogItem, AdvisorCategory } from "../../lib/advisor-catalog";

type AdvisorDiscoveryProps = {
  advisors: AdvisorCatalogItem[];
  categories: AdvisorCategory[];
  defaultCategorySlug: string;
  initialCompareChoice?: CompareChoice;
  initialQuestion?: string;
  initialSelectionMode?: SelectionMode;
  showManageLinks?: boolean;
};

type CompareChoice = "auto" | "manual";
type DiscoveryMode = "category" | "all";
type SelectionMode = "single" | "compare";

type RecommendedAdvisorState = {
  confidence: number;
  reason: string;
  slugs: string[];
};

export function AdvisorDiscovery({
  advisors,
  categories,
  defaultCategorySlug,
  initialCompareChoice = "auto",
  initialQuestion = "",
  initialSelectionMode = "single",
  showManageLinks = false,
}: AdvisorDiscoveryProps) {
  const [mode, setMode] = useState<DiscoveryMode>(
    initialSelectionMode === "compare" ? "all" : "category",
  );
  const [selectionMode, setSelectionMode] = useState<SelectionMode>(initialSelectionMode);
  const [compareChoice, setCompareChoice] = useState<CompareChoice>(initialCompareChoice);
  const [selectedAdvisorSlugs, setSelectedAdvisorSlugs] = useState<string[]>([]);
  const [questionDraft, setQuestionDraft] = useState(initialQuestion.trim());
  const [selectionMessage, setSelectionMessage] = useState("");
  const [activeCategorySlug, setActiveCategorySlug] = useState(defaultCategorySlug);
  const [query, setQuery] = useState("");
  const [recommendedAdvisors, setRecommendedAdvisors] =
    useState<RecommendedAdvisorState | null>(null);
  const [isRecommending, setIsRecommending] = useState(false);
  const trimmedQuestion = questionDraft.trim();

  const advisorsByCategory = useMemo(
    () =>
      categories.map((category) => ({
        ...category,
        advisors: advisors.filter((advisor) => advisor.categorySlug === category.slug),
      })),
    [advisors, categories],
  );

  const activeCategory =
    advisorsByCategory.find((category) => category.slug === activeCategorySlug) ??
    advisorsByCategory[0];
  const baseVisibleAdvisors = mode === "all" ? advisors : activeCategory?.advisors ?? [];
  const normalizedQuery = query.trim().toLowerCase();
  const visibleAdvisors = normalizedQuery
    ? baseVisibleAdvisors.filter((advisor) =>
        `${advisor.displayName} ${advisor.summary} ${advisor.categoryName}`
          .toLowerCase()
          .includes(normalizedQuery),
      )
    : baseVisibleAdvisors;

  const recommendedAdvisorItems = useMemo(
    () =>
      recommendedAdvisors
        ? recommendedAdvisors.slugs
            .map((slug) => advisors.find((advisor) => advisor.slug === slug))
            .filter((advisor): advisor is AdvisorCatalogItem => Boolean(advisor))
        : [],
    [advisors, recommendedAdvisors],
  );
  const manualCompareHref = buildCompareHref(selectedAdvisorSlugs);
  const recommendedCompareHref = buildCompareHref(recommendedAdvisors?.slugs ?? [], {
    routeConfidence: recommendedAdvisors?.confidence,
    routeReason: recommendedAdvisors?.reason,
  });

  function buildCompareHref(
    advisorSlugs: string[],
    routeMeta?: { routeConfidence?: number; routeReason?: string },
  ) {
    const params = new URLSearchParams();
    params.set("q", trimmedQuestion);
    params.set("personas", advisorSlugs.join(","));
    if (routeMeta?.routeReason) {
      params.set("routeReason", routeMeta.routeReason);
    }
    if (typeof routeMeta?.routeConfidence === "number") {
      params.set("routeConfidence", String(routeMeta.routeConfidence));
    }
    return `/compare?${params.toString()}`;
  }

  function switchToCompareChoice(nextChoice: CompareChoice) {
    setCompareChoice(nextChoice);
    setSelectionMessage("");
  }

  function toggleAdvisorSelection(slug: string) {
    setSelectionMessage("");
    setSelectedAdvisorSlugs((current) => {
      if (current.includes(slug)) {
        return current.filter((item) => item !== slug);
      }

      if (current.length >= 3) {
        setSelectionMessage("最多选择 3 位顾问，方便你比较观点而不被信息淹没。");
        return current;
      }

      return [...current, slug];
    });
  }

  async function handleRecommendAdvisors() {
    if (!trimmedQuestion) {
      setSelectionMessage("先输入你想咨询的问题，我再帮你推荐顾问。");
      return;
    }

    if (isRecommending) {
      return;
    }

    setSelectionMessage("");
    setIsRecommending(true);
    try {
      const decision = await requestAdvisorRouting({
        question: trimmedQuestion,
        mode: "compare",
        candidatePersonaSlugs: advisors.map((advisor) => advisor.slug),
      });
      const slugs = Array.from(
        new Set([decision.primaryAdvisorSlug, ...decision.backupAdvisorSlugs].filter(Boolean)),
      ).slice(0, 3);
      setRecommendedAdvisors({
        confidence: decision.confidence,
        reason: decision.reason,
        slugs,
      });
    } catch {
      setSelectionMessage("这次推荐没有成功，你可以再试一次，或改为手动选择顾问。");
    } finally {
      setIsRecommending(false);
    }
  }

  function handleBlockedManualStart() {
    setSelectionMessage(
      trimmedQuestion
        ? "先选择至少 1 位顾问，再开始多顾问咨询。"
        : "先补充一个问题，顾问才能围绕同一件事给建议。",
    );
  }

  function renderAdvisorBrowser() {
    return (
      <>
        <div className="advisor-mode-switch" role="group" aria-label="顾问浏览模式">
          <button
            aria-pressed={mode === "category"}
            className="advisor-mode-button"
            onClick={() => setMode("category")}
            type="button"
          >
            按类别挑选
          </button>
          <button
            aria-pressed={mode === "all"}
            className="advisor-mode-button"
            onClick={() => setMode("all")}
            type="button"
          >
            查看全部
          </button>
        </div>

        <div className="advisor-search-row">
          <label className="sr-only" htmlFor="advisor-search">
            搜索顾问
          </label>
          <input
            id="advisor-search"
            aria-label="搜索顾问"
            placeholder="搜索顾问名字、擅长方向或问题类型"
            type="text"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
          />
        </div>

        {mode === "category" ? (
          <div className="advisor-category-panel">
            <div className="advisor-category-list" role="list" aria-label="顾问类别">
              {advisorsByCategory.map((category) => {
                const isActive = category.slug === activeCategorySlug;
                const count = category.advisors.length;

                return (
                  <button
                    key={category.slug}
                    aria-pressed={isActive}
                    className="advisor-category-chip"
                    onClick={() => setActiveCategorySlug(category.slug)}
                    type="button"
                  >
                    <span>{category.name}</span>
                    <small>{count} 位顾问</small>
                  </button>
                );
              })}
            </div>
            <p className="advisor-category-description">
              {activeCategory?.description ?? "按你眼下最在意的问题来挑就行。"}
            </p>
          </div>
        ) : null}

        <div className="advisor-results-meta" aria-live="polite">
          {mode === "all"
            ? `当前显示全部 ${visibleAdvisors.length} 位顾问`
            : `当前分类：${activeCategory?.name ?? "未分类"}，共 ${visibleAdvisors.length} 位顾问`}
        </div>

        {visibleAdvisors.length ? (
          <div className="advisor-grid">
            {visibleAdvisors.map((advisor) => {
              const selectedIndex = selectedAdvisorSlugs.indexOf(advisor.slug);
              const isSelected = selectedIndex >= 0;

              return (
                <article
                  key={advisor.slug}
                  className="advisor-card"
                  data-selected={
                    selectionMode === "compare" && compareChoice === "manual" && isSelected
                      ? "true"
                      : undefined
                  }
                >
                  {selectionMode === "compare" && compareChoice === "manual" ? (
                    <button
                      aria-label={`${isSelected ? "取消选择" : "选择"} ${advisor.displayName}`}
                      aria-pressed={isSelected}
                      className="advisor-card-main advisor-card-select-button"
                      onClick={() => toggleAdvisorSelection(advisor.slug)}
                      type="button"
                    >
                      <span className="advisor-card-selection-head">
                        <span className="persona-kicker">{advisor.categoryName}</span>
                        {isSelected ? (
                          <span className="advisor-selected-badge" aria-label={`第 ${selectedIndex + 1} 位`}>
                            {selectedIndex + 1}
                          </span>
                        ) : null}
                      </span>
                      <span className="advisor-card-title">{advisor.displayName}</span>
                      <span className="advisor-card-summary">{advisor.summary}</span>
                    </button>
                  ) : (
                    <>
                      <a
                        className="advisor-card-main"
                        href={advisor.detailHref}
                        aria-label={`查看顾问 ${advisor.displayName}`}
                      >
                        <p className="persona-kicker">{advisor.categoryName}</p>
                        <h3>{advisor.displayName}</h3>
                        <p>{advisor.summary}</p>
                      </a>
                      <div className="advisor-card-actions">
                        <a href={advisor.detailHref}>查看详情</a>
                        {showManageLinks && advisor.isEditable ? (
                          <a className="advisor-card-manage-link" href={`${advisor.detailHref}#manage`}>
                            管理
                          </a>
                        ) : null}
                        <a href={advisor.chatHref}>直接开聊</a>
                      </div>
                    </>
                  )}
                </article>
              );
            })}
          </div>
        ) : (
          <div className="advisor-empty-state">
            <p>
              {normalizedQuery
                ? "没有找到匹配的顾问，换个关键词试试。"
                : "这一类顾问还在整理中，先切到别的类别看看。"}
            </p>
          </div>
        )}
      </>
    );
  }

  return (
    <section
      className="advisor-discovery"
      aria-labelledby="advisor-discovery-title"
      data-compare-prep={selectionMode === "compare" ? "true" : undefined}
    >
      <div className="section-heading advisor-discovery-heading">
        <h2 id="advisor-discovery-title">
          {selectionMode === "compare" ? "准备一次多顾问咨询" : "挑一位适合现在问题的顾问"}
        </h2>
        <p>
          {selectionMode === "compare"
            ? "你可以让系统先推荐一组互补顾问，也可以自己挑最多 3 位顾问。"
            : "先按类别缩小范围；如果你想自己逛一圈，也可以直接查看全部。"}
        </p>
      </div>

      {selectionMode === "compare" ? (
        <div className="advisor-compare-prep">
          <div className="advisor-question-card">
            <label htmlFor="advisor-compare-question">这次想让几位顾问一起看什么？</label>
            <input
              id="advisor-compare-question"
              aria-label="多顾问咨询问题"
              onChange={(event) => {
                setQuestionDraft(event.target.value);
                setRecommendedAdvisors(null);
                if (selectionMessage && event.target.value.trim()) {
                  setSelectionMessage("");
                }
              }}
              placeholder="例如：我现在该不该换工作？"
              type="text"
              value={questionDraft}
            />
          </div>

          <div className="advisor-compare-choice-grid" role="group" aria-label="多顾问咨询方式">
            <button
              aria-pressed={compareChoice === "auto"}
              className="advisor-compare-choice-card"
              onClick={() => switchToCompareChoice("auto")}
              type="button"
            >
              <span>系统智能推荐</span>
              <small>适合还不知道该找谁，系统会按问题挑 2-3 位互补顾问。</small>
            </button>
            <button
              aria-pressed={compareChoice === "manual"}
              className="advisor-compare-choice-card"
              onClick={() => switchToCompareChoice("manual")}
              type="button"
            >
              <span>手动选择顾问</span>
              <small>适合你已经有想听的视角，最多自己选择 3 位顾问。</small>
            </button>
          </div>

          {compareChoice === "auto" ? (
            <div className="advisor-recommendation-panel">
              <div className="advisor-recommendation-copy">
                <strong>先让系统帮你组队</strong>
                <p>输入问题后，我会挑一位主顾问和几位补充视角，确认后再开始回答。</p>
              </div>
              <button
                className="advisor-selection-start"
                disabled={isRecommending}
                onClick={handleRecommendAdvisors}
                type="button"
              >
                {isRecommending ? "正在推荐顾问…" : "生成推荐顾问"}
              </button>

              {recommendedAdvisorItems.length ? (
                <div className="advisor-recommendation-result">
                  <p className="advisor-recommendation-title">系统推荐了这几位顾问</p>
                  <div className="advisor-recommendation-list">
                    {recommendedAdvisorItems.map((advisor, index) => (
                      <article key={advisor.slug} className="advisor-recommendation-item">
                        <span>{index === 0 ? "主顾问" : "补充视角"}</span>
                        <strong>{advisor.displayName}</strong>
                        <p>{advisor.summary}</p>
                      </article>
                    ))}
                  </div>
                  <p className="advisor-selection-alert">{recommendedAdvisors?.reason}</p>
                  <a className="advisor-selection-start" href={recommendedCompareHref}>
                    开始多顾问咨询
                  </a>
                </div>
              ) : null}
            </div>
          ) : (
            <>
              {renderAdvisorBrowser()}
              <div className="advisor-selection-bar" aria-live="polite">
                <div className="advisor-selection-status">
                  <strong>已选择 {selectedAdvisorSlugs.length}/3 位顾问</strong>
                  <span>
                    {selectedAdvisorSlugs.length === 1
                      ? "多顾问咨询建议选择 2-3 位；如果只想聊一位，也可以进入单聊。"
                      : "最多保留三个视角，方便你在同一个问题上比较判断。"}
                  </span>
                </div>
                <div className="advisor-selection-actions">
                  <button
                    className="advisor-selection-clear"
                    onClick={() => {
                      setSelectedAdvisorSlugs([]);
                      setSelectionMessage("");
                    }}
                    type="button"
                  >
                    清空选择
                  </button>
                  {trimmedQuestion && selectedAdvisorSlugs.length > 0 ? (
                    <a className="advisor-selection-start" href={manualCompareHref}>
                      开始多顾问咨询
                    </a>
                  ) : (
                    <button
                      className="advisor-selection-start"
                      disabled={selectedAdvisorSlugs.length === 0}
                      onClick={handleBlockedManualStart}
                      type="button"
                    >
                      开始多顾问咨询
                    </button>
                  )}
                </div>
              </div>
            </>
          )}

          {selectionMessage ? (
            <p className="advisor-selection-alert" role="alert">
              {selectionMessage}
            </p>
          ) : null}
        </div>
      ) : (
        renderAdvisorBrowser()
      )}
    </section>
  );
}
