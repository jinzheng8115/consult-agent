import React from "react";

import { getPersonaBySlug } from "../../../lib/api";

type PersonaDetailPageProps = {
  params: Promise<{
    slug: string;
  }>;
};

export default async function PersonaDetailPage({
  params,
}: PersonaDetailPageProps) {
  const { slug } = await params;
  const persona = await getPersonaBySlug(slug);

  return (
    <main className="page-shell" data-persona-detail="true">
      <section className="persona-detail-card">
        <p className="eyebrow">认识这位顾问</p>
        <h1>{persona.name}</h1>
        <p>{persona.summary}</p>
        <div className="detail-block">
          <h2>适合这样开场</h2>
          <p>你可以先告诉 TA：你现在最想解决的是什么，以及你最担心的地方。</p>
        </div>
        <div className="detail-block">
          <h2>回答风格</h2>
          <p>{persona.skill_name}</p>
        </div>
        <div className="detail-actions">
          <a href={`/chat?persona=${persona.slug}`}>现在就和 TA 聊</a>
          <a href={`/compare?q=&persona=${persona.slug}`}>加入多顾问一起看看</a>
        </div>
      </section>
    </main>
  );
}
