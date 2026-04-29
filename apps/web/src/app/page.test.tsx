// @vitest-environment jsdom
import React from "react";
import { fireEvent, render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import HomePage from "./page";

describe("HomePage", () => {
  it("renders the V1 homepage hero and persona discovery entry points", async () => {
    render(await HomePage());

    expect(
      screen.getByRole("heading", { level: 1, name: "Advisor Chat" }),
    ).toBeTruthy();
    expect(
      screen.getByPlaceholderText("Ask a question..."),
    ).toBeTruthy();
    expect(
      screen.getByRole("link", { name: "Ask one advisor" }).getAttribute("href"),
    ).toBe("/chat?persona=steve-jobs");
    expect(
      screen
        .getByRole("link", { name: "Compare advisors" })
        .getAttribute("href"),
    ).toBe("/compare");
    expect(
      screen.getByRole("heading", { level: 2, name: "Featured personas" }),
    ).toBeTruthy();

    const featuredSection = screen
      .getByRole("heading", { level: 2, name: "Featured personas" })
      .closest("section");

    expect(featuredSection).toBeTruthy();
    expect(
      within(featuredSection as HTMLElement).getByRole("heading", {
        level: 3,
        name: "Steve Jobs",
      }),
    ).toBeTruthy();
    expect(
      screen.getByRole("heading", {
        level: 2,
        name: "Continue conversations",
      }),
    ).toBeTruthy();

    fireEvent.change(screen.getByPlaceholderText("Ask a question..."), {
      target: { value: "Should I compare perspectives?" },
    });
    expect(screen.getByRole("link", { name: "Compare advisors" }).getAttribute("href")).toBe(
      "/compare?q=Should+I+compare+perspectives%3F",
    );
  });
});
