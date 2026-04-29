// @vitest-environment jsdom
import React from "react";
import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import ComparePage from "./page";

describe("ComparePage", () => {
  it("renders a compare workspace with advisor answers", async () => {
    render(
      await ComparePage({
        searchParams: Promise.resolve({
          q: "How should I compare viewpoints?",
        }),
      }),
    );

    expect(screen.getByRole("button", { name: "Compare advisors" })).toBeTruthy();
    expect(screen.getByDisplayValue("How should I compare viewpoints?")).toBeTruthy();
    const list = screen.getByRole("list", { name: "Advisor comparison responses" });
    expect(within(list).getAllByRole("listitem").length).toBeGreaterThanOrEqual(2);
    expect(
      screen
        .getByRole("link", { name: "Continue with Steve Jobs" })
        .getAttribute("href"),
    ).toContain(
      "/chat?persona=steve-jobs&q=How%20should%20I%20compare%20viewpoints%3F",
    );
  });
});
