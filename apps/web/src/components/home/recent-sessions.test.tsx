// @vitest-environment jsdom
import React from "react";
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { RecentSessions } from "./recent-sessions";

describe("RecentSessions", () => {
  it("renders continue-conversation links for each session item", () => {
    render(
      <RecentSessions
        items={[
          {
            id: "sess_1",
            title: "OpenAI 和 Anthropic 应该怎么选",
            updatedAt: "2026-04-29T00:00:00Z",
          },
        ]}
      />,
    );

    expect(
      screen
        .getByRole("link", { name: "OpenAI 和 Anthropic 应该怎么选" })
        .getAttribute("href"),
    ).toBe("/chat?session=sess_1");
    expect(screen.getByText("2026-04-29T00:00:00Z")).toBeTruthy();
  });
});
