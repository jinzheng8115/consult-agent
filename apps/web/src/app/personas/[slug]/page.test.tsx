// @vitest-environment jsdom
import React from "react";
import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

vi.mock("../../../lib/api", () => ({
  getPersonaBySlug: vi.fn(async (slug: string) => {
    if (slug === "ai-growth-advisor") {
      return {
        name: "AI 增长顾问",
        slug: "ai-growth-advisor",
        summary: "帮你拆解 AI 产品增长、留存和转化问题。",
        skill_name: "ai-growth-advisor",
        source_path: "/tmp/ai-growth-advisor",
        profile: {
          categories: ["产品", "增长"],
          bestFor: ["AI 产品增长", "用户留存"],
          notBestFor: ["医疗诊断"],
          conversationStarters: ["我的 AI 产品留存低，该先改哪里？"],
        },
      };
    }

    return {
      name: "Steve Jobs",
      slug: "steve-jobs",
      summary: "更适合陪你打磨产品判断、品味取舍与关键战略选择。",
      skill_name: "steve-jobs-perspective",
      source_path: "/tmp/steve-jobs-perspective",
      profile: null,
    };
  }),
}));

import PersonaDetailPage from "./page";

describe("PersonaDetailPage", () => {
  it("renders persona detail fallback data", async () => {
    render(await PersonaDetailPage({ params: Promise.resolve({ slug: "steve-jobs" }) }));

    expect(
      screen.getByRole("heading", { level: 1, name: "这位顾问是史蒂夫·乔布斯 (Steve Jobs)" }),
    ).toBeTruthy();
    expect(screen.getByRole("link", { name: "现在就和 TA 聊" })).toBeTruthy();
    expect(screen.getByRole("link", { name: "加入多顾问一起看看" })).toBeTruthy();
    expect(screen.getByText("适合这样开场")).toBeTruthy();
    expect(screen.getByRole("heading", { level: 2, name: "回答风格" })).toBeTruthy();
    expect(screen.getByText("更偏第一性原理，重视品味、取舍与关键判断。")).toBeTruthy();
    expect(screen.queryByText("steve-jobs-perspective")).toBeNull();
  });

  it("renders enhanced metadata for custom advisors", async () => {
    render(await PersonaDetailPage({ params: Promise.resolve({ slug: "ai-growth-advisor" }) }));

    expect(screen.getByText("产品")).toBeTruthy();
    expect(screen.getByText("增长")).toBeTruthy();
    expect(screen.getByRole("heading", { level: 2, name: "可以这样开场" })).toBeTruthy();
    expect(screen.getByText("我的 AI 产品留存低，该先改哪里？")).toBeTruthy();
    expect(screen.getByRole("heading", { level: 2, name: "适合咨询" })).toBeTruthy();
    expect(screen.getByText("AI 产品增长")).toBeTruthy();
    expect(screen.getByText("用户留存")).toBeTruthy();
    expect(screen.getByRole("heading", { level: 2, name: "不适合处理" })).toBeTruthy();
    expect(screen.getByText("医疗诊断")).toBeTruthy();
  });
});
