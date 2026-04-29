"use client";

import React, { useRef, useState } from "react";

import { compareAdvisorAnswers } from "../../lib/api";
import { CompareShell } from "./compare-shell";
import { type CompareMessageItem } from "./message-card";

type CompareExperienceProps = {
  initialItems: CompareMessageItem[];
  initialQuestion: string;
  personaSlugs: string[];
};

export function CompareExperience({
  initialItems,
  initialQuestion,
  personaSlugs,
}: CompareExperienceProps) {
  const [items, setItems] = useState(initialItems);
  const [draftQuestion, setDraftQuestion] = useState(initialQuestion);
  const [submittedQuestion, setSubmittedQuestion] = useState(initialQuestion);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [isPending, setIsPending] = useState(false);
  const latestRequestIdRef = useRef(0);

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (isPending) {
      return;
    }

    const nextQuestion = draftQuestion.trim();
    if (!nextQuestion) {
      return;
    }

    const requestId = latestRequestIdRef.current + 1;
    latestRequestIdRef.current = requestId;
    setErrorMessage(null);
    setIsPending(true);

    try {
      const nextItems = await compareAdvisorAnswers(nextQuestion, personaSlugs);
      if (latestRequestIdRef.current !== requestId) {
        return;
      }

      setItems(nextItems);
      setSubmittedQuestion(nextQuestion);
      setDraftQuestion(nextQuestion);
    } catch {
      if (latestRequestIdRef.current !== requestId) {
        return;
      }

      setErrorMessage("这次会诊没有成功，你可以再试一次。");
    } finally {
      if (latestRequestIdRef.current === requestId) {
        setIsPending(false);
      }
    }
  }

  return (
    <main className="page-shell compare-page" data-compare-page="true">
      <section aria-label="多顾问会诊" className="hero-card">
        <p className="eyebrow">多顾问会诊</p>
        <h1>让几位顾问一起看看</h1>
        <p>同一个问题，几位顾问会从不同角度回应你。</p>
        <form aria-label="多顾问提问表单" onSubmit={handleSubmit}>
          <input
            aria-label="多顾问问题"
            onChange={(event) => setDraftQuestion(event.target.value)}
            placeholder="把你现在最想想清楚的事写下来"
            type="text"
            value={draftQuestion}
          />
          <button disabled={isPending} type="submit">
            {isPending ? "顾问们正在整理…" : "开始会诊"}
          </button>
        </form>
        {errorMessage ? <p role="alert">{errorMessage}</p> : null}
      </section>
      <CompareShell
        items={items}
        listLabel="顾问会诊结果"
        question={submittedQuestion}
        title="先看看不同顾问会怎么理解这件事"
      />
    </main>
  );
}
