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
    <main data-persona-detail="true">
      <h1>{persona.name}</h1>
      <p>{persona.summary}</p>
      <p>{persona.skill_name}</p>
      <a href={`/chat?persona=${persona.slug}`}>Start conversation</a>
    </main>
  );
}
