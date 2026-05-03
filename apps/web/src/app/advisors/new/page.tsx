import React from "react";

import { AdvisorBuildForm } from "../../../components/advisors/advisor-build-form";

export default function NewAdvisorPage() {
  return (
    <main className="page-shell advisor-page">
      <section className="hero-card advisor-hero advisor-build-launchpad">
        <div className="advisor-hero-header">
          <div className="advisor-hero-copy">
            <p className="eyebrow">创建顾问</p>
            <h1 className="page-hero-title advisor-page-title">
              <span className="page-hero-title-top">输入一个名字</span>
              <span className="page-hero-title-bottom">系统自动研究并生成顾问</span>
            </h1>
            <p className="page-hero-intro">
              你可以输入真实人物、主题型专家，或一个你想要的顾问方向。系统会先做研究，再生成画像和 Skill。
            </p>
          </div>
          <div className="advisor-hero-actions">
            <a className="history-back-link" href="/advisors">
              返回顾问列表
            </a>
          </div>
        </div>
        <div className="advisor-build-launchpad-grid">
          <article className="advisor-build-launchpad-card">
            <span>1</span>
            <strong>输入顾问名称</strong>
            <p>支持人物名、英文名、括号身份说明，例如 `Jeff Cavaliere（油管健身博主）`。</p>
          </article>
          <article className="advisor-build-launchpad-card">
            <span>2</span>
            <strong>自动联网研究</strong>
            <p>会尽量聚合 Tavily、DuckDuckGo，以及可选的 SearXNG 搜索结果。</p>
          </article>
          <article className="advisor-build-launchpad-card">
            <span>3</span>
            <strong>发布前确认</strong>
            <p>生成画像、Skill 和边界提醒后，再由你确认发布，不会直接落库。</p>
          </article>
        </div>
      </section>
      <AdvisorBuildForm />
    </main>
  );
}
