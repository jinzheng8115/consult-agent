// @vitest-environment jsdom
import React from "react";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const pushMock = vi.fn();

vi.mock("next/navigation", () => ({
  useRouter: () => ({
    push: pushMock,
    refresh: vi.fn(),
  }),
}));

vi.mock("../../lib/api", async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../lib/api")>();

  return {
    ...actual,
    requestAdvisorAnswer: vi.fn(),
    requestFollowUpSuggestions: vi.fn(),
  };
});

import ChatPage from "./page";
import { requestAdvisorAnswer, requestFollowUpSuggestions } from "../../lib/api";

function buildChatResponse(overrides?: Partial<Awaited<ReturnType<typeof requestAdvisorAnswer>>>) {
  return {
    classification: "framework" as const,
    usedRetrieval: false,
    answer: "先把目标用户、核心场景和取舍原则分别写成一句话。",
    retrieval: null,
    model: "test-advisor-model",
    usage: {
      promptTokens: 0,
      completionTokens: 0,
      totalTokens: 0,
    },
    activePersonaSlug: "steve-jobs",
    activePersonaName: "史蒂夫·乔布斯 (Steve Jobs)",
    personaSwitched: false,
    switchReason: null,
    suggestedPersonaSlug: null,
    suggestedPersonaName: null,
    suggestionReason: null,
    ...overrides,
  };
}

describe("ChatPage", () => {
  beforeEach(() => {
    vi.mocked(requestFollowUpSuggestions).mockResolvedValue([]);
  });

  afterEach(() => {
    cleanup();
    vi.clearAllMocks();
    window.localStorage.clear();
  });

  it("renders the Chinese chat experience and keeps message history across turns", async () => {
    vi.mocked(requestAdvisorAnswer).mockResolvedValue(buildChatResponse());

    render(
      await ChatPage({
        searchParams: Promise.resolve({
          persona: "steve-jobs",
          q: "我需要重新梳理产品策略。",
        }),
      }),
    );

    expect(
      screen.getByRole("heading", { name: "这件事我先听你说" }),
    ).toBeTruthy();
    expect(screen.getByText("史蒂夫·乔布斯 (Steve Jobs)")).toBeTruthy();
    expect(screen.getByText("你")).toBeTruthy();
    expect(screen.getByPlaceholderText("继续说你的想法，或者补充一点背景")).toBeTruthy();
    expect(screen.getByText("我需要重新梳理产品策略。")).toBeTruthy();
    expect(screen.getByRole("link", { name: "返回首页" })).toBeTruthy();
    expect(screen.getByRole("button", { name: "结束对话" })).toBeTruthy();

    await waitFor(() => {
      expect(requestAdvisorAnswer).toHaveBeenCalledWith(
        expect.objectContaining({
          mode: "single_persona",
          question: "我需要重新梳理产品策略。",
          personaSlugs: ["steve-jobs"],
          sessionContext: expect.objectContaining({
            routeMode: "locked",
            currentPersonaSlug: "steve-jobs",
          }),
        }),
      );
    });

    fireEvent.change(screen.getByRole("textbox", { name: "继续说说你的情况" }), {
      target: { value: "我应该先做哪一步？" },
    });
    fireEvent.click(screen.getByRole("button", { name: "发送" }));

    await waitFor(() => {
      expect(requestAdvisorAnswer).toHaveBeenCalledWith(
        expect.objectContaining({
          mode: "single_persona",
          question: "我应该先做哪一步？",
          personaSlugs: ["steve-jobs"],
          sessionContext: expect.objectContaining({
            routeMode: "locked",
            currentPersonaSlug: "steve-jobs",
          }),
        }),
      );
    });
    await waitFor(() => {
      expect(
        screen.getAllByText("先把目标用户、核心场景和取舍原则分别写成一句话。").length,
      ).toBeGreaterThan(0);
    });
    expect(screen.getByRole("button", { name: "发送" })).toBeTruthy();
    expect(screen.getByText("我需要重新梳理产品策略。")).toBeTruthy();
    vi.mocked(requestAdvisorAnswer).mockResolvedValueOnce(
      buildChatResponse({
        answer: "先确认这周最重要的决策，再拆成一个最小动作。",
        model: "test-advisor-model-2",
      }),
    );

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
    expect(
      JSON.parse(window.localStorage.getItem("ai-consult-chat-history") ?? "[]")[0],
    ).toMatchObject({
      title: "我需要重新梳理产品策略。",
      href: expect.stringContaining("/chat?persona=steve-jobs&history=chat-"),
    });
    expect(JSON.parse(window.localStorage.getItem("ai-consult-chat-history") ?? "[]")).toHaveLength(1);
  });

  it("keeps manual advisor chats blank until the user asks a question", async () => {
    render(
      await ChatPage({
        searchParams: Promise.resolve({
          persona: "steve-jobs",
        }),
      }),
    );

    expect(screen.getByText("当前顾问")).toBeTruthy();
    expect(screen.getByText("史蒂夫·乔布斯 (Steve Jobs)")).toBeTruthy();
    expect(screen.queryByText("我现在最该先梳理什么？")).toBeNull();
    expect(
      (screen.getByRole("textbox", { name: "继续说说你的情况" }) as HTMLInputElement).value,
    ).toBe("");
    expect(requestAdvisorAnswer).not.toHaveBeenCalled();
  });

  it("shows return to advisor detail when chat is opened from persona detail", async () => {
    render(
      await ChatPage({
        searchParams: Promise.resolve({
          persona: "steve-jobs",
          source: "persona-detail",
        }),
      }),
    );

    expect(screen.getByRole("link", { name: "返回顾问详情" }).getAttribute("href")).toBe(
      "/personas/steve-jobs",
    );
    expect(screen.getByText("从顾问详情进入")).toBeTruthy();
  });

  it("clears the composer immediately while the advisor is thinking", async () => {
    vi.mocked(requestAdvisorAnswer).mockReturnValue(
      new Promise(() => undefined) as ReturnType<typeof requestAdvisorAnswer>,
    );

    render(
      await ChatPage({
        searchParams: Promise.resolve({
          persona: "steve-jobs",
        }),
      }),
    );

    const input = screen.getByRole("textbox", {
      name: "继续说说你的情况",
    }) as HTMLInputElement;

    fireEvent.change(input, {
      target: { value: "我应该先做哪一步？" },
    });
    fireEvent.click(screen.getByRole("button", { name: "发送" }));

    expect(input.value).toBe("");
    expect(screen.getByRole("button", { name: "发送中" })).toBeTruthy();
  });

  it("shows the matched advisor when user asks directly without choosing one", async () => {
    vi.mocked(requestAdvisorAnswer).mockResolvedValue(
      buildChatResponse({
        answer: "长期投资先看期限、复利能力和你能否长期拿得住。",
        activePersonaSlug: "naval",
        activePersonaName: "纳瓦尔·拉维坎特 (Naval Ravikant)",
      }),
    );

    render(
      await ChatPage({
        searchParams: Promise.resolve({
          q: "我现在该不该换工作",
        }),
      }),
    );

    expect(screen.getByText("已根据你的问题匹配顾问")).toBeTruthy();
    expect(screen.getByText("纳瓦尔·拉维坎特 (Naval Ravikant)")).toBeTruthy();

    await waitFor(() => {
      expect(requestAdvisorAnswer).toHaveBeenCalledWith(
        expect.objectContaining({
          mode: "single_persona",
          question: "我现在该不该换工作",
          personaSlugs: ["naval"],
          sessionContext: expect.objectContaining({
            routeMode: "adaptive",
            currentPersonaSlug: "naval",
          }),
        }),
      );
    });
  });

  it("shows a Chinese error message when the advisor request fails", async () => {
    vi.mocked(requestAdvisorAnswer)
      .mockResolvedValueOnce(buildChatResponse())
      .mockRejectedValueOnce(new Error("network error"));

    render(
      await ChatPage({
        searchParams: Promise.resolve({
          persona: "steve-jobs",
          q: "我需要重新梳理产品策略。",
        }),
      }),
    );

    await waitFor(() => {
      expect(screen.getByRole("button", { name: "发送" })).toBeTruthy();
    });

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

    fireEvent.click(
      screen.getByRole("button", {
        name: "围绕「我需要重新梳理产品策略」，下一步最小动作是什么？",
      }),
    );

    expect(
      (screen.getByRole("textbox", { name: "继续说说你的情况" }) as HTMLInputElement).value,
    ).toBe("围绕「我需要重新梳理产品策略」，下一步最小动作是什么？");
  });

  it("renders LLM-generated follow-up suggestions for the latest user question", async () => {
    vi.mocked(requestAdvisorAnswer).mockResolvedValue(buildChatResponse());
    vi.mocked(requestFollowUpSuggestions).mockResolvedValue([
      "先验证哪个用户场景？",
      "原型第一版该砍掉什么？",
    ]);

    render(
      await ChatPage({
        searchParams: Promise.resolve({
          persona: "andrej-karpathy",
          q: "我想做一个 AI 硬件原型",
        }),
      }),
    );

    await waitFor(() => {
      expect(screen.getByRole("button", { name: "先验证哪个用户场景？" })).toBeTruthy();
    });
    expect(screen.getByRole("button", { name: "原型第一版该砍掉什么？" })).toBeTruthy();
    expect(requestFollowUpSuggestions).toHaveBeenCalledWith(
      expect.objectContaining({
        question: "我想做一个 AI 硬件原型",
        advisorName: expect.stringContaining("Karpathy"),
      }),
    );
  });

  it("ends the conversation and returns to home", async () => {
    vi.mocked(requestAdvisorAnswer).mockResolvedValue(buildChatResponse());

    render(
      await ChatPage({
        searchParams: Promise.resolve({
          persona: "steve-jobs",
          q: "我需要重新梳理产品策略。",
        }),
      }),
    );

    await waitFor(() => {
      expect(requestAdvisorAnswer).toHaveBeenCalled();
    });

    fireEvent.click(screen.getByRole("button", { name: "结束对话" }));
    expect(pushMock).toHaveBeenCalledWith("/");
  });

  it("shows transfer suggestion for locked advisor and allows switching manually", async () => {
    vi.mocked(requestAdvisorAnswer).mockResolvedValue(
      buildChatResponse({
        answer: "先从你现在最在意的职业约束开始看。",
        suggestedPersonaSlug: "munger",
        suggestedPersonaName: "查理·芒格 (Charlie Munger)",
        suggestionReason: "用户要求用TOC识别供应瓶颈，munger擅长多元思维模型，retrieval_score最高；elon-musk可作为补充。",
      }),
    );

    render(
      await ChatPage({
        searchParams: Promise.resolve({
          persona: "steve-jobs",
          q: "我现在该不该换工作",
        }),
      }),
    );

    await waitFor(() => {
      expect(screen.getByText("建议切换顾问")).toBeTruthy();
    });
    expect(screen.getByText("当前顾问：史蒂夫·乔布斯 (Steve Jobs)")).toBeTruthy();
    expect(screen.getByText("推荐顾问：查理·芒格 (Charlie Munger)")).toBeTruthy();
    expect(screen.getByText(/查理·芒格 \(Charlie Munger\)擅长多元思维模型/)).toBeTruthy();
    expect(screen.getByText(/匹配度最高/)).toBeTruthy();
    expect(screen.getByText(/埃隆·马斯克 \(Elon Musk\)可作为补充/)).toBeTruthy();

    fireEvent.click(
      screen.getByRole("button", { name: "切换到 查理·芒格 (Charlie Munger)" }),
    );

    expect(screen.getByText("查理·芒格 (Charlie Munger)")).toBeTruthy();
    expect(
      screen.getByText("已切换到 查理·芒格 (Charlie Munger)，后面由 TA 接着和你聊。"),
    ).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: "切回 史蒂夫·乔布斯 (Steve Jobs)" }));

    expect(screen.getByText("史蒂夫·乔布斯 (Steve Jobs)")).toBeTruthy();
    expect(
      screen.getByText("已切回 史蒂夫·乔布斯 (Steve Jobs)，继续由原顾问陪你聊。"),
    ).toBeTruthy();
  });

  it("allows dismissing transfer suggestion", async () => {
    vi.mocked(requestAdvisorAnswer).mockResolvedValue(
      buildChatResponse({
        suggestedPersonaSlug: "naval",
        suggestedPersonaName: "纳瓦尔·拉维坎特 (Naval Ravikant)",
        suggestionReason: "这个问题更偏向长期选择与职业判断。如果你愿意，我可以转给 纳瓦尔·拉维坎特 (Naval Ravikant) 接着聊。",
      }),
    );

    render(
      await ChatPage({
        searchParams: Promise.resolve({
          persona: "steve-jobs",
          q: "我现在该不该换工作",
        }),
      }),
    );

    await waitFor(() => {
      expect(screen.getByRole("button", { name: "先不切" })).toBeTruthy();
    });

    fireEvent.click(screen.getByRole("button", { name: "先不切" }));
    expect(screen.queryByRole("button", { name: "先不切" })).toBeNull();
  });

  it("restores a finished history session and keeps input disabled", async () => {
    window.localStorage.setItem(
      "ai-consult-chat-history",
      JSON.stringify([
        {
          id: "sess_finished",
          title: "我应该继续做这个方向吗",
          personaSlug: "steve-jobs",
          personaName: "Steve Jobs",
          updatedAt: "2026-04-30T00:00:00Z",
          endedAt: "2026-04-30T00:00:00Z",
          href: "/chat?persona=steve-jobs&history=sess_finished",
          messages: [
            {
              id: "msg-1",
              role: "user",
              text: "我应该继续做这个方向吗",
            },
            {
              id: "msg-2",
              role: "advisor",
              text: "先判断这件事是不是你真正想长期投入的。",
            },
          ],
        },
      ]),
    );

    render(
      await ChatPage({
        searchParams: Promise.resolve({
          persona: "steve-jobs",
          history: "sess_finished",
        }),
      }),
    );

    await waitFor(() => {
      expect(screen.getByText("这段对话已经结束。你可以返回首页，重新开始一个新问题。")).toBeTruthy();
    });
    expect(
      screen.getByRole("textbox", { name: "继续说说你的情况" }).hasAttribute("disabled"),
    ).toBe(true);
    expect(screen.getByText("先判断这件事是不是你真正想长期投入的。")).toBeTruthy();
    expect(requestAdvisorAnswer).not.toHaveBeenCalled();
  });

  it("continues from compare history with the selected advisor records without resending the old question", async () => {
    window.localStorage.setItem(
      "ai-consult-chat-history",
      JSON.stringify([
        {
          id: "compare-session",
          mode: "compare",
          title: "我该怎么比较不同顾问的建议？",
          question: "第二轮我该先看哪个角度？",
          personaSlug: "steve-jobs",
          personaName: "史蒂夫·乔布斯 (Steve Jobs)",
          comparePersonaSlugs: ["steve-jobs", "naval"],
          updatedAt: "2026-04-30T00:00:00Z",
          href: "/compare?history=compare-session",
          messages: [
            {
              id: "compare-user-1",
              role: "user",
              text: "我该怎么比较不同顾问的建议？",
            },
            {
              id: "cmp-steve-jobs-1",
              role: "advisor",
              text: "先看产品取舍，不要同时追太多目标。",
              personaSlug: "steve-jobs",
              personaName: "史蒂夫·乔布斯 (Steve Jobs)",
            },
            {
              id: "cmp-naval-1",
              role: "advisor",
              text: "先看长期复利和自由度。",
              personaSlug: "naval",
              personaName: "纳瓦尔·拉维坎特 (Naval Ravikant)",
            },
            {
              id: "compare-user-2",
              role: "user",
              text: "第二轮我该先看哪个角度？",
            },
            {
              id: "cmp-steve-jobs-2",
              role: "advisor",
              text: "先确定用户真正会在什么场景里使用。",
              personaSlug: "steve-jobs",
              personaName: "史蒂夫·乔布斯 (Steve Jobs)",
            },
          ],
        },
      ]),
    );

    render(
      await ChatPage({
        searchParams: Promise.resolve({
          persona: "steve-jobs",
          compareHistory: "compare-session",
        }),
      }),
    );

    await waitFor(() => {
      expect(screen.getByText("从多顾问咨询转来")).toBeTruthy();
    });
    expect(screen.getByRole("link", { name: "返回多顾问咨询" }).getAttribute("href")).toBe(
      "/compare?history=compare-session",
    );
    expect(screen.getByText("我该怎么比较不同顾问的建议？")).toBeTruthy();
    expect(screen.getByText("先看产品取舍，不要同时追太多目标。")).toBeTruthy();
    expect(screen.getByText("第二轮我该先看哪个角度？")).toBeTruthy();
    expect(screen.getByText("先确定用户真正会在什么场景里使用。")).toBeTruthy();
    expect(screen.queryByText("先看长期复利和自由度。")).toBeNull();
    expect(
      (screen.getByRole("textbox", { name: "继续说说你的情况" }) as HTMLInputElement).value,
    ).toBe("");
    expect(requestAdvisorAnswer).not.toHaveBeenCalled();
  });
});
