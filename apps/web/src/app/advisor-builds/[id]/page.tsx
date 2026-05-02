import React from "react";

import { AdvisorBuildDetail } from "../../../components/advisors/advisor-build-detail";

type AdvisorBuildPageProps = {
  params: Promise<{
    id: string;
  }>;
};

export default async function AdvisorBuildPage({ params }: AdvisorBuildPageProps) {
  const resolvedParams = await params;

  return (
    <main className="page-shell advisor-page">
      <section className="hero-card advisor-hero">
        <div className="advisor-hero-header">
          <div className="advisor-hero-copy">
            <p className="eyebrow">创建顾问</p>
            <h1 className="page-hero-title advisor-page-title">
              <span className="page-hero-title-top">正在生成</span>
              <span className="page-hero-title-bottom">新的顾问 Skill</span>
            </h1>
            <p className="page-hero-intro">
              这里会展示任务进度、资料读取、路由画像、Skill 预览和发布入口。
            </p>
          </div>
          <div className="advisor-hero-actions">
            <a className="history-back-link" href="/advisors">
              返回顾问列表
            </a>
          </div>
        </div>
      </section>
      <AdvisorBuildDetail buildId={resolvedParams.id} />
    </main>
  );
}
