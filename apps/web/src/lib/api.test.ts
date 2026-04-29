import { describe, expect, it } from "vitest";

import { FALLBACK_PERSONAS, buildChatPayload, getPersonaBySlug } from "./api";

describe("buildChatPayload", () => {
  it("creates a single persona payload", () => {
    expect(
      buildChatPayload({
        mode: "single_persona",
        question: "What would Jobs say?",
        personaSlugs: ["steve-jobs"],
      }),
    ).toEqual({
      mode: "single_persona",
      question: "What would Jobs say?",
      personaSlugs: ["steve-jobs"],
    });
  });

  it("returns fallback persona detail when the API is unavailable", async () => {
    await expect(getPersonaBySlug("steve-jobs")).resolves.toMatchObject({
      slug: "steve-jobs",
      name: "Steve Jobs",
    });
    expect(FALLBACK_PERSONAS).toHaveLength(3);
  });
});
