import { describe, expect, it } from "vitest";
import type { PersonaProfile } from "@nuwa/shared";

describe("PersonaProfile", () => {
  it("accepts required fields", () => {
    const profile: PersonaProfile = {
      name: "Steve Jobs",
      slug: "steve-jobs",
      summary: "Product advisor",
      mentalModels: [],
      decisionHeuristics: [],
      expressionDna: {
        tone: "direct",
      },
      boundaries: [],
    };

    expect(profile.slug).toBe("steve-jobs");
  });
});
