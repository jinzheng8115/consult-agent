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
              <span className="page-hero-title-top">输入一句需求</span>
              <span className="page-hero-title-bottom">系统先判断，再帮你生成新顾问</span>
            </h1>
            <p className="page-hero-intro">
              支持两种方式：直接输入人物或主题，也可以先描述你想要什么样的顾问方向。只有在创建链路里做判断，不会跳去现有顾问聊天。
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
            <strong>描述人物或方向</strong>
            <p>支持人物名、英文名、括号身份说明，或直接写你需要的顾问能力与场景。</p>
          </article>
          <article className="advisor-build-launchpad-card">
            <span>2</span>
            <strong>先判断再研究</strong>
            <p>如果需求还比较泛，系统会先给你候选创建方向；明确后再做联网研究。</p>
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
