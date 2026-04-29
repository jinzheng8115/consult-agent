import React from "react";

import { PersonaCard, type PersonaCardProps } from "../persona/persona-card";
import {
  RecentSessions,
  type RecentSession,
} from "./recent-sessions";

type HomeShellProps = {
  ctas: {
    href: string;
    label: string;
  }[];
  featuredPersonas: PersonaCardProps[];
  recentSessions?: RecentSession[];
  title: string;
};

export function HomeShell({
  ctas,
  featuredPersonas,
  recentSessions,
  title,
}: HomeShellProps) {
  return (
    <main data-home-shell="true">
      <section aria-label="hero">
        <h1>{title}</h1>
        <form aria-label="Ask a question form">
          <input
            type="text"
            placeholder="Ask a question..."
            aria-label="Ask a question..."
          />
        </form>
        <nav aria-label="Primary actions">
          {ctas.map(({ href, label }) => (
            <a key={href} href={href}>
              {label}
            </a>
          ))}
        </nav>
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
