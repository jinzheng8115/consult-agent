import React from "react";

import { HomeShell } from "../components/home/home-shell";
import { listPersonas, listSessions } from "../lib/api";

export default async function HomePage() {
  const personas = await listPersonas();
  const sessions = await listSessions();
  const featuredPersonas = personas.slice(0, 6).map((persona) => ({
    href: `/personas/${persona.slug}`,
    name: persona.name,
    summary: persona.summary,
  }));

  return (
    <HomeShell
      ctas={[
        { href: "/chat", label: "Ask one advisor" },
        { href: "/compare", label: "Compare advisors" },
      ]}
      featuredPersonas={featuredPersonas}
      recentSessions={sessions}
      title="Advisor Chat"
    />
  );
}
