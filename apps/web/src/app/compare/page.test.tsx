// @vitest-environment jsdom
import React from "react";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

const pushMock = vi.fn();

vi.mock("next/navigation", () => ({
  useRouter: () => ({
    push: pushMock,
  }),
}));

vi.mock("../../lib/api", async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../lib/api")>();

  return {
    ...actual,
    compareAdvisorAnswers: vi.fn(),
    listPersonas: vi.fn(),
  };
});

import ComparePage from "./page";
import { compareAdvisorAnswers, listPersonas, type PersonaSummary } from "../../lib/api";

const PERSONAS: PersonaSummary[] = [
  {
    name: "Steve Jobs",
    slug: "steve-jobs",
    summary: "更适合陪你打磨产品判断、品味取舍与关键战略选择。",
  },
  {
    name: "Naval Ravikant",
    slug: "naval",
    summary: "更适合陪你想清长期选择、杠杆路径与人生/事业判断。",
  },
  {
    name: "Paul Graham",
    slug: "paul-graham",
    summary: "更适合陪你拆创业问题、识别模式并回到真实建设现场。",
  },
  {
    name: "Andrej Karpathy",
    slug: "andrej-karpathy",
    summary: "更适合分析 AI、编程、模型、技术判断与学习路线。",
  },
  {
    name: "Ilya Sutskever",
    slug: "ilya-sutskever",
    summary: "更适合讨论模型能力边界、研究方向和 AI 直觉判断。",
  },
  {
    name: "Richard Feynman",
    slug: "feynman",
    summary: "更适合把复杂问题讲清楚，找到真正没想明白的地方。",
  },
];

function buildDisplayName(slug: string) {
  if (slug === "steve-jobs") {
    return "史蒂夫·乔布斯 (Steve Jobs)";
  }

  if (slug === "naval") {
    return "纳瓦尔·拉维坎特 (Naval Ravikant)";
  }

  if (slug === "paul-graham") {
    return "保罗·格雷厄姆 (Paul Graham)";
  }

  if (slug === "andrej-karpathy") {
    return "安德烈·卡帕西 (Andrej Karpathy)";
  }

  if (slug === "ilya-sutskever") {
    return "伊利亚·苏茨凯弗 (Ilya Sutskever)";
  }

  return "理查德·费曼 (Richard Feynman)";
}

function buildItems(question: string, personaSlugs = ["steve-jobs", "naval", "paul-graham"]) {
  return personaSlugs.map((slug, index) => ({
    id: `cmp-${slug}-${index + 1}`,
    personaSlug: slug,
    displayName: buildDisplayName(slug),
    summary: `这是 ${slug} 的一句简介。`,
    message: `${slug} 对这个问题的看法：${question}`,
  }));
}

function createDeferred<T>() {
  let resolve!: (value: T) => void;
  let reject!: (reason?: unknown) => void;
  const promise = new Promise<T>((res, rej) => {
    resolve = res;
    reject = rej;
  });

  return { promise, resolve, reject };
}

describe("ComparePage", () => {
  afterEach(() => {
    cleanup();
    vi.mocked(compareAdvisorAnswers).mockReset();
    vi.mocked(listPersonas).mockReset();
    pushMock.mockReset();
    window.localStorage.clear();
  });

  it("renders the Chinese compare workspace and keeps submitted question semantics stable", async () => {
    const initialQuestion = "我该怎么比较不同顾问的建议？";
    const nextQuestion = "我现在应该先看哪个角度？";

    vi.mocked(listPersonas).mockResolvedValue(PERSONAS);
    vi.mocked(compareAdvisorAnswers)
      .mockResolvedValueOnce(buildItems(initialQuestion))
      .mockResolvedValueOnce(buildItems(nextQuestion));

    render(
      await ComparePage({
        searchParams: Promise.resolve({
          q: initialQuestion,
        }),
      }),
    );

    expect(screen.getByRole("heading", { name: "把一个问题交给几位顾问一起看" })).toBeTruthy();
    expect(screen.getByText("同一个问题，几位顾问会从不同角度回应你。")).toBeTruthy();
    expect((screen.getByRole("textbox", { name: "多顾问问题" }) as HTMLInputElement).value).toBe("");
    expect(screen.getByText(`你正在讨论：${initialQuestion}`)).toBeTruthy();
    expect(screen.getByText(/这次先由/)).toBeTruthy();
    expect(screen.getByText("接下来怎么继续")).toBeTruthy();
    expect(screen.getByText("第 1 轮咨询")).toBeTruthy();

    const lists = screen.getAllByRole("list");
    expect(lists.length).toBeGreaterThanOrEqual(1);
    expect(screen.getAllByRole("link", { name: /继续和 .* 单聊/ }).length).toBeGreaterThanOrEqual(1);
    await waitFor(() => {
      expect(
        screen.getByRole("link", { name: "继续和 史蒂夫·乔布斯 单聊" }).getAttribute("href"),
      ).toContain("/chat?persona=steve-jobs&compareHistory=chat-");
    });
    expect(
      screen.getByRole("link", { name: "继续和 史蒂夫·乔布斯 单聊" }).getAttribute("href"),
    ).not.toContain("&q=");

    fireEvent.change(screen.getByRole("textbox", { name: "多顾问问题" }), {
      target: { value: nextQuestion },
    });

    expect(screen.getByDisplayValue(nextQuestion)).toBeTruthy();
    expect(screen.getByText(`你正在讨论：${initialQuestion}`)).toBeTruthy();
    expect(
      screen.getByRole("link", { name: "继续和 史蒂夫·乔布斯 单聊" }).getAttribute("href"),
    ).toContain("/chat?persona=steve-jobs&compareHistory=chat-");

    fireEvent.click(screen.getByRole("button", { name: "继续多顾问咨询" }));

    await waitFor(() => {
      expect(compareAdvisorAnswers).toHaveBeenLastCalledWith(nextQuestion, [
        "steve-jobs",
        "naval",
        "paul-graham",
      ]);
    });
    await waitFor(() => {
      expect(screen.getByText(`你正在讨论：${nextQuestion}`)).toBeTruthy();
    });
    expect(screen.getByText("第 2 轮咨询")).toBeTruthy();
    expect(
      screen.getAllByRole("link", { name: "继续和 史蒂夫·乔布斯 单聊" }).at(-1)?.getAttribute("href"),
    ).toContain("/chat?persona=steve-jobs&compareHistory=chat-");
    expect(screen.getByText(`steve-jobs 对这个问题的看法：${nextQuestion}`)).toBeTruthy();
    await waitFor(() => {
      const history = JSON.parse(window.localStorage.getItem("ai-consult-chat-history") ?? "[]");
      expect(history).toHaveLength(1);
      expect(history[0].mode).toBe("compare");
      expect(history[0].messages.filter((message: { role: string }) => message.role === "user")).toHaveLength(2);
    });
  });

  it("opens an empty compare workspace without sending a default question", async () => {
    vi.mocked(listPersonas).mockResolvedValue(PERSONAS);

    render(
      await ComparePage({
        searchParams: Promise.resolve({
          q: "   ",
        }),
      }),
    );

    expect(compareAdvisorAnswers).not.toHaveBeenCalled();
    expect((screen.getByRole("textbox", { name: "多顾问问题" }) as HTMLInputElement).value).toBe("");
    expect(screen.getByRole("button", { name: "开始咨询" })).toBeTruthy();
    expect(screen.queryByText("先看看这几位顾问会分别怎么回应你")).toBeNull();
  });

  it("dedupes, filters, and limits explicit URL persona slugs before comparing", async () => {
    const initialQuestion = "我想同时听几位顾问怎么看增长问题";
    const selectedPersonaSlugs = ["naval", "paul-graham", "andrej-karpathy"];

    vi.mocked(listPersonas).mockResolvedValue(PERSONAS);
    vi.mocked(compareAdvisorAnswers).mockResolvedValueOnce(
      buildItems(initialQuestion, selectedPersonaSlugs),
    );

    render(
      await ComparePage({
        searchParams: Promise.resolve({
          q: initialQuestion,
          personas: "naval,unknown,paul-graham,andrej-karpathy,feynman,naval",
        }),
      }),
    );

    expect(compareAdvisorAnswers).toHaveBeenCalledWith(initialQuestion, selectedPersonaSlugs);
    expect(screen.getByText("主顾问 · 纳瓦尔·拉维坎特 (Naval Ravikant)")).toBeTruthy();
    expect(screen.getByText("补充视角 · 保罗·格雷厄姆 (Paul Graham)")).toBeTruthy();
    expect(screen.getByText("补充视角 · 安德烈·卡帕西 (Andrej Karpathy)")).toBeTruthy();
  });

  it("shows a Chinese error and keeps the last successful result semantics when compare fails", async () => {
    const initialQuestion = "我该怎么比较不同顾问的建议？";
    const failedQuestion = "帮我换个角度再看一遍。";

    vi.mocked(listPersonas).mockResolvedValue(PERSONAS);
    vi.mocked(compareAdvisorAnswers)
      .mockResolvedValueOnce(buildItems(initialQuestion))
      .mockRejectedValueOnce(new Error("network error"));

    render(
      await ComparePage({
        searchParams: Promise.resolve({
          q: initialQuestion,
        }),
      }),
    );

    fireEvent.change(screen.getByRole("textbox", { name: "多顾问问题" }), {
      target: { value: failedQuestion },
    });
    fireEvent.click(screen.getByRole("button", { name: "继续多顾问咨询" }));

    await waitFor(() => {
      expect(screen.getByRole("alert")).toBeTruthy();
    });
    expect(screen.getByText("这次咨询没有成功，你可以再试一次。")).toBeTruthy();
    expect(screen.getByDisplayValue(failedQuestion)).toBeTruthy();
    expect(screen.getByText(`你正在讨论：${initialQuestion}`)).toBeTruthy();
    await waitFor(() => {
      expect(
        screen.getByRole("link", { name: "继续和 史蒂夫·乔布斯 单聊" }).getAttribute("href"),
      ).toContain("/chat?persona=steve-jobs&compareHistory=chat-");
    });
  });

  it("shows an actionable message when the backend API is offline", async () => {
    const initialQuestion = "我该怎么比较不同顾问的建议？";

    vi.mocked(listPersonas).mockResolvedValue(PERSONAS);
    vi.mocked(compareAdvisorAnswers)
      .mockResolvedValueOnce(buildItems(initialQuestion))
      .mockRejectedValueOnce(
        new Error("API chat request failed before reaching the backend."),
      );

    render(
      await ComparePage({
        searchParams: Promise.resolve({
          q: initialQuestion,
        }),
      }),
    );

    fireEvent.change(screen.getByRole("textbox", { name: "多顾问问题" }), {
      target: { value: "再帮我从风险角度看一下。" },
    });
    fireEvent.click(screen.getByRole("button", { name: "继续多顾问咨询" }));

    await waitFor(() => {
      expect(
        screen.getByText("后端接口还没有启动，请先运行 pnpm run run:v1。"),
      ).toBeTruthy();
    });
  });

  it("disables repeat submit while pending", async () => {
    const initialQuestion = "我该怎么比较不同顾问的建议？";
    const deferred = createDeferred<ReturnType<typeof buildItems>>();

    vi.mocked(listPersonas).mockResolvedValue(PERSONAS);
    vi.mocked(compareAdvisorAnswers)
      .mockResolvedValueOnce(buildItems(initialQuestion))
      .mockReturnValueOnce(deferred.promise);

    render(
      await ComparePage({
        searchParams: Promise.resolve({
          q: initialQuestion,
        }),
      }),
    );

    fireEvent.change(screen.getByRole("textbox", { name: "多顾问问题" }), {
      target: { value: "我应该怎么排序这些建议？" },
    });
    fireEvent.click(screen.getByRole("button", { name: "继续多顾问咨询" }));

    await waitFor(() => {
      expect(
        screen.getByRole("button", { name: "顾问们正在整理…" }).hasAttribute("disabled"),
      ).toBe(true);
    });
    expect(
      (screen.getByRole("textbox", { name: "多顾问问题" }) as HTMLInputElement).value,
    ).toBe("");
    expect(screen.getByRole("textbox", { name: "多顾问问题" }).hasAttribute("disabled")).toBe(
      true,
    );
    expect(screen.getByRole("status")).toBeTruthy();
    expect(screen.getByText("正在咨询")).toBeTruthy();
    expect(screen.getByText("匹配顾问视角")).toBeTruthy();
    expect(screen.getByText("整理多位顾问回复")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "顾问们正在整理…" }));
    expect(compareAdvisorAnswers).toHaveBeenCalledTimes(2);

    deferred.resolve(buildItems("我应该怎么排序这些建议？"));

    await waitFor(() => {
      expect(screen.getByRole("button", { name: "继续多顾问咨询" })).toBeTruthy();
    });
  });

  it("selects an AI-focused advisor trio for AI questions", async () => {
    const aiQuestion = "我该怎么学 AI 工程和模型训练？";

    vi.mocked(listPersonas).mockResolvedValue(PERSONAS);
    vi.mocked(compareAdvisorAnswers).mockResolvedValueOnce(
      buildItems(aiQuestion, ["andrej-karpathy", "ilya-sutskever", "feynman"]),
    );

    render(
      await ComparePage({
        searchParams: Promise.resolve({
          q: aiQuestion,
        }),
      }),
    );

    await waitFor(() => {
      expect(compareAdvisorAnswers).toHaveBeenCalledWith(aiQuestion, [
        "andrej-karpathy",
        "ilya-sutskever",
        "feynman",
      ]);
    });
    expect(screen.getByText("主顾问 · 安德烈·卡帕西 (Andrej Karpathy)")).toBeTruthy();
    expect(screen.getByText("补充视角 · 伊利亚·苏茨凯弗 (Ilya Sutskever)")).toBeTruthy();
  });

  it("prompts for a follow-up question instead of silently submitting empty input", async () => {
    const initialQuestion = "我该怎么比较不同顾问的建议？";

    vi.mocked(listPersonas).mockResolvedValue(PERSONAS);
    vi.mocked(compareAdvisorAnswers).mockResolvedValueOnce(buildItems(initialQuestion));

    render(
      await ComparePage({
        searchParams: Promise.resolve({
          q: initialQuestion,
        }),
      }),
    );

    fireEvent.change(screen.getByRole("textbox", { name: "多顾问问题" }), {
      target: { value: "   " },
    });
    fireEvent.click(screen.getByRole("button", { name: "继续多顾问咨询" }));

    expect(screen.getByRole("alert")).toBeTruthy();
    expect(
      screen.getByText("先写下你想继续追问的问题，我再让几位顾问接着回答。"),
    ).toBeTruthy();
    expect(compareAdvisorAnswers).toHaveBeenCalledTimes(1);
  });

  it("reuses an existing compare history item for the same active consultation", async () => {
    const initialQuestion = "我该怎么比较不同顾问的建议？";
    window.localStorage.setItem(
      "ai-consult-chat-history",
      JSON.stringify([
        {
          id: "compare-existing",
          mode: "compare",
          title: initialQuestion,
          question: initialQuestion,
          personaSlug: "steve-jobs",
          personaName: "史蒂夫·乔布斯 (Steve Jobs)",
          comparePersonaSlugs: ["steve-jobs", "naval", "paul-graham"],
          updatedAt: "2026-04-30T08:00:00Z",
          href: "/compare?history=compare-existing",
          messages: [],
        },
      ]),
    );

    vi.mocked(listPersonas).mockResolvedValue(PERSONAS);
    vi.mocked(compareAdvisorAnswers).mockResolvedValueOnce(buildItems(initialQuestion));

    render(
      await ComparePage({
        searchParams: Promise.resolve({
          q: initialQuestion,
        }),
      }),
    );

    await waitFor(() => {
      const history = JSON.parse(window.localStorage.getItem("ai-consult-chat-history") ?? "[]");
      expect(history).toHaveLength(1);
      expect(history[0].id).toBe("compare-existing");
      expect(history[0].messages.filter((message: { role: string }) => message.role === "user")).toHaveLength(1);
    });
  });
});
