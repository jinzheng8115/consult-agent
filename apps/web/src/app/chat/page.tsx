import React from "react";

import { ChatShell } from "../../components/chat/chat-shell";
import { CompareShell } from "../../components/chat/compare-shell";
import { MessageCard } from "../../components/chat/message-card";

const compareResponses = [
  {
    advisor: "Steve Jobs",
    message: "Cut the noise, keep the question sharp, and find the product truth.",
  },
  {
    advisor: "Naval Ravikant",
    message: "Start from leverage, incentives, and the long-term compounding path.",
  },
];

export default function ChatPage() {
  return (
    <ChatShell compareHref="/compare">
      <CompareShell title="Same question, different minds">
        {compareResponses.map((response) => (
          <MessageCard key={response.advisor} {...response} />
        ))}
      </CompareShell>
    </ChatShell>
  );
}
