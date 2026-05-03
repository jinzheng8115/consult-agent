import React from "react";

import { AdvisorDiscovery } from "../../components/advisors/advisor-discovery";
import { buildAdvisorCatalog } from "../../lib/advisor-catalog";
import { listPersonas } from "../../lib/api";

type AdvisorsPageProps = {
  searchParams?: Promise<{
    mode?: string;
    q?: string;
  }>;
};

export default async function AdvisorsPage({ searchParams }: AdvisorsPageProps = {}) {
  const resolvedSearchParams = searchParams ? await searchParams : {};
  const initialSelectionMode =
    resolvedSearchParams.mode === "compare" || resolvedSearchParams.mode === "multi"
      ? "compare"
      : "single";
  const initialCompareChoice = resolvedSearchParams.mode === "multi" ? "manual" : "auto";
  const initialQuestion = resolvedSearchParams.q?.trim() ?? "";
  const personas = await listPersonas();
  const { advisors, categories, defaultCategorySlug } = buildAdvisorCatalog(personas);

  return (
    <main className="page-shell advisor-page">
      <section className="hero-card advisor-hero">
        <div className="advisor-hero-header">
          <div className="advisor-hero-copy">
            <p className="eyebrow">顾问发现页</p>
            <h1 className="page-hero-title advisor-page-title">
              <span className="page-hero-title-top">想先看看</span>
              <span className="page-hero-title-bottom">谁适合聊这件事</span>
            </h1>
            <p className="page-hero-intro">
              从你现在的题目出发，先挑一个最对路的视角；也可以直接打开全部顾问，自己比一比。
            </p>
          </div>
          <div className="advisor-hero-actions">
            <a className="history-back-link advisor-create-link" href="/advisors/new">
              创建新顾问
            </a>
            <a className="history-back-link" href="/">
              返回首页
            </a>
          </div>
        </div>
      </section>
      <AdvisorDiscovery
        advisors={advisors}
        categories={categories}
        defaultCategorySlug={defaultCategorySlug}
        initialCompareChoice={initialCompareChoice}
        initialQuestion={initialQuestion}
        initialSelectionMode={initialSelectionMode}
        showManageLinks
      />
    </main>
  );
}
