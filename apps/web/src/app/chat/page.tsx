import React from "react";

import { ChatExperience } from "../../components/chat/chat-experience";
import { listPersonas } from "../../lib/api";
import { getAdvisorDisplayName, getAdvisorSummary } from "../../lib/advisor-catalog";
import { chooseBestPersonaSlug } from "../../lib/persona-selection";

type ChatPageProps = {
  searchParams?: Promise<{
    compareHistory?: string;
    history?: string;
    persona?: string;
    q?: string;
    routeConfidence?: string;
    routeReason?: string;
    source?: string;
  }>;
};

function slugToFallbackName(slug: string) {
  return slug
    .split("-")
    .filter(Boolean)
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(" ");
}

export default async function ChatPage({
  searchParams,
}: ChatPageProps) {
  const resolvedSearchParams = searchParams ? await searchParams : {};
  const compareHistorySessionId = resolvedSearchParams.compareHistory;
  const initialQuestion = compareHistorySessionId ? "" : resolvedSearchParams.q ?? "";
  const personas = await listPersonas();
  const personaSlug =
    resolvedSearchParams.persona ??
    chooseBestPersonaSlug(initialQuestion, personas, "steve-jobs");
  const historySessionId = resolvedSearchParams.history;
  const routeConfidence = resolvedSearchParams.routeConfidence
    ? Number(resolvedSearchParams.routeConfidence)
    : undefined;
  const selectedPersona =
    personas.find((persona) => persona.slug === personaSlug) ?? null;
  const personaName = getAdvisorDisplayName(
    personaSlug,
    selectedPersona?.name ?? slugToFallbackName(personaSlug),
  );
  const personaSummary = getAdvisorSummary(
    personaSlug,
    selectedPersona?.summary ?? "适合帮你从一个新的角度把问题想清楚。",
  );
  const selectionMode = historySessionId
    ? "history"
    : compareHistorySessionId
      ? "compare-handoff"
      : resolvedSearchParams.persona
      ? "manual"
      : "matched";
  const entrySource =
    historySessionId
      ? "history"
      : compareHistorySessionId || resolvedSearchParams.source === "compare"
        ? "compare"
        : resolvedSearchParams.source === "persona-detail"
          ? "persona-detail"
          : "home";
  const secondaryReturnHref =
    entrySource === "persona-detail"
      ? `/personas/${personaSlug}`
      : entrySource === "compare"
        ? compareHistorySessionId
          ? `/compare?history=${encodeURIComponent(compareHistorySessionId)}`
          : "/compare"
        : undefined;
  const secondaryReturnLabel =
    entrySource === "persona-detail"
      ? "返回顾问详情"
      : entrySource === "compare"
        ? "返回多顾问咨询"
        : undefined;

  return (
    <main>
      <ChatExperience
        compareHistorySessionId={compareHistorySessionId}
        entrySource={entrySource}
        historySessionId={historySessionId}
        initialPersonaName={personaName}
        initialPersonaSlug={personaSlug}
        initialPersonaSummary={personaSummary}
        initialQuestion={initialQuestion}
        routeConfidence={Number.isFinite(routeConfidence) ? routeConfidence : undefined}
        routeReason={resolvedSearchParams.routeReason}
        secondaryReturnHref={secondaryReturnHref}
        secondaryReturnLabel={secondaryReturnLabel}
        selectionMode={selectionMode}
        title="我先听你说"
      />
    </main>
  );
}
