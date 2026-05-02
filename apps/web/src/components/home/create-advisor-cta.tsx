import React from "react";

export function CreateAdvisorCta() {
  return (
    <section className="home-create-advisor" aria-labelledby="home-create-advisor-title">
      <div>
        <p className="eyebrow">自建顾问</p>
        <h2 id="home-create-advisor-title">没有合适的顾问？</h2>
        <p>输入一个人物、主题或你想要的能力，我来生成新的顾问。</p>
      </div>
      <a className="home-create-advisor-link" href="/advisors/new">
        创建自己的顾问
      </a>
    </section>
  );
}
