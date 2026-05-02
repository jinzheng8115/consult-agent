import { describe, expect, it } from "vitest";
import type { PersonaProfile } from "@ai-consult/shared";

describe("PersonaProfile", () => {
  it("accepts required fields", () => {
    const profile: PersonaProfile = {
      name: "Steve Jobs",
      slug: "steve-jobs",
      summary: "Product advisor",
      mental_models: [],
      decision_heuristics: [],
      expression_dna: {
        tone: "direct",
      },
      boundaries: [],
    };

    expect(profile.slug).toBe("steve-jobs");
  });
});
