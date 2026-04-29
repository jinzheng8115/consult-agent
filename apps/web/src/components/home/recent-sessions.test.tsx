// @vitest-environment jsdom
import React from "react";
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { RecentSessions } from "./recent-sessions";

describe("RecentSessions", () => {
  it("renders continue-conversation links for each recent session", () => {
    render(
      <RecentSessions
        items={[
          { id: "sess_1", title: "OpenAI vs Anthropic" },
          { id: "sess_2", title: "Leverage and product taste" },
        ]}
      />,
    );

    expect(
      screen.getByRole("heading", { level: 2, name: "Continue conversations" }),
    ).toBeTruthy();
    expect(
      screen
        .getByRole("link", { name: "OpenAI vs Anthropic" })
        .getAttribute("href"),
    ).toBe("/chat?session=sess_1");
    expect(
      screen
        .getByRole("link", { name: "Leverage and product taste" })
        .getAttribute("href"),
    ).toBe("/chat?session=sess_2");
  });
});
