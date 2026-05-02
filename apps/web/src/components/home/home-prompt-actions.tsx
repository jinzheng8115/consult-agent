"use client";

import React, { useRef, useState } from "react";
import { useRouter } from "next/navigation";

import { requestAdvisorRouting, type PersonaSummary } from "../../lib/api";

type HomePromptActionsProps = {
  defaultPersonaSlug: string;
  personas: PersonaSummary[];
};

export function HomePromptActions({
  defaultPersonaSlug,
  personas,
}: HomePromptActionsProps) {
  const router = useRouter();
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [question, setQuestion] = useState("");
  const [errorMessage, setErrorMessage] = useState("");
  const [isRouting, setIsRouting] = useState(false);

  function buildChatHref(
    decision: Awaited<ReturnType<typeof requestAdvisorRouting>>,
    routedQuestion: string,
  ) {
    const params = new URLSearchParams();
    params.set("q", routedQuestion);
    params.set("routeReason", decision.reason);
    params.set("routeConfidence", String(decision.confidence));
    params.set("persona", decision.primaryAdvisorSlug || defaultPersonaSlug);
    return `/chat?${params.toString()}`;
  }

  async function handleStartChat() {
    const routedQuestion = question.trim();
    if (!routedQuestion) {
      setErrorMessage("请先输入问题，再开始咨询。");
      inputRef.current?.focus();
      return;
    }

    if (isRouting) {
      return;
    }

    setErrorMessage("");
    setIsRouting(true);
    try {
      const decision = await requestAdvisorRouting({
        question: routedQuestion,
        mode: "single",
        candidatePersonaSlugs: personas.map((persona) => persona.slug),
      });
      router.push(buildChatHref(decision, routedQuestion));
    } catch {
      setErrorMessage("这次顾问匹配没有成功，请再试一次。");
      setIsRouting(false);
    }
  }

  function handleStartCompare() {
    const routedQuestion = question.trim();
    const params = new URLSearchParams();
    params.set("mode", "compare");
    if (routedQuestion) {
      params.set("q", routedQuestion);
    }
    router.push(`/advisors?${params.toString()}`);
  }

  return (
    <>
      <label className="sr-only" htmlFor="home-question">
        想聊什么
      </label>
      <input
        id="home-question"
        name="q"
        onChange={(event) => {
          setQuestion(event.target.value);
          if (errorMessage && event.target.value.trim()) {
            setErrorMessage("");
          }
        }}
        disabled={isRouting}
        placeholder="例如：我现在该不该换工作？"
        ref={inputRef}
        type="text"
        value={question}
      />
      <div className="hero-actions">
        <button disabled={isRouting} type="button" onClick={handleStartChat}>
          {isRouting ? "正在匹配顾问…" : "先聊一位顾问"}
        </button>
        <button className="secondary" disabled={isRouting} type="button" onClick={handleStartCompare}>
          多顾问咨询
        </button>
      </div>
      {errorMessage ? <p className="home-prompt-error" role="alert">{errorMessage}</p> : null}
    </>
  );
}
