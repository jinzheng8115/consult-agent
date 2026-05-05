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
  it("does not render research or draft summary before a draft exists", async () => {
    const build: AdvisorBuildStatus = {
      id: "ab_queued",
      status: "queued",
      name: "新顾问草稿",
      slug: "new-advisor",
      current_step: "queued",
      error: null,
      artifact_preview: null,
      profile_preview: null,
      research_preview: null,
      sources: [],
      validation: null,
      events: [
        {
          at: "2026-05-02T08:00:00Z",
          step: "queued",
          message: "顾问创建任务已建立。",
        },
      ],
    };
    vi.mocked(getAdvisorBuild).mockResolvedValue(build);

    render(<AdvisorBuildDetail buildId="ab_queued" />);

    expect(await screen.findByText("新顾问草稿")).toBeTruthy();
    expect(screen.queryByText("研究质量")).toBeNull();
    expect(screen.queryByText("当前草稿状态")).toBeNull();
    expect(screen.queryByText("调研摘要")).toBeNull();
    expect(screen.queryByText("提炼摘要")).toBeNull();
  });

  it("shows research visibility without draft-state copy when research exists before draft generation", async () => {
    const build: AdvisorBuildStatus = {
      id: "ab_research",
      status: "running",
      name: "研究中顾问",
      slug: "researching-advisor",
      current_step: "source_collect",
      error: null,
      artifact_preview: null,
      profile_preview: null,
      research_preview: {
        mode: "public_figure",
        qualityTier: "medium",
        sourceCount: 3,
        artifacts: ["research-summary.md", "research-signals.json"],
      },
      sources: [],
      validation: null,
      events: [
        {
          at: "2026-05-02T08:05:00Z",
          step: "source_collect",
          message: "已完成研究线索整理。",
        },
      ],
    };
    vi.mocked(getAdvisorBuild).mockResolvedValue(build);

    render(<AdvisorBuildDetail buildId="ab_research" />);

    expect(await screen.findByText("研究质量")).toBeTruthy();
    expect(screen.getByText("中等研究")).toBeTruthy();
    expect(screen.getAllByText("3 个来源").length).toBeGreaterThan(0);
    expect(screen.queryByText("当前草稿状态")).toBeNull();
    expect(screen.queryByText("公开人物增强草稿")).toBeNull();
    expect(screen.queryByText("研究计划")).toBeNull();
    expect(screen.queryByText("质量评分")).toBeNull();
  });

  it("renders enhanced advisor profile metadata, research quality, and draft state", async () => {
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
      research_preview: {
        mode: "public_figure",
        qualityTier: "medium",
        sourceCount: 4,
        artifacts: ["research-summary.md", "research-signals.json"],
      },
      darwin_preview: {
        enabled: true,
        threshold: 78,
        provider: "openai",
        attempted: true,
        applied: true,
        reason: "score_improved",
        before: {
          mode: "darwin_lite_static",
          overallScore: 61,
          weakestDimensions: [
            {
              key: "workflow",
              label: "工作流清晰度",
              rawScore: 4,
              suggestion: "把回答路径拆成更稳定的 Step 结构。",
            },
            {
              key: "grounding",
              label: "人物还原与落地感",
              rawScore: 5,
              suggestion: "增强人物语气、信念、方法论和真实使用场景，减少模板味。",
            },
          ],
        },
        after: {
          overallScore: 86,
          dimensions: [
            {
              key: "workflow",
              label: "工作流清晰度",
              rawScore: 8,
              weightedScore: 12,
            },
          ],
        },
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
          step: "synthesize_skill_fallback",
          message: "模型生成顾问内容超时或暂时不可用，已改用基础模板生成草稿。",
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

    const warningPanel = screen.getByText("发布前确认").closest("article");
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
    expect(screen.getByText("研究质量")).toBeTruthy();
    expect(screen.getByText("中等研究")).toBeTruthy();
    expect(screen.getAllByText("4 个来源").length).toBeGreaterThan(0);
    expect(screen.getByText("Skill 优化评分")).toBeTruthy();
    expect(screen.getByText("当前 86/100")).toBeTruthy();
    expect(screen.getAllByText("原稿 61/100").length).toBeGreaterThan(0);
    expect(screen.getAllByText("已应用优化").length).toBeGreaterThan(0);
    expect(screen.getAllByText("工作流清晰度").length).toBeGreaterThan(0);
    expect(screen.getByText("当前草稿状态")).toBeTruthy();
    expect(
      screen.getByText("这是一个基础模板兜底草稿，建议发布前补充资料并复核画像边界。"),
    ).toBeTruthy();
    expect(screen.getByText("基础模板兜底")).toBeTruthy();
  });

  it("shows research plan slots and score summary", async () => {
    const build: AdvisorBuildStatus = {
      id: "ab_plan_score",
      status: "needs_review",
      name: "段永平顾问草稿",
      slug: "duan-yongping-advisor",
      current_step: "ready_for_review",
      error: null,
      artifact_preview: "# 段永平顾问草稿",
      profile_preview: {
        routerSummary: "从企业经营与投资判断切入。",
      },
      research_preview: {
        mode: "public_figure",
        qualityTier: "weak",
        sourceCount: 3,
        artifacts: ["research-plan.json", "research-score.json"],
        plan: {
          advisorType: "public_figure",
          slots: ["identity", "signature_beliefs", "tone"],
          publicWebEnabled: true,
        },
        score: {
          overallTier: "strong",
          coverageScore: 0.9,
          sourceQualityScore: 0.8,
          consistencyScore: 0.85,
          specificityScore: 0.88,
          hallucinationRisk: 0.2,
          warnings: ["需要补充一手来源做交叉验证。"],
        },
      },
      sources: [
        {
          url: "https://example.com/duan",
          title: "段永平公开访谈",
          summary: "覆盖其经营原则与投资判断。",
          status: "ok",
        },
      ],
      validation: {
        ok: true,
        errors: [],
        warnings: [],
      },
      events: [],
    };
    vi.mocked(getAdvisorBuild).mockResolvedValue(build);

    render(<AdvisorBuildDetail buildId="ab_plan_score" />);

    expect(await screen.findByText("研究计划")).toBeTruthy();
    expect(screen.getAllByText("公开人物增强").length).toBeGreaterThan(0);
    expect(screen.getByText("身份背景 · identity")).toBeTruthy();
    expect(screen.getByText("核心信念 · signature_beliefs")).toBeTruthy();
    expect(screen.getByText("表达风格 · tone")).toBeTruthy();
    expect(screen.getAllByText("高质量研究").length).toBeGreaterThan(0);
    expect(screen.queryByText("基础研究")).toBeNull();
    expect(screen.getByText("质量评分")).toBeTruthy();
    expect(screen.getByText("strong")).toBeTruthy();
    expect(screen.getByText("90%")).toBeTruthy();
    expect(screen.getByText("80%")).toBeTruthy();
    expect(screen.getByText("85%")).toBeTruthy();
    expect(screen.getByText("88%")).toBeTruthy();
    expect(screen.getByText("20%")).toBeTruthy();
    expect(screen.getByText("需要补充一手来源做交叉验证。")).toBeTruthy();
    expect(screen.getByText("本轮研究共整理 3 个来源，下面展示当前已读取的摘要。")).toBeTruthy();
  });

  it("renders slot summary and distillation summary sections", async () => {
    const build: AdvisorBuildStatus = {
      id: "ab_demo",
      status: "needs_review",
      name: "段永平顾问草稿",
      slug: "duan-yong-ping-advisor",
      current_step: "ready_for_review",
      error: null,
      artifact_preview: "# 段永平顾问草稿",
      profile_preview: {
        routerSummary: "从长期主义和企业经营判断切入。",
      },
      slot_summary: {
        completedSlots: ["writings", "decisions"],
        degradedSlots: ["external_views"],
        items: [
          {
            key: "writings",
            status: "ok",
            sourceCount: 3,
            highlights: ["长期主义", "能力圈"],
          },
          {
            key: "external_views",
            status: "degraded",
            sourceCount: 1,
            highlights: ["外部评价仍需补充交叉验证"],
          },
        ],
      },
      distillation_summary: {
        coreMentalModels: ["长期主义", "能力圈"],
        decisionHeuristics: ["先看长期回报"],
        voiceProfile: ["克制", "直接"],
        boundaryNotes: ["不替代医疗诊断"],
      },
      research_preview: {
        mode: "public_figure",
        qualityTier: "medium",
        sourceCount: 4,
        artifacts: ["slot-summary.json", "distillation-summary.json"],
      },
      sources: [],
      validation: {
        ok: true,
        errors: [],
        warnings: [],
      },
      events: [],
    };
    vi.mocked(getAdvisorBuild).mockResolvedValue(build);

    render(<AdvisorBuildDetail buildId="ab_demo" />);

    expect(await screen.findByText("调研摘要")).toBeTruthy();
    expect(screen.getByText("已完成 2 个维度，另有 1 个维度降级或缺失。")).toBeTruthy();
    expect(screen.getByText("公开表达 · writings")).toBeTruthy();
    expect(screen.getByText("降级")).toBeTruthy();
    expect(screen.getByText("3 个来源")).toBeTruthy();
    expect(screen.getByText("长期主义；能力圈")).toBeTruthy();

    expect(screen.getByText("提炼摘要")).toBeTruthy();
    expect(screen.getByText("核心心智模型")).toBeTruthy();
    expect(screen.getAllByText("长期主义").length).toBeGreaterThan(0);
    expect(screen.getByText("先看长期回报")).toBeTruthy();
    expect(screen.getByText("克制")).toBeTruthy();
    expect(screen.getByText("不替代医疗诊断")).toBeTruthy();
  });
});
