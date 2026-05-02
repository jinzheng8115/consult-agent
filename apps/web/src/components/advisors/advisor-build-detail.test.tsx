// @vitest-environment jsdom

import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { AdvisorBuildDetail } from "./advisor-build-detail";
import { getAdvisorBuild } from "../../lib/api";
import type { AdvisorBuildStatus } from "../../lib/api";

vi.mock("../../lib/api", () => ({
  getAdvisorBuild: vi.fn(),
  publishAdvisorBuild: vi.fn(),
}));

afterEach(() => {
  cleanup();
  vi.clearAllMocks();
});

describe("AdvisorBuildDetail", () => {
  it("renders enhanced advisor profile metadata and quality warnings", async () => {
    const build: AdvisorBuildStatus = {
      id: "ab_123",
      status: "needs_review",
      name: "AI 产品增长顾问",
      slug: "ai-product-growth",
      current_step: "ready_for_review",
      error: null,
      artifact_preview: "# AI 产品增长顾问",
      profile_preview: {
        routerSummary: "帮助用户拆解 AI 产品增长和原型验证。",
        expertise: ["AI 产品", "增长实验"],
        exampleQuestions: ["第一版 MVP 应该验证什么？"],
        categories: ["产品", "增长"],
        bestFor: ["产品战略取舍", "增长实验设计"],
        notBestFor: ["医疗诊断", "法律结论"],
        routingKeywords: ["MVP", "增长", "AI 产品"],
        conversationStarters: ["你现在最想验证哪个用户场景？"],
        qualityWarnings: ["参考资料较少，建议补充一手来源。"],
      },
      sources: [],
      validation: {
        ok: true,
        errors: [],
        warnings: ["参考资料较少，建议补充一手来源。", "画像边界还可以更具体。"],
      },
      events: [
        {
          at: "2026-05-02T08:00:00Z",
          step: "ready_for_review",
          message: "已生成顾问预览。",
        },
      ],
    };
    vi.mocked(getAdvisorBuild).mockResolvedValue(build);

    render(<AdvisorBuildDetail buildId="ab_123" />);

    expect(await screen.findByText("产品")).toBeTruthy();
    expect(screen.getAllByText("增长").length).toBeGreaterThan(0);
    expect(screen.getByText("产品战略取舍")).toBeTruthy();
    expect(screen.getByText("增长实验设计")).toBeTruthy();
    expect(screen.getByText("医疗诊断")).toBeTruthy();
    expect(screen.getByText("法律结论")).toBeTruthy();
    expect(screen.getByText("MVP")).toBeTruthy();
    expect(screen.getByText("你现在最想验证哪个用户场景？")).toBeTruthy();

    const warningPanel = screen.getByText("质量提醒").closest("div");
    expect(warningPanel).not.toBeNull();
    expect(
      within(warningPanel as HTMLElement).getByText("参考资料较少，建议补充一手来源。"),
    ).toBeTruthy();
    expect(
      within(warningPanel as HTMLElement).getByText("画像边界还可以更具体。"),
    ).toBeTruthy();
    expect(
      screen.getAllByText("参考资料较少，建议补充一手来源。"),
    ).toHaveLength(1);
  });
});
