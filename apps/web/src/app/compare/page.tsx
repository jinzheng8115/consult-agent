import React from "react";

import { CompareExperience } from "../../components/chat/compare-experience";
import { compareAdvisorAnswers } from "../../lib/api";

const DEFAULT_COMPARE_PERSONAS = ["steve-jobs", "naval", "paul-graham"];

type ComparePageProps = {
  searchParams?: Promise<{
    q?: string;
  }>;
};

export default async function ComparePage({
  searchParams,
}: ComparePageProps) {
  const resolvedSearchParams = searchParams ? await searchParams : {};
  const normalizedQuestion = resolvedSearchParams.q?.trim();
  const initialQuestion = normalizedQuestion || "我现在最该想清楚的是什么？";
  const items = await compareAdvisorAnswers(initialQuestion, DEFAULT_COMPARE_PERSONAS);

  return (
    <CompareExperience
      initialItems={items}
      initialQuestion={initialQuestion}
      personaSlugs={DEFAULT_COMPARE_PERSONAS}
    />
  );
}
