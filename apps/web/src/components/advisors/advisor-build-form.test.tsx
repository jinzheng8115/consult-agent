// @vitest-environment jsdom

import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { AdvisorBuildForm } from "./advisor-build-form";
import { createAdvisorBuild } from "../../lib/api";

vi.mock("../../lib/api", () => ({
  createAdvisorBuild: vi.fn(),
}));

afterEach(() => {
  cleanup();
  vi.clearAllMocks();
});

describe("AdvisorBuildForm", () => {
  it("submits with only the required advisor idea", async () => {
    const onCreated = vi.fn();
    vi.mocked(createAdvisorBuild).mockResolvedValue({
      id: "ab_minimal",
      status: "queued",
      slug: "li-xiang",
    });

    render(<AdvisorBuildForm onCreated={onCreated} />);

    fireEvent.change(screen.getByLabelText("想创建谁？"), {
      target: { value: "李想" },
    });
    fireEvent.click(screen.getByRole("button", { name: "开始生成顾问" }));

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
    fireEvent.click(screen.getByRole("button", { name: "开始生成顾问" }));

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
    fireEvent.click(screen.getByRole("button", { name: "开始生成顾问" }));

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

    fireEvent.click(screen.getByRole("button", { name: "开始生成顾问" }));

    expect(screen.getByRole("alert").textContent).toContain(
      "先输入你想创建的人物、主题或顾问能力。",
    );
    expect(createAdvisorBuild).not.toHaveBeenCalled();
  });
});
