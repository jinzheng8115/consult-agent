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
            href: "/chat?q=OpenAI",
          },
        ]}
      />,
    );

    expect(
      screen
        .getByRole("link", { name: "OpenAI 和 Anthropic 应该怎么选" })
        .getAttribute("href"),
    ).toBe("/chat?q=OpenAI");
    expect(screen.getByText("2026-04-29")).toBeTruthy();
    expect(screen.getByRole("link", { name: "历史记录" }).getAttribute("href")).toBe("/history");
  });

  it("marks an ended recent session", () => {
    render(
      <RecentSessions
        items={[
          {
            id: "sess_1",
            title: "已经结束的问题",
            updatedAt: "2026-04-30T00:00:00Z",
            endedAt: "2026-04-30T00:00:00Z",
            href: "/chat?history=sess_1",
          },
        ]}
      />,
    );

    expect(screen.getByRole("link", { name: "已经结束的问题" })).toBeTruthy();
    expect(screen.getByText("已结束")).toBeTruthy();
  });
});
