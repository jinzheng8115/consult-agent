import React from "react";

import { AdvisorBuildForm } from "../../../components/advisors/advisor-build-form";

export default function NewAdvisorPage() {
  return (
    <main className="page-shell advisor-page">
      <section className="hero-card advisor-hero">
        <div className="advisor-hero-header">
          <div className="advisor-hero-copy">
            <p className="eyebrow">创建顾问</p>
            <h1 className="page-hero-title advisor-page-title">
              <span className="page-hero-title-top">输入一个人物或主题</span>
              <span className="page-hero-title-bottom">生成可对话顾问</span>
            </h1>
            <p className="page-hero-intro">
              只需要先告诉我想创建谁。系统会自动补齐画像、生成 Skill，并在发布前给你确认。
            </p>
          </div>
          <div className="advisor-hero-actions">
            <a className="history-back-link" href="/advisors">
              返回顾问列表
            </a>
          </div>
        </div>
      </section>
      <AdvisorBuildForm />
    </main>
  );
}
