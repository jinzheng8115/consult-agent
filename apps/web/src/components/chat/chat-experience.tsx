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
  const [question, setQuestion] = useState("");
  const [submittedQuestion, setSubmittedQuestion] = useState(initialQuestion.trim());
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
      setSubmittedQuestion(nextQuestion);
      setResponse(result);
      setQuestion("");
    });
  }

  return (
    <section className="chat-page" aria-label="顾问对话空间">
      <header className="chat-header">
        <p className="eyebrow">正在陪你思考</p>
        <h2>{title}</h2>
      </header>

      <div className="message-stack">
        {submittedQuestion ? (
          <article className="message-bubble user">
            <span>你</span>
            <p>{submittedQuestion}</p>
          </article>
        ) : null}

        {response ? (
          <article className="message-bubble advisor" data-chat-answer="true">
            <span>顾问</span>
            <p>{response.answer}</p>
            <small>{response.model}</small>
          </article>
        ) : (
          <article className="message-bubble advisor placeholder">
            <span>顾问</span>
            <p>你可以先说说眼下最卡住的地方，我会陪你一起拆开看。</p>
          </article>
        )}
      </div>

      <div className="follow-up-hints">
        <button type="button">我应该先做哪一步？</button>
        <button type="button">你能帮我理清轻重缓急吗？</button>
      </div>

      <form aria-label="继续对话表单" onSubmit={handleSubmit}>
        <input
          aria-label="继续说说你的情况"
          onChange={(event) => setQuestion(event.target.value)}
          placeholder="继续说说你的情况"
          type="text"
          value={question}
        />
        <button type="submit">
          {isPending ? "顾问正在整理思路…" : "发送"}
        </button>
      </form>
    </section>
  );
}
