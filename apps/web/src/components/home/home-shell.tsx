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
        <p className="eyebrow">先把这件事讲清楚</p>
        <h1 className="page-hero-title home-hero-title">
          <span className="home-hero-title-top">把问题</span>
          <span className="home-hero-title-bottom">说出来</span>
        </h1>
        <p className="hero-copy">
          先把眼前这件事说清楚，再决定下一步。
        </p>
        <form aria-label="开始提问表单" className="home-hero-form">
          <HomePromptActions
            defaultPersonaSlug={defaultPersonaSlug}
            personas={personas}
          />
        </form>
        <p className="home-hero-footnote">不想自己挑顾问也没关系，我会先按问题帮你匹配。</p>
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
