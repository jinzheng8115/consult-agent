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
              <span className="page-hero-title-top">把一个人物或主题</span>
              <span className="page-hero-title-bottom">变成可对话顾问</span>
            </h1>
            <p className="page-hero-intro">
              输入名字、用途和参考资料，系统会生成 Skill、路由画像和可发布的自建顾问。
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
