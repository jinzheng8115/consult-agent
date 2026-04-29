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
    <main data-home-shell="true">
      <section aria-label="hero">
        <h1>{title}</h1>
        <form aria-label="Ask a question form">
          <HomePromptActions defaultPersonaSlug={defaultPersonaSlug} />
        </form>
      </section>
      <section aria-labelledby="featured-personas-title">
        <h2 id="featured-personas-title">Featured personas</h2>
        <div data-featured-personas="true">
          {featuredPersonas.map((persona) => (
            <PersonaCard key={persona.href} {...persona} />
          ))}
        </div>
      </section>
      {recentSessions && recentSessions.length > 0 ? (
        <RecentSessions items={recentSessions} />
      ) : null}
    </main>
  );
}
