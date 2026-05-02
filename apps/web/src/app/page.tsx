import React from "react";

import { HomeShell } from "../components/home/home-shell";
import { listPersonas, listSessions } from "../lib/api";
import { buildAdvisorList, pickRandomAdvisors } from "../lib/advisor-catalog";

export default async function HomePage() {
  const personas = await listPersonas();
  const sessions = await listSessions();
  const advisorItems = buildAdvisorList(personas).map((persona) => ({
    href: `/personas/${persona.slug}`,
    name: persona.name,
    summary: persona.summary,
  }));
  const featuredPersonas = pickRandomAdvisors(advisorItems, 6);

  return (
    <HomeShell
      allFeaturedPersonas={advisorItems}
      browseAllHref="/advisors"
      defaultPersonaSlug={personas[0]?.slug ?? "steve-jobs"}
      featuredPersonas={featuredPersonas}
      personas={personas}
      recentSessions={sessions}
      title="把问题说出来"
    />
  );
}
