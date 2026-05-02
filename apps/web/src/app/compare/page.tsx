import React from "react";

import { CompareExperience } from "../../components/chat/compare-experience";
import { compareAdvisorAnswers, listPersonas } from "../../lib/api";
import { chooseBestComparePersonas } from "../../lib/persona-selection";

type ComparePageProps = {
  searchParams?: Promise<{
    history?: string;
    persona?: string;
    personas?: string;
    q?: string;
    routeConfidence?: string;
    routeReason?: string;
  }>;
};

export default async function ComparePage({
  searchParams,
}: ComparePageProps) {
  const resolvedSearchParams = searchParams ? await searchParams : {};
  const historySessionId = resolvedSearchParams.history;
  const normalizedQuestion = resolvedSearchParams.q?.trim();
  const shouldHydrateFromHistory = Boolean(historySessionId && !normalizedQuestion);
  const shouldStartFromQuestion = Boolean(normalizedQuestion);
  const personas = await listPersonas();
  const initialQuestion = shouldHydrateFromHistory
    ? ""
    : normalizedQuestion || "";
  const explicitPersonaSlugs = resolvedSearchParams.personas
    ?.split(",")
    .map((slug) => slug.trim())
    .filter(Boolean);
  const validExplicitPersonaSlugs = explicitPersonaSlugs
    ? Array.from(
        new Set(
          explicitPersonaSlugs.filter((slug) =>
            personas.some((persona) => persona.slug === slug),
          ),
        ),
      ).slice(0, 3)
    : [];
  const selectedPersonaSlugs = shouldHydrateFromHistory
    ? personas.slice(0, 3).map((persona) => persona.slug)
    : validExplicitPersonaSlugs.length
      ? validExplicitPersonaSlugs
    : shouldStartFromQuestion
      ? chooseBestComparePersonas(
          initialQuestion,
          personas,
          "steve-jobs",
        )
      : personas.slice(0, 3).map((persona) => persona.slug);
  const items = shouldHydrateFromHistory || !shouldStartFromQuestion
    ? []
    : await compareAdvisorAnswers(initialQuestion, selectedPersonaSlugs);
  const routeConfidence = resolvedSearchParams.routeConfidence
    ? Number(resolvedSearchParams.routeConfidence)
    : undefined;

  return (
    <CompareExperience
      historySessionId={historySessionId}
      initialItems={items}
      personas={personas}
      initialQuestion={initialQuestion}
      personaSlugs={selectedPersonaSlugs}
      routeConfidence={Number.isFinite(routeConfidence) ? routeConfidence : undefined}
      routeReason={resolvedSearchParams.routeReason}
    />
  );
}
