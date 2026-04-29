import React from "react";

import { ChatExperience } from "../../components/chat/chat-experience";
import { ChatShell } from "../../components/chat/chat-shell";
import { CompareShell } from "../../components/chat/compare-shell";
import { type CompareMessageItem } from "../../components/chat/message-card";
import { compareAdvisorAnswers } from "../../lib/api";

export default async function ChatPage() {
  const compareResponses: CompareMessageItem[] = await compareAdvisorAnswers(
    "How should I sharpen a product strategy?",
    ["steve-jobs", "naval"],
  );
  return (
    <ChatShell
      compareCtaLabel="Compare advisors"
      compareHref="/compare"
      compareSection={
        <>
          <ChatExperience
            initialPersonaSlug="steve-jobs"
            title="Ask one advisor"
          />
          <CompareShell
            items={compareResponses}
            listLabel="Advisor comparison responses"
            title="Same question, different minds"
          />
        </>
      }
      inputPlaceholder="Continue the conversation..."
    />
  );
}
