import React from "react";

import { ChatExperience } from "../../components/chat/chat-experience";
import { ChatShell } from "../../components/chat/chat-shell";
import { CompareShell } from "../../components/chat/compare-shell";
import { type CompareMessageItem } from "../../components/chat/message-card";
import { compareAdvisorAnswers } from "../../lib/api";

type ChatPageProps = {
  searchParams?: Promise<{
    persona?: string;
    q?: string;
  }>;
};

export default async function ChatPage({
  searchParams,
}: ChatPageProps) {
  const resolvedSearchParams = searchParams ? await searchParams : {};
  const personaSlug = resolvedSearchParams.persona ?? "steve-jobs";
  const initialQuestion =
    resolvedSearchParams.q ?? "How should I sharpen a product strategy?";
  const compareResponses: CompareMessageItem[] = await compareAdvisorAnswers(
    initialQuestion,
    [personaSlug, "naval"],
  );
  return (
    <ChatShell
      compareCtaLabel="Compare advisors"
      compareHref="/compare"
      compareSection={
        <>
          <ChatExperience
            initialPersonaSlug={personaSlug}
            initialQuestion={initialQuestion}
            title="Ask one advisor"
          />
          <CompareShell
            items={compareResponses}
            listLabel="Advisor comparison responses"
            question={initialQuestion}
            title="Same question, different minds"
          />
        </>
      }
      inputPlaceholder="Continue the conversation..."
    />
  );
}
