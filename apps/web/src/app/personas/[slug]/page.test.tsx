// @vitest-environment jsdom
import React from "react";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

const refreshMock = vi.fn();

vi.mock("next/navigation", () => ({
  useRouter: () => ({
    refresh: refreshMock,
  }),
}));

vi.mock("../../../lib/api", () => ({
  getPersonaBySlug: vi.fn(async (slug: string) => {
    if (slug === "ai-growth-advisor") {
      return {
        name: "AI 增长顾问",
        slug: "ai-growth-advisor",
        summary: "帮你拆解 AI 产品增长、留存和转化问题。",
        skill_name: "ai-growth-advisor",
        source_path: "examples/custom/ai-growth-advisor-perspective/SKILL.md",
        editable: true,
        profile: {
          categories: ["产品", "增长"],
          bestFor: ["AI 产品增长", "用户留存"],
          notBestFor: ["医疗诊断"],
          conversationStarters: ["我的 AI 产品留存低，该先改哪里？"],
          notes: "优先关注留存与转化链路。",
        },
      };
    }

    if (slug === "archived-advisor") {
      return {
        name: "已归档顾问",
        slug: "archived-advisor",
        summary: "这是一位已经归档的顾问。",
        skill_name: "archived-advisor",
        source_path: "examples/custom/archived-advisor-perspective/SKILL.md",
        editable: true,
        profile: {
          lifecycleState: "archived",
          archivedAt: "2026-05-02T10:00:00Z",
        },
      };
    }

    return {
      name: "Steve Jobs",
      slug: "steve-jobs",
      summary: "更适合陪你打磨产品判断、品味取舍与关键战略选择。",
      skill_name: "steve-jobs-perspective",
      source_path: "examples/steve-jobs-perspective/SKILL.md",
      editable: false,
      profile: null,
    };
  }),
  updatePersona: vi.fn(async (slug: string, payload: Record<string, unknown>) => ({
    name: payload.name ?? "Steve Jobs",
    slug,
    summary: payload.summary ?? "更适合陪你打磨产品判断、品味取舍与关键战略选择。",
    skill_name: "steve-jobs-perspective",
    source_path: "examples/custom/ai-growth-advisor-perspective/SKILL.md",
    editable: true,
    profile: {
      categories: payload.categories ?? ["产品"],
      bestFor: payload.bestFor ?? ["AI 产品增长"],
      notBestFor: payload.notBestFor ?? ["医疗诊断"],
      notes: payload.notes ?? "优先关注留存与转化链路。",
    },
  })),
  rebuildPersona: vi.fn(async () => ({
    id: "ab_rebuild_123",
    status: "queued",
    slug: "steve-jobs-rebuild",
  })),
  archivePersona: vi.fn(async (slug: string) => ({
    name: "Steve Jobs",
    slug,
    summary: "更适合陪你打磨产品判断、品味取舍与关键战略选择。",
    skill_name: "steve-jobs-perspective",
    source_path: "examples/custom/ai-growth-advisor-perspective/SKILL.md",
    editable: true,
    profile: {
      lifecycleState: "archived",
      archivedAt: "2026-05-02T10:00:00Z",
    },
  })),
}));

import PersonaDetailPage from "./page";
import { updatePersona } from "../../../lib/api";

afterEach(() => {
  cleanup();
  vi.clearAllMocks();
  refreshMock.mockReset();
});

describe("PersonaDetailPage", () => {
  it("renders persona detail fallback data", async () => {
    render(await PersonaDetailPage({ params: Promise.resolve({ slug: "steve-jobs" }) }));

    expect(screen.getByRole("link", { name: "返回顾问列表" }).getAttribute("href")).toBe(
      "/advisors",
    );
    expect(screen.getByRole("link", { name: "返回首页" }).getAttribute("href")).toBe("/");
    expect(
      screen.getByRole("heading", { level: 1, name: "这位顾问是史蒂夫·乔布斯 (Steve Jobs)" }),
    ).toBeTruthy();
    expect(screen.getByRole("link", { name: "现在就和 TA 聊" }).getAttribute("href")).toBe(
      "/chat?persona=steve-jobs&source=persona-detail",
    );
    expect(
      screen.getByRole("link", { name: "加入多顾问一起看看" }).getAttribute("href"),
    ).toBe("/compare?mode=multi&personas=steve-jobs");
    expect(screen.getByText("适合这样开场")).toBeTruthy();
    expect(screen.getByRole("heading", { level: 2, name: "回答风格" })).toBeTruthy();
    expect(screen.getByText("更偏第一性原理，重视品味、取舍与关键判断。")).toBeTruthy();
    expect(screen.queryByText("steve-jobs-perspective")).toBeNull();
    expect(screen.getByText("这位顾问属于系统内置顾问，目前支持查看和对话，不支持在这里直接编辑、重建或删除。")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "快速编辑" })).toBeNull();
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

  it("renders quick edit, rebuild, and delete actions on editable persona detail", async () => {
    render(await PersonaDetailPage({ params: Promise.resolve({ slug: "ai-growth-advisor" }) }));

    expect(screen.getByRole("button", { name: "快速编辑" })).toBeTruthy();
    expect(screen.getByRole("button", { name: "重新调研并重建" })).toBeTruthy();
    expect(screen.getByRole("button", { name: "删除顾问" })).toBeTruthy();
  });

  it("supports quick editing the advisor summary from persona detail", async () => {
    render(await PersonaDetailPage({ params: Promise.resolve({ slug: "ai-growth-advisor" }) }));

    fireEvent.click(screen.getByRole("button", { name: "快速编辑" }));
    fireEvent.change(screen.getByLabelText("顾问简介"), {
      target: { value: "更聚焦产品判断和发布节奏。" },
    });
    fireEvent.change(screen.getByLabelText("适合咨询"), {
      target: { value: "AI 产品增长\n增长实验设计" },
    });
    fireEvent.change(screen.getByLabelText("不适合处理"), {
      target: { value: "医疗诊断\n法律意见" },
    });
    fireEvent.change(screen.getByLabelText("补充备注"), {
      target: { value: "优先保留长期主义和实验迭代风格。" },
    });
    fireEvent.click(screen.getByRole("button", { name: "保存更新" }));

    await waitFor(() => {
      expect(updatePersona).toHaveBeenCalledWith("ai-growth-advisor", {
        name: "AI 增长顾问",
        summary: "更聚焦产品判断和发布节奏。",
        categories: ["产品", "增长"],
        bestFor: ["AI 产品增长", "增长实验设计"],
        notBestFor: ["医疗诊断", "法律意见"],
        notes: "优先保留长期主义和实验迭代风格。",
      });
    });
  });

  it("resets drafts after canceling quick edit", async () => {
    render(await PersonaDetailPage({ params: Promise.resolve({ slug: "ai-growth-advisor" }) }));

    fireEvent.click(screen.getByRole("button", { name: "快速编辑" }));
    fireEvent.change(screen.getByLabelText("顾问简介"), {
      target: { value: "这段草稿不应该被保留。" },
    });
    fireEvent.click(screen.getByRole("button", { name: "取消" }));
    fireEvent.click(screen.getByRole("button", { name: "快速编辑" }));

    expect((screen.getByLabelText("顾问简介") as HTMLTextAreaElement).value).toBe(
      "帮你拆解 AI 产品增长、留存和转化问题。",
    );
  });

  it("requires confirmation before archiving the advisor", async () => {
    const { archivePersona } = await import("../../../lib/api");

    render(await PersonaDetailPage({ params: Promise.resolve({ slug: "ai-growth-advisor" }) }));

    fireEvent.click(screen.getByRole("button", { name: "删除顾问" }));
    expect(screen.getByText("确认归档后，这位顾问会从顾问列表中移除。")).toBeTruthy();
    expect(archivePersona).not.toHaveBeenCalled();

    fireEvent.click(screen.getByRole("button", { name: "确认删除" }));
    await waitFor(() => {
      expect(archivePersona).toHaveBeenCalledWith("ai-growth-advisor");
    });
  });

  it("hides new conversation actions for archived advisors", async () => {
    render(await PersonaDetailPage({ params: Promise.resolve({ slug: "archived-advisor" }) }));

    expect(screen.getByText("这位顾问已归档")).toBeTruthy();
    expect(screen.queryByRole("link", { name: "现在就和 TA 聊" })).toBeNull();
    expect(screen.queryByRole("link", { name: "加入多顾问一起看看" })).toBeNull();
    expect(screen.getByRole("link", { name: "回到顾问列表" }).getAttribute("href")).toBe(
      "/advisors",
    );
    expect(screen.getByRole("link", { name: "查看历史记录" }).getAttribute("href")).toBe(
      "/history",
    );
  });
});
