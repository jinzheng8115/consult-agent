// @vitest-environment jsdom
import React from "react";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

vi.mock("../../lib/api", async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../lib/api")>();

  return {
    ...actual,
    compareAdvisorAnswers: vi.fn(),
    requestAdvisorAnswer: vi.fn(),
  };
});

import ChatPage from "./page";
import {
  compareAdvisorAnswers,
  requestAdvisorAnswer,
} from "../../lib/api";

describe("ChatPage", () => {
  it("renders the Chinese chat experience and submits a follow-up message", async () => {
    vi.mocked(compareAdvisorAnswers).mockResolvedValue([
      {
        id: "cmp-steve-jobs-1",
        personaSlug: "steve-jobs",
        displayName: "Steve Jobs",
        message: "Focus is saying no to a hundred good ideas.",
      },
      {
        id: "cmp-naval-2",
        personaSlug: "naval",
        displayName: "Naval Ravikant",
        message: "Specific knowledge compounds when your strategy stays clear.",
      },
    ]);
    vi.mocked(requestAdvisorAnswer).mockResolvedValue({
      classification: "framework",
      usedRetrieval: false,
      answer: "先把目标用户、核心场景和取舍原则分别写成一句话。",
      retrieval: null,
      model: "test-advisor-model",
      usage: {
        promptTokens: 0,
        completionTokens: 0,
        totalTokens: 0,
      },
    });

    const { container } = render(
      await ChatPage({
        searchParams: Promise.resolve({
          persona: "steve-jobs",
          q: "How should I sharpen a product strategy?",
        }),
      }),
    );

    expect(
      screen.getByRole("heading", { name: "继续把你的情况告诉我" }),
    ).toBeTruthy();
    expect(screen.getByText("你")).toBeTruthy();
    expect(screen.getByPlaceholderText("继续说说你的情况")).toBeTruthy();
    expect(
      screen.getByText("How should I sharpen a product strategy?"),
    ).toBeTruthy();
    expect(
      screen.getByText("你可以先说说眼下最卡住的地方，我会陪你一起拆开看。"),
    ).toBeTruthy();
    expect(
      screen.getByRole("link", { name: "Compare advisors" }).getAttribute("href"),
    ).toBe("/compare");
    expect(screen.getByRole("button", { name: "发送" })).toBeTruthy();
    expect(
      screen.getByRole("heading", {
        level: 2,
        name: "Same question, different minds",
      }),
    ).toBeTruthy();

    const compareSection = screen
      .getByRole("heading", {
        level: 2,
        name: "Same question, different minds",
      })
      .closest("section");

    expect(compareSection).toBeTruthy();

    const compareList = within(compareSection as HTMLElement).getByRole("list", {
      name: "Advisor comparison responses",
    });
    const compareItems = within(compareList).getAllByRole("listitem");

    expect(compareItems).toHaveLength(2);
    expect(within(compareItems[0] as HTMLElement).getByText("Steve Jobs")).toBeTruthy();
    expect(
      within(compareItems[1] as HTMLElement).getByText("Naval Ravikant"),
    ).toBeTruthy();

    expect(
      container.querySelector('[data-persona-slug="steve-jobs"]'),
    ).toBeTruthy();
    expect(
      container.querySelector('[data-message-id^="cmp-steve-jobs-"]'),
    ).toBeTruthy();
    expect(
      screen
        .getByRole("link", { name: "Continue with Steve Jobs" })
        .getAttribute("href"),
    ).toContain(
      "/chat?persona=steve-jobs&q=How%20should%20I%20sharpen%20a%20product%20strategy%3F",
    );
    expect(container.querySelector('[data-mode="single_persona"]')).toBeTruthy();

    fireEvent.change(screen.getByPlaceholderText("继续说说你的情况"), {
      target: { value: "我应该先做哪一步？" },
    });
    fireEvent.click(screen.getByRole("button", { name: "发送" }));

    await waitFor(() => {
      expect(requestAdvisorAnswer).toHaveBeenCalledWith({
        mode: "single_persona",
        question: "我应该先做哪一步？",
        personaSlugs: ["steve-jobs"],
      });
    });
    await waitFor(() => {
      expect(
        screen.getByText("先把目标用户、核心场景和取舍原则分别写成一句话。"),
      ).toBeTruthy();
    });
    expect(screen.getByText("test-advisor-model")).toBeTruthy();
  });
});
