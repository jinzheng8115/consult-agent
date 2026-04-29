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

type ChatMessage = {
  id: string;
  role: "user" | "advisor";
  text: string;
  model?: string;
};

const FOLLOW_UP_HINTS = [
  "我应该先做哪一步？",
  "你能帮我理清轻重缓急吗？",
] as const;

export function ChatExperience({
  initialPersonaSlug,
  initialQuestion = "",
  title,
}: ChatExperienceProps) {
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>(() => {
    const firstQuestion = initialQuestion.trim();

    if (!firstQuestion) {
      return [];
    }

    return [
      {
        id: "user-initial",
        role: "user",
        text: firstQuestion,
      },
    ];
  });
  const [errorMessage, setErrorMessage] = useState("");
  const [isPending, startTransition] = useTransition();

  function appendAdvisorMessage(result: ChatResponse, nextQuestion: string) {
    setMessages((currentMessages) => [
      ...currentMessages,
      {
        id: `user-${currentMessages.length + 1}`,
        role: "user",
        text: nextQuestion,
      },
      {
        id: `advisor-${currentMessages.length + 2}`,
        role: "advisor",
        text: result.answer,
        model: result.model,
      },
    ]);
  }

  function handleSend(nextQuestion: string) {
    if (!nextQuestion) {
      return;
    }

    setErrorMessage("");

    startTransition(async () => {
      try {
        const result = await requestAdvisorAnswer({
          mode: "single_persona",
          question: nextQuestion,
          personaSlugs: [initialPersonaSlug],
        });
        appendAdvisorMessage(result, nextQuestion);
        setQuestion("");
      } catch {
        setErrorMessage("这次回复没有成功，你可以再试一次。");
      }
    });
  }

  function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    handleSend(question.trim());
  }

  const hasAdvisorReply = messages.some((message) => message.role === "advisor");

  return (
    <section className="chat-page" aria-label="顾问对话空间">
      <header className="chat-header">
        <p className="eyebrow">正在陪你思考</p>
        <h2>{title}</h2>
      </header>

      <div className="message-stack">
        {messages.map((message) => (
          <article
            key={message.id}
            className={`message-bubble ${message.role}`}
            data-chat-answer={message.role === "advisor" ? "true" : undefined}
          >
            <span>{message.role === "user" ? "你" : "顾问"}</span>
            <p>{message.text}</p>
            {message.model ? <small>{message.model}</small> : null}
          </article>
        ))}

        {!hasAdvisorReply ? (
          <article className="message-bubble advisor placeholder">
            <span>顾问</span>
            <p>你可以先说说眼下最卡住的地方，我会陪你一起拆开看。</p>
          </article>
        ) : null}
      </div>

      <div className="follow-up-hints">
        {FOLLOW_UP_HINTS.map((hint) => (
          <button key={hint} type="button" onClick={() => setQuestion(hint)}>
            {hint}
          </button>
        ))}
      </div>

      {errorMessage ? <p role="alert">{errorMessage}</p> : null}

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
