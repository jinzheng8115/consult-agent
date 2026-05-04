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
              <span className="page-hero-title-top">先选类型</span>
              <span className="page-hero-title-bottom">再生成属于你的新顾问</span>
            </h1>
            <p className="page-hero-intro">
              你可以直接创建一位人物顾问，也可以先定义一个方向顾问。系统会先在创建链路里判断和整理，再进入后续研究与生成，不会跳去现有顾问聊天。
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
            <strong>先选创建类型</strong>
            <p>先区分你要创建的是人物顾问还是方向顾问，避免系统再靠隐式猜测理解你的意图。</p>
          </article>
          <article className="advisor-build-launchpad-card">
            <span>2</span>
            <strong>先判断再研究</strong>
            <p>人物顾问会直接整理初稿；方向顾问会先给你 1 个主推荐和 2 个备选，再继续研究。</p>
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
