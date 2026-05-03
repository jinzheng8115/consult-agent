// @vitest-environment jsdom
import React from "react";
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import HomePage from "./page";
import { listPersonas, listSessions, requestAdvisorRouting } from "../lib/api";

const pushMock = vi.fn();

vi.mock("../lib/api", async (importOriginal) => {
  const actual = await importOriginal<typeof import("../lib/api")>();

  return {
    ...actual,
    listPersonas: vi.fn(),
    listSessions: vi.fn(),
    requestAdvisorRouting: vi.fn(),
  };
});

vi.mock("next/navigation", () => ({
  useRouter: () => ({
    push: pushMock,
  }),
}));

describe("HomePage", () => {
  beforeEach(() => {
    pushMock.mockReset();
    vi.mocked(listPersonas).mockResolvedValue([
      {
        name: "Steve Jobs",
        slug: "steve-jobs",
        summary: "陪你回到产品本质，判断什么该坚持，什么该砍掉。",
      },
      {
        name: "Naval Ravikant",
        slug: "naval",
        summary: "陪你想清长期选择、杠杆路径与人生判断。",
      },
      {
        name: "Paul Graham",
        slug: "paul-graham",
        summary: "陪你把创业问题拆回真实用户和建设动作。",
      },
    ]);
    vi.mocked(listSessions).mockResolvedValue([
      {
        id: "sess_1",
        title: "OpenAI vs Anthropic",
        updatedAt: "2026-04-29T00:00:00Z",
      },
    ]);
    vi.mocked(requestAdvisorRouting).mockResolvedValue({
      recommendedMode: "single",
      primaryAdvisorSlug: "naval",
      backupAdvisorSlugs: ["paul-graham", "steve-jobs"],
      confidence: 0.88,
      intent: "career",
      reason: "这个问题更偏长期选择。",
      shouldSwitch: false,
      switchType: "none",
      candidates: [],
    });
  });

  afterEach(() => {
    cleanup();
    vi.clearAllMocks();
  });

  it("renders the Chinese companion homepage entry points", async () => {
    render(await HomePage());

    expect(
      screen.getByRole("heading", { name: "把眼前这件事先说清楚" }),
    ).toBeTruthy();
    expect(screen.getByRole("button", { name: "先聊一位顾问" })).toBeTruthy();
    expect(screen.getByRole("button", { name: "多顾问咨询" })).toBeTruthy();
    expect(
      screen.getByRole("heading", { name: "今天适合和谁聊聊" }),
    ).toBeTruthy();
    expect(screen.getByRole("link", { name: "查看全部顾问" }).getAttribute("href")).toBe(
      "/advisors",
    );
    expect(
      screen.getByRole("heading", { level: 2, name: "没有合适的顾问？" }),
    ).toBeTruthy();
    expect(
      screen.getByRole("link", { name: "创建自己的顾问" }).getAttribute("href"),
    ).toBe("/advisors/new");

    const featuredSection = screen
      .getByRole("heading", { level: 2, name: "今天适合和谁聊聊" })
      .closest("section");

    expect(featuredSection).toBeTruthy();
    expect(
      within(featuredSection as HTMLElement).getAllByRole("heading", {
        level: 3,
      }).length,
    ).toBeGreaterThan(0);
    expect(
      screen.getByRole("heading", {
        level: 2,
        name: "继续上次的思路",
      }),
    ).toBeTruthy();

    fireEvent.change(screen.getByLabelText("想聊什么"), {
      target: { value: "我现在适合多看几个角度吗？" },
    });

    fireEvent.click(screen.getByRole("button", { name: "先聊一位顾问" }));
    await waitFor(() => {
      expect(pushMock).toHaveBeenCalledTimes(1);
    });
    expect(pushMock.mock.calls[0]?.[0]).toContain("/chat?q=");
    expect(pushMock.mock.calls[0]?.[0]).toContain("&persona=");
    expect(pushMock.mock.calls[0]?.[0]).toContain("&routeReason=");
    expect(pushMock.mock.calls[0]?.[0]).toContain("&routeConfidence=");

    cleanup();
    pushMock.mockReset();
    vi.mocked(requestAdvisorRouting).mockClear();
    render(await HomePage());
    fireEvent.change(screen.getByLabelText("想聊什么"), {
      target: { value: "我现在适合多看几个角度吗？" },
    });

    fireEvent.click(screen.getByRole("button", { name: "多顾问咨询" }));
    expect(pushMock).toHaveBeenCalledWith(
      "/advisors?mode=compare&q=%E6%88%91%E7%8E%B0%E5%9C%A8%E9%80%82%E5%90%88%E5%A4%9A%E7%9C%8B%E5%87%A0%E4%B8%AA%E8%A7%92%E5%BA%A6%E5%90%97%EF%BC%9F",
    );
    expect(requestAdvisorRouting).not.toHaveBeenCalled();
  });

  it("asks the user to enter a question before starting chat", async () => {
    render(await HomePage());

    fireEvent.click(screen.getByRole("button", { name: "先聊一位顾问" }));

    expect(screen.getByRole("alert")).toBeTruthy();
    expect(screen.getByText("请先输入问题，再开始咨询。")).toBeTruthy();
    expect(pushMock).not.toHaveBeenCalled();
  });

  it("opens multi-advisor preparation after the user enters a question", async () => {
    render(await HomePage());

    fireEvent.change(screen.getByLabelText("想聊什么"), {
      target: { value: "我想自己选几位顾问比较一下" },
    });
    fireEvent.click(screen.getByRole("button", { name: "多顾问咨询" }));

    expect(pushMock).toHaveBeenCalledWith(
      "/advisors?mode=compare&q=%E6%88%91%E6%83%B3%E8%87%AA%E5%B7%B1%E9%80%89%E5%87%A0%E4%BD%8D%E9%A1%BE%E9%97%AE%E6%AF%94%E8%BE%83%E4%B8%80%E4%B8%8B",
    );
    expect(requestAdvisorRouting).not.toHaveBeenCalled();
  });

  it("opens multi-advisor preparation even without a question", async () => {
    render(await HomePage());

    fireEvent.click(screen.getByRole("button", { name: "多顾问咨询" }));

    expect(pushMock).toHaveBeenCalledWith("/advisors?mode=compare");
    expect(requestAdvisorRouting).not.toHaveBeenCalled();
  });
});
