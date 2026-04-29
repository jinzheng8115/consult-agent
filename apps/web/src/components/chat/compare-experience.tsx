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
    <main data-compare-page="true">
      <form aria-label="Compare advisors form" onSubmit={handleSubmit}>
        <input
          aria-label="Question for multiple advisors"
          onChange={(event) => setQuestion(event.target.value)}
          placeholder="Question for multiple advisors"
          type="text"
          value={question}
        />
        <button type="submit">{isPending ? "Comparing..." : "Compare advisors"}</button>
      </form>
      <CompareShell
        items={items}
        listLabel="Advisor comparison responses"
        question={question}
        title="Same question, different minds"
      />
    </main>
  );
}
