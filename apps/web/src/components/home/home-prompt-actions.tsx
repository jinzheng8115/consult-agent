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
      <label className="sr-only" htmlFor="home-question">
        想聊什么
      </label>
      <input
        id="home-question"
        name="q"
        onChange={(event) => setQuestion(event.target.value)}
        placeholder="例如：我现在该不该换工作？"
        type="text"
        value={question}
      />
      <div className="hero-actions">
        <a href={buildHref("chat")}>和一位顾问聊聊</a>
        <a href={buildHref("compare")}>让几位顾问一起看看</a>
      </div>
    </>
  );
}
