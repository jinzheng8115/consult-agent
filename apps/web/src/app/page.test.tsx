import { describe, expect, it } from "vitest";

import HomePage from "./page";

describe("HomePage", () => {
  it("renders the V1 homepage hero and persona discovery entry points", () => {
    const markup = HomePage();

    expect(markup).toContain("Advisor Chat");
    expect(markup).toContain('placeholder="Ask a question..."');
    expect(markup).toContain("Ask one advisor");
    expect(markup).toContain("Compare advisors");
    expect(markup).toContain("Featured personas");
    expect(markup).toContain("Steve Jobs");
  });
});
