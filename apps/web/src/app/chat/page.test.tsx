// @vitest-environment jsdom
import React from "react";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

vi.mock("../../lib/api", async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../lib/api")>();

  return {
    ...actual,
    requestAdvisorAnswer: vi.fn(),
  };
});

import ChatPage from "./page";
import { requestAdvisorAnswer } from "../../lib/api";

describe("ChatPage", () => {
  it("renders the Chinese chat experience and submits a follow-up message", async () => {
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

    render(
      await ChatPage({
        searchParams: Promise.resolve({
          persona: "steve-jobs",
          q: "我需要重新梳理产品策略。",
        }),
      }),
    );

    expect(
      screen.getByRole("heading", { name: "继续把你的情况告诉我" }),
    ).toBeTruthy();
    expect(screen.getByText("你")).toBeTruthy();
    expect(screen.getByPlaceholderText("继续说说你的情况")).toBeTruthy();
    expect(screen.getByText("我需要重新梳理产品策略。")).toBeTruthy();
    expect(
      screen.getByText("你可以先说说眼下最卡住的地方，我会陪你一起拆开看。"),
    ).toBeTruthy();
    expect(screen.getByRole("button", { name: "发送" })).toBeTruthy();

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
