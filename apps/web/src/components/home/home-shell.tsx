import React from "react";

import type { PersonaSummary } from "../../lib/api";
import type { PersonaCardProps } from "../persona/persona-card";
import { CreateAdvisorCta } from "./create-advisor-cta";
import { HomePromptActions } from "./home-prompt-actions";
import { HomePersonaDiscovery } from "./home-persona-discovery";
import {
  type RecentSession,
} from "./recent-sessions";
import { RecentSessionsLive } from "./recent-sessions-live";

type HomeShellProps = {
  browseAllHref?: string;
  defaultPersonaSlug: string;
  featuredPersonas: PersonaCardProps[];
  personas: PersonaSummary[];
  recentSessions?: RecentSession[];
  title: string;
  allFeaturedPersonas?: PersonaCardProps[];
};

export function HomeShell({
  browseAllHref = "/advisors",
  defaultPersonaSlug,
  featuredPersonas,
  personas,
  recentSessions,
  title,
  allFeaturedPersonas,
}: HomeShellProps) {
  return (
    <main className="page-shell" data-home-shell="true">
      <section className="hero-card home-hero" aria-label="欢迎页主区域">
        <div className="home-hero-layout">
          <div className="home-hero-copy-block">
            <p className="eyebrow">从一个问题开始</p>
            <h1 className="page-hero-title home-hero-title">
              <span className="home-hero-title-top">把眼前这件事</span>
              <span className="home-hero-title-bottom">先说清楚</span>
            </h1>
            <p className="hero-copy home-hero-lead">
              先把问题讲明白，再决定是单独聊一位顾问，还是让几位顾问一起给你不同视角。
            </p>
            <div className="home-hero-points" aria-label="首页能力说明">
              <p>自动匹配更合适的顾问</p>
              <p>支持单聊和多顾问咨询</p>
              <p>历史对话可继续追问</p>
            </div>
          </div>

          <div className="home-entry-panel">
            <div className="home-entry-copy">
              <p className="home-entry-eyebrow">现在就开始</p>
              <strong>先输入你最想想清楚的问题</strong>
              <span>不用先挑顾问，系统会先帮你判断更适合怎么聊。</span>
            </div>
            <form aria-label="开始提问表单" className="home-hero-form">
              <HomePromptActions
                defaultPersonaSlug={defaultPersonaSlug}
                personas={personas}
              />
            </form>
            <p className="home-hero-footnote">如果你只想先看看有哪些顾问，也可以往下浏览推荐列表。</p>
          </div>
        </div>
      </section>
      <HomePersonaDiscovery
        browseAllHref={browseAllHref}
        initialItems={featuredPersonas}
        items={allFeaturedPersonas ?? featuredPersonas}
      />
      <CreateAdvisorCta />
      {recentSessions?.length ? (
        <RecentSessionsLive initialItems={recentSessions} />
      ) : null}
    </main>
  );
}
