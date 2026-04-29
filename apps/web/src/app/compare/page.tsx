import React from "react";

import { CompareExperience } from "../../components/chat/compare-experience";
import { compareAdvisorAnswers } from "../../lib/api";

const DEFAULT_COMPARE_PERSONAS = ["steve-jobs", "naval", "paul-graham"];

export default async function ComparePage() {
  const items = await compareAdvisorAnswers(
    "What makes a product hard to ignore?",
    DEFAULT_COMPARE_PERSONAS,
  );

  return (
    <CompareExperience
      initialItems={items}
      personaSlugs={DEFAULT_COMPARE_PERSONAS}
    />
  );
}
