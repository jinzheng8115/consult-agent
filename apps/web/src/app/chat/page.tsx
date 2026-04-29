import React from "react";

import { ChatShell } from "../../components/chat/chat-shell";
import { CompareShell } from "../../components/chat/compare-shell";
import { type CompareMessageItem } from "../../components/chat/message-card";

const compareResponses: CompareMessageItem[] = [
  {
    id: "cmp-steve-jobs-001",
    personaSlug: "steve-jobs",
    displayName: "Steve Jobs",
    message: "Cut the noise, keep the question sharp, and find the product truth.",
  },
  {
    id: "cmp-naval-ravikant-001",
    personaSlug: "naval-ravikant",
    displayName: "Naval Ravikant",
    message: "Start from leverage, incentives, and the long-term compounding path.",
  },
];

export default function ChatPage() {
  return (
    <ChatShell
      compareCtaLabel="Compare advisors"
      compareHref="/compare"
      compareSection={
        <CompareShell
          items={compareResponses}
          listLabel="Advisor comparison responses"
          title="Same question, different minds"
        />
      }
      inputPlaceholder="Continue the conversation..."
    />
  );
}
