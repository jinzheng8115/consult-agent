import React from "react";

import { PersonaCard, type PersonaCardProps } from "../persona/persona-card";
import { HomePromptActions } from "./home-prompt-actions";
import {
  RecentSessions,
  type RecentSession,
} from "./recent-sessions";

type HomeShellProps = {
  defaultPersonaSlug: string;
  featuredPersonas: PersonaCardProps[];
  recentSessions?: RecentSession[];
  title: string;
};

export function HomeShell({
  defaultPersonaSlug,
  featuredPersonas,
  recentSessions,
  title,
}: HomeShellProps) {
  return (
    <main className="page-shell" data-home-shell="true">
      <section className="hero-card home-hero" aria-label="欢迎页主区域">
        <p className="eyebrow">女娲顾问</p>
        <h1>{title}</h1>
        <p className="hero-copy">
          和一位顾问深聊，或者让几位顾问从不同角度陪你一起想。
        </p>
        <form aria-label="开始提问表单">
          <HomePromptActions defaultPersonaSlug={defaultPersonaSlug} />
        </form>
      </section>
      <section className="home-discovery" aria-labelledby="featured-personas-title">
        <div className="section-heading">
          <h2 id="featured-personas-title">今天适合和谁聊聊</h2>
          <p>从不同风格的顾问里，找到最适合你现在问题的那个视角。</p>
        </div>
        <div className="persona-grid">
          {featuredPersonas.map((persona) => (
            <PersonaCard key={persona.href} {...persona} />
          ))}
        </div>
      </section>
      {recentSessions?.length ? (
        <RecentSessions items={recentSessions} />
      ) : null}
    </main>
  );
}
