"use client";

import React, { useState, useTransition } from "react";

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
  const [question, setQuestion] = useState(initialQuestion);
  const [isPending, startTransition] = useTransition();

  function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const nextQuestion = question.trim();
    if (!nextQuestion) {
      return;
    }

    startTransition(async () => {
      const nextItems = await compareAdvisorAnswers(nextQuestion, personaSlugs);
      setItems(nextItems);
    });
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
            onChange={(event) => setQuestion(event.target.value)}
            placeholder="把你现在最想想清楚的事写下来"
            type="text"
            value={question}
          />
          <button type="submit">
            {isPending ? "顾问们正在整理…" : "开始会诊"}
          </button>
        </form>
      </section>
      <CompareShell
        items={items}
        listLabel="顾问会诊结果"
        question={question}
        title="先看看不同顾问会怎么理解这件事"
      />
    </main>
  );
}
