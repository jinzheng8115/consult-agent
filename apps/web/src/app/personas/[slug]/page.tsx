import React from "react";

import { getPersonaBySlug } from "../../../lib/api";
import { getAdvisorDisplayName, getAdvisorSummary } from "../../../lib/advisor-catalog";

type PersonaDetailPageProps = {
  params: Promise<{
    slug: string;
  }>;
};

function describePersonaStyle(persona: {
  slug: string;
  skill_name: string;
}) {
  const styleBySlug: Record<string, string> = {
    "steve-jobs": "更偏第一性原理，重视品味、取舍与关键判断。",
    naval: "更偏长期主义与杠杆思维，帮助你把复杂问题想清楚。",
    "paul-graham": "更偏创业现场感与模式识别，擅长从实践里拆解问题。",
  };

  const styleBySkillName: Record<string, string> = {
    "steve-jobs-perspective": styleBySlug["steve-jobs"],
    "naval-perspective": styleBySlug.naval,
    "paul-graham-perspective": styleBySlug["paul-graham"],
  };

  return (
    styleBySlug[persona.slug] ??
    styleBySkillName[persona.skill_name] ??
    "这位顾问更擅长从自己的判断框架出发，帮你梳理问题。"
  );
}

function profileList(profile: Record<string, unknown> | null | undefined, key: string) {
  const value = profile?.[key];
  return Array.isArray(value) ? value.map(String).filter(Boolean) : [];
}

export default async function PersonaDetailPage({
  params,
}: PersonaDetailPageProps) {
  const { slug } = await params;
  const persona = await getPersonaBySlug(slug);
  const personaStyle = describePersonaStyle(persona);
  const displayName = getAdvisorDisplayName(persona.slug, persona.name);
  const displaySummary = getAdvisorSummary(persona.slug, persona.summary);
  const profile = persona.profile as Record<string, unknown> | null | undefined;
  const categories = profileList(profile, "categories");
  const bestFor = profileList(profile, "bestFor");
  const notBestFor = profileList(profile, "notBestFor");
  const conversationStarters = profileList(profile, "conversationStarters");

  return (
    <main className="page-shell" data-persona-detail="true">
      <section className="persona-detail-card">
        <p className="eyebrow">认识这位顾问</p>
        <h1 className="page-hero-title persona-hero-title">
          <span className="page-hero-title-top">这位顾问是</span>
          <span className="page-hero-title-bottom">{displayName}</span>
        </h1>
        <p className="page-hero-intro">{displaySummary}</p>
        {categories.length > 0 ? (
          <div className="advisor-chip-row" aria-label="顾问分类">
            {categories.map((category) => (
              <span className="advisor-chip" key={category}>
                {category}
              </span>
            ))}
          </div>
        ) : null}
        {conversationStarters.length > 0 ? (
          <div className="detail-block">
            <h2>可以这样开场</h2>
            <ul>
              {conversationStarters.map((starter) => (
                <li key={starter}>{starter}</li>
              ))}
            </ul>
          </div>
        ) : (
          <div className="detail-block">
            <h2>适合这样开场</h2>
            <p>你可以先聊聊眼下最难决定的一件事、你已经试过的方法，以及你希望 TA 帮你看清什么。</p>
          </div>
        )}
        {bestFor.length > 0 ? (
          <div className="detail-block">
            <h2>适合咨询</h2>
            <ul>
              {bestFor.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </div>
        ) : null}
        {notBestFor.length > 0 ? (
          <div className="detail-block">
            <h2>不适合处理</h2>
            <ul>
              {notBestFor.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </div>
        ) : null}
        <div className="detail-block">
          <h2>回答风格</h2>
          <p>{personaStyle}</p>
        </div>
        <div className="detail-actions">
          <a href={`/chat?persona=${persona.slug}`}>现在就和 TA 聊</a>
          <a href={`/compare?q=&persona=${persona.slug}`}>加入多顾问一起看看</a>
        </div>
      </section>
    </main>
  );
}
