"use client";

import React, { useState, useTransition } from "react";

import {
  requestAdvisorAnswer,
  type ChatResponse,
} from "../../lib/api";

type ChatExperienceProps = {
  initialPersonaSlug: string;
  initialQuestion?: string;
  title: string;
};

export function ChatExperience({
  initialPersonaSlug,
  initialQuestion = "",
  title,
}: ChatExperienceProps) {
  const [question, setQuestion] = useState(initialQuestion);
  const [response, setResponse] = useState<ChatResponse | null>(null);
  const [isPending, startTransition] = useTransition();

  function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const nextQuestion = question.trim();
    if (!nextQuestion) {
      return;
    }

    startTransition(async () => {
      const result = await requestAdvisorAnswer({
        mode: "single_persona",
        question: nextQuestion,
        personaSlugs: [initialPersonaSlug],
      });
      setResponse(result);
    });
  }

  return (
    <section aria-label="Advisor answer workspace">
      <h2>{title}</h2>
      <form aria-label="Ask advisor form" onSubmit={handleSubmit}>
        <input
          aria-label="Continue the conversation..."
          onChange={(event) => setQuestion(event.target.value)}
          placeholder="Continue the conversation..."
          type="text"
          value={question}
        />
        <button type="submit">{isPending ? "Thinking..." : "Ask advisor"}</button>
      </form>
      {response ? (
        <article data-chat-answer="true">
          <p>{response.answer}</p>
          <small>{response.model}</small>
        </article>
      ) : null}
    </section>
  );
}
