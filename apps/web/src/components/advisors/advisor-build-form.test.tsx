// @vitest-environment jsdom

import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { AdvisorBuildForm } from "./advisor-build-form";
import { createAdvisorBuild, requestAdvisorCreateIntake } from "../../lib/api";

vi.mock("../../lib/api", () => ({
  createAdvisorBuild: vi.fn(),
  requestAdvisorCreateIntake: vi.fn(),
}));

afterEach(() => {
  cleanup();
  vi.clearAllMocks();
});

describe("AdvisorBuildForm", () => {
  it("submits with only the required advisor idea", async () => {
    const onCreated = vi.fn();
    vi.mocked(requestAdvisorCreateIntake).mockResolvedValue({
      mode: "direct_build",
      normalizedQuery: "李想",
      prefill: {
        name: "李想",
      },
    });
    vi.mocked(createAdvisorBuild).mockResolvedValue({
      id: "ab_minimal",
      status: "queued",
      slug: "li-xiang",
    });

    render(<AdvisorBuildForm onCreated={onCreated} />);

    fireEvent.change(screen.getByLabelText("想创建谁？"), {
      target: { value: "李想" },
    });
    fireEvent.click(screen.getByRole("button", { name: "开始判断并生成" }));
    fireEvent.click(await screen.findByRole("button", { name: "开始生成顾问" }));

    await waitFor(() => {
      expect(createAdvisorBuild).toHaveBeenCalledTimes(1);
    });
    expect(createAdvisorBuild).toHaveBeenCalledWith(
      expect.objectContaining({
        name: "李想",
        reference_urls: [],
        best_for: [],
        not_best_for: [],
        categories: [],
      }),
    );
    expect(onCreated).toHaveBeenCalledWith("ab_minimal");
  });

  it("passes the optional use case when provided", async () => {
    const onCreated = vi.fn();
    vi.mocked(requestAdvisorCreateIntake).mockResolvedValue({
      mode: "direct_build",
      normalizedQuery: "小红书增长顾问",
      prefill: {
        name: "小红书增长顾问",
        useCase: "帮我设计账号增长策略",
      },
    });
    vi.mocked(createAdvisorBuild).mockResolvedValue({
      id: "ab_use_case",
      status: "queued",
      slug: "growth-advisor",
    });

    render(<AdvisorBuildForm onCreated={onCreated} />);

    fireEvent.change(screen.getByLabelText("想创建谁？"), {
      target: { value: "小红书增长顾问" },
    });
    fireEvent.change(screen.getByLabelText("希望 TA 主要帮你做什么？"), {
      target: { value: "帮我设计账号增长策略" },
    });
    fireEvent.click(screen.getByRole("button", { name: "开始判断并生成" }));
    fireEvent.click(await screen.findByRole("button", { name: "开始生成顾问" }));

    await waitFor(() => {
      expect(createAdvisorBuild).toHaveBeenCalledWith(
        expect.objectContaining({
          name: "小红书增长顾问",
          use_case: "帮我设计账号增长策略",
        }),
      );
    });
  });

  it("keeps advanced fields hidden until the user expands them", async () => {
    const onCreated = vi.fn();
    vi.mocked(requestAdvisorCreateIntake).mockResolvedValue({
      mode: "direct_build",
      normalizedQuery: "AI 产品增长顾问",
      prefill: {
        name: "AI 产品增长顾问",
        focus: "AI 产品增长和留存优化",
      },
    });
    vi.mocked(createAdvisorBuild).mockResolvedValue({
      id: "ab_advanced",
      status: "queued",
      slug: "advanced-advisor",
    });

    render(<AdvisorBuildForm onCreated={onCreated} />);

    expect(screen.queryByLabelText("聚焦方向")).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "展开补充资料和高级设置" }));

    fireEvent.change(screen.getByLabelText("想创建谁？"), {
      target: { value: "AI 产品增长顾问" },
    });
    fireEvent.change(screen.getByLabelText("聚焦方向"), {
      target: { value: "AI 产品增长和留存优化" },
    });
    fireEvent.change(screen.getByLabelText("适合咨询的问题"), {
      target: { value: "产品增长、留存优化" },
    });
    fireEvent.change(screen.getByLabelText("不适合处理的问题"), {
      target: { value: "医疗诊断" },
    });
    fireEvent.change(screen.getByLabelText("分类或标签"), {
      target: { value: "产品，增长" },
    });
    fireEvent.change(screen.getByLabelText("参考链接"), {
      target: { value: "https://example.com/article" },
    });
    fireEvent.change(screen.getByLabelText("补充说明"), {
      target: { value: "回答要具体，避免泛泛而谈。" },
    });
    fireEvent.click(screen.getByRole("button", { name: "开始判断并生成" }));
    fireEvent.click(await screen.findByRole("button", { name: "开始生成顾问" }));

    await waitFor(() => {
      expect(createAdvisorBuild).toHaveBeenCalledWith(
        expect.objectContaining({
          name: "AI 产品增长顾问",
          focus: "AI 产品增长和留存优化",
          notes: "回答要具体，避免泛泛而谈。",
          reference_urls: ["https://example.com/article"],
          best_for: ["产品增长", "留存优化"],
          not_best_for: ["医疗诊断"],
          categories: ["产品", "增长"],
        }),
      );
    });
  });

  it("asks for an advisor idea before submitting", () => {
    render(<AdvisorBuildForm onCreated={vi.fn()} />);

    fireEvent.click(screen.getByRole("button", { name: "开始判断并生成" }));

    expect(screen.getByRole("alert").textContent).toContain(
      "先输入你想创建的人物、主题或顾问能力。",
    );
    expect(createAdvisorBuild).not.toHaveBeenCalled();
  });

  it("shows candidate cards and creates from the selected direction", async () => {
    vi.mocked(requestAdvisorCreateIntake).mockResolvedValue({
      mode: "candidate_choice",
      normalizedNeed: "用户需要投资判断顾问方向。",
      candidates: [
        {
          key: "investment-decision",
          name: "投资决策复盘顾问",
          candidateType: "advisor_direction",
          coreLens: "把投资问题拆成假设、赔率、风险暴露和认知偏差。",
          whyFit: "更像是在找一种判断框架。",
          limitations: "不提供实时荐股。",
          prefill: {
            name: "投资决策复盘顾问",
            focus: "投资判断与风险复盘",
            useCase: "帮助用户复盘投资选择、识别假设和风险",
            categories: ["投资", "决策"],
            bestFor: ["投资复盘"],
            notBestFor: ["实时荐股"],
            notes: "强调赔率与风险暴露。",
          },
        },
      ],
    });
    vi.mocked(createAdvisorBuild).mockResolvedValue({
      id: "ab_intake",
      status: "queued",
      slug: "investment-decision",
    });

    render(<AdvisorBuildForm onCreated={vi.fn()} />);
    fireEvent.change(screen.getByLabelText("想创建谁？"), {
      target: { value: "我想找一个更会做投资判断的人" },
    });
    fireEvent.click(screen.getByRole("button", { name: "开始判断并生成" }));

    await screen.findByRole("button", { name: "按这个方向创建" });
    fireEvent.click(screen.getByRole("button", { name: "按这个方向创建" }));
    fireEvent.click(await screen.findByRole("button", { name: "开始生成顾问" }));

    await waitFor(() => {
      expect(createAdvisorBuild).toHaveBeenCalledWith(
        expect.objectContaining({
          name: "投资决策复盘顾问",
          focus: "投资判断与风险复盘",
        }),
      );
    });
  });
});
