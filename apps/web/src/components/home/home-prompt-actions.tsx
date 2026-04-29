"use client";

import React, { useState } from "react";

type HomePromptActionsProps = {
  defaultPersonaSlug: string;
};

export function HomePromptActions({
  defaultPersonaSlug,
}: HomePromptActionsProps) {
  const [question, setQuestion] = useState("");

  function buildHref(mode: "chat" | "compare") {
    const params = new URLSearchParams();
    if (question.trim()) {
      params.set("q", question.trim());
    }
    if (mode === "chat") {
      params.set("persona", defaultPersonaSlug);
      return `/chat?${params.toString()}`;
    }
    const query = params.toString();
    return query ? `/compare?${query}` : "/compare";
  }

  return (
    <>
      <input
        aria-label="Ask a question..."
        onChange={(event) => setQuestion(event.target.value)}
        placeholder="Ask a question..."
        type="text"
        value={question}
      />
      <nav aria-label="Primary actions">
        <a href={buildHref("chat")}>Ask one advisor</a>
        <a href={buildHref("compare")}>Compare advisors</a>
      </nav>
    </>
  );
}
