// @vitest-environment jsdom
import React from "react";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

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
  afterEach(() => {
    cleanup();
    vi.clearAllMocks();
  });

  it("renders the Chinese chat experience and keeps message history across turns", async () => {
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

    fireEvent.change(screen.getByRole("textbox", { name: "继续说说你的情况" }), {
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
    expect(screen.getByText("我需要重新梳理产品策略。")).toBeTruthy();
    expect(screen.queryByText("你可以先说说眼下最卡住的地方，我会陪你一起拆开看。")).toBeNull();
    expect(screen.getByText("test-advisor-model")).toBeTruthy();

    vi.mocked(requestAdvisorAnswer).mockResolvedValueOnce({
      classification: "framework",
      usedRetrieval: false,
      answer: "先确认这周最重要的决策，再拆成一个最小动作。",
      retrieval: null,
      model: "test-advisor-model-2",
      usage: {
        promptTokens: 0,
        completionTokens: 0,
        totalTokens: 0,
      },
    });

    fireEvent.change(screen.getByRole("textbox", { name: "继续说说你的情况" }), {
      target: { value: "如果时间不够，我该先砍掉什么？" },
    });
    fireEvent.click(screen.getByRole("button", { name: "发送" }));

    await waitFor(() => {
      expect(
        screen.getByText("先确认这周最重要的决策，再拆成一个最小动作。"),
      ).toBeTruthy();
    });
    expect(screen.getByText("我需要重新梳理产品策略。")).toBeTruthy();
    expect(screen.getAllByText("我应该先做哪一步？").length).toBeGreaterThan(0);
    expect(screen.getByText("如果时间不够，我该先砍掉什么？")).toBeTruthy();
  });

  it("shows a Chinese error message when the advisor request fails", async () => {
    vi.mocked(requestAdvisorAnswer).mockRejectedValueOnce(new Error("network error"));

    render(
      await ChatPage({
        searchParams: Promise.resolve({
          persona: "steve-jobs",
          q: "我需要重新梳理产品策略。",
        }),
      }),
    );

    fireEvent.change(screen.getByRole("textbox", { name: "继续说说你的情况" }), {
      target: { value: "先帮我抓最关键的问题。" },
    });
    fireEvent.click(screen.getByRole("button", { name: "发送" }));

    await waitFor(() => {
      expect(screen.getByRole("alert")).toBeTruthy();
    });
    expect(
      screen.getByText("这次回复没有成功，你可以再试一次。"),
    ).toBeTruthy();
    expect(
      (screen.getByRole("textbox", { name: "继续说说你的情况" }) as HTMLInputElement).value,
    ).toBe("先帮我抓最关键的问题。");
  });

  it("fills the input when a follow-up hint is clicked", async () => {
    render(
      await ChatPage({
        searchParams: Promise.resolve({
          persona: "steve-jobs",
          q: "我需要重新梳理产品策略。",
        }),
      }),
    );

    fireEvent.click(screen.getByRole("button", { name: "你能帮我理清轻重缓急吗？" }));

    expect(
      (screen.getByRole("textbox", { name: "继续说说你的情况" }) as HTMLInputElement).value,
    ).toBe("你能帮我理清轻重缓急吗？");
  });
});
