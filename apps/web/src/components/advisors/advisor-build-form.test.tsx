// @vitest-environment jsdom

import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { AdvisorBuildForm } from "./advisor-build-form";
import {
  createAdvisorBuild,
  requestAdvisorCreateIntake,
  uploadAdvisorSource,
} from "../../lib/api";

vi.mock("../../lib/api", () => ({
  createAdvisorBuild: vi.fn(),
  requestAdvisorCreateIntake: vi.fn(),
  uploadAdvisorSource: vi.fn(),
}));

afterEach(() => {
  cleanup();
  vi.resetAllMocks();
});

const promptLabel = {
  persona: "想创建哪位人物顾问？",
  direction: "你想创建什么方向顾问？",
} as const;

const useCaseLabel = {
  persona: "你最希望 TA 帮你处理什么场景？",
  direction: "这个顾问最常出现在哪些场景？",
} as const;

function choosePersonaType() {
  fireEvent.click(screen.getByRole("button", { name: "创建人物顾问" }));
}

function chooseDirectionType() {
  fireEvent.click(screen.getByRole("button", { name: "创建方向顾问" }));
}

describe("AdvisorBuildForm", () => {
  it("does not render intake source pills on the create page", () => {
    render(<AdvisorBuildForm onCreated={vi.fn()} />);

    expect(screen.queryByText("Tavily")).toBeNull();
    expect(screen.queryByText("DuckDuckGo")).toBeNull();
    expect(screen.queryByText("可选 SearXNG")).toBeNull();
  });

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

    choosePersonaType();
    fireEvent.change(screen.getByLabelText(promptLabel.persona), {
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

    choosePersonaType();
    fireEvent.change(screen.getByLabelText(promptLabel.persona), {
      target: { value: "小红书增长顾问" },
    });
    fireEvent.change(screen.getByLabelText(useCaseLabel.persona), {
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

  it("uploads source files and passes source ids and texts into build creation", async () => {
    const file = new File(["段永平访谈"], "duan.txt", { type: "text/plain" });
    vi.mocked(requestAdvisorCreateIntake).mockResolvedValue({
      mode: "direct_build",
      normalizedQuery: "段永平",
      prefill: {
        name: "段永平",
      },
    });
    vi.mocked(uploadAdvisorSource).mockResolvedValue({
      items: [
        {
          sourceId: "src_demo_1",
          kind: "uploaded_file",
          title: "duan.txt",
        },
      ],
    });
    vi.mocked(createAdvisorBuild).mockResolvedValue({
      id: "ab_sources",
      status: "queued",
      slug: "duan-yongping",
    });

    render(<AdvisorBuildForm onCreated={vi.fn()} />);

    choosePersonaType();
    fireEvent.click(screen.getByRole("button", { name: "展开补充资料和高级设置" }));
    fireEvent.change(screen.getByLabelText(promptLabel.persona), {
      target: { value: "段永平" },
    });
    fireEvent.change(screen.getByLabelText("补充资料文本"), {
      target: { value: "这是一段手工整理摘要。\n\n这是另一段访谈摘录。" },
    });
    fireEvent.change(screen.getByLabelText("上传资料文件"), {
      target: { files: [file] },
    });

    fireEvent.click(screen.getByRole("button", { name: "开始判断并生成" }));
    await screen.findByRole("button", { name: "开始生成顾问" });
    fireEvent.click(screen.getByRole("button", { name: "开始生成顾问" }));

    await waitFor(() => {
      expect(uploadAdvisorSource).toHaveBeenCalledWith(file);
    });
    expect(createAdvisorBuild).toHaveBeenCalledWith(
      expect.objectContaining({
        name: "段永平",
        source_ids: ["src_demo_1"],
        source_texts: ["这是一段手工整理摘要。", "这是另一段访谈摘录。"],
      }),
    );
    expect(screen.getByText("已选择 1 个文件：duan.txt")).toBeTruthy();
  });

  it("sends direction intake for a vague need input", async () => {
    vi.mocked(requestAdvisorCreateIntake).mockResolvedValue({
      mode: "candidate_choice",
      normalizedNeed: "用户需要投资判断顾问方向。",
      candidates: [
        {
          key: "investment-decision",
          name: "投资决策复盘顾问",
          candidateType: "advisor_direction",
          candidateRank: "primary",
          generationSource: "llm",
          coreLens: "把投资问题拆成假设、赔率、风险暴露和认知偏差。",
          whyFit: "更像是在找一种判断框架。",
          limitations: "不提供实时荐股。",
          prefill: {
            name: "投资决策复盘顾问",
          },
        },
      ],
    });

    render(<AdvisorBuildForm onCreated={vi.fn()} />);

    chooseDirectionType();
    fireEvent.change(screen.getByLabelText(promptLabel.direction), {
      target: { value: "我想找一个更会做投资判断的人" },
    });
    fireEvent.click(screen.getByRole("button", { name: "开始判断并生成" }));

    await screen.findByRole("button", { name: "按此方向创建" });
    expect(requestAdvisorCreateIntake).toHaveBeenCalledWith({
      query: "我想找一个更会做投资判断的人",
      creationType: "direction",
      useCase: undefined,
      notes: undefined,
    });
  });

  it("sends direction intake for the spec's corrective advisor request", async () => {
    vi.mocked(requestAdvisorCreateIntake).mockResolvedValue({
      mode: "candidate_choice",
      normalizedNeed: "用户需要一个纠偏型加密投资顾问方向。",
      candidates: [
        {
          key: "crypto-discipline",
          name: "加密投资纪律纠偏顾问",
          candidateType: "advisor_direction",
          candidateRank: "primary",
          generationSource: "llm",
          coreLens: "把交易冲动拆成纪律、节奏和风险暴露。",
          whyFit: "更像是在寻找纠偏式顾问能力。",
          limitations: "不提供实时喊单。",
          prefill: {
            name: "加密投资纪律纠偏顾问",
          },
        },
      ],
    });

    render(<AdvisorBuildForm onCreated={vi.fn()} />);

    chooseDirectionType();
    fireEvent.change(screen.getByLabelText(promptLabel.direction), {
      target: { value: "我总是在加密货币里追涨杀跌，想做一个顾问帮我纠偏" },
    });
    fireEvent.click(screen.getByRole("button", { name: "开始判断并生成" }));

    await screen.findByRole("button", { name: "按此方向创建" });
    expect(requestAdvisorCreateIntake).toHaveBeenCalledWith({
      query: "我总是在加密货币里追涨杀跌，想做一个顾问帮我纠偏",
      creationType: "direction",
      useCase: undefined,
      notes: undefined,
    });
  });

  it("sends persona intake for an explicit persona-like input", async () => {
    vi.mocked(requestAdvisorCreateIntake).mockResolvedValue({
      mode: "direct_build",
      normalizedQuery: "Jeff Cavaliere（健身博主）",
      prefill: {
        name: "Jeff Cavaliere",
      },
    });

    render(<AdvisorBuildForm onCreated={vi.fn()} />);

    choosePersonaType();
    fireEvent.change(screen.getByLabelText(promptLabel.persona), {
      target: { value: "Jeff Cavaliere（健身博主）" },
    });
    fireEvent.click(screen.getByRole("button", { name: "开始判断并生成" }));

    await screen.findByRole("button", { name: "开始生成顾问" });
    expect(requestAdvisorCreateIntake).toHaveBeenCalledWith({
      query: "Jeff Cavaliere（健身博主）",
      creationType: "persona",
      useCase: undefined,
      notes: undefined,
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
    choosePersonaType();
    fireEvent.click(screen.getByRole("button", { name: "展开补充资料和高级设置" }));

    fireEvent.change(screen.getByLabelText(promptLabel.persona), {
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

  it("preserves advanced draft fields when direct-build prefill returns empty arrays", async () => {
    vi.mocked(requestAdvisorCreateIntake).mockResolvedValue({
      mode: "direct_build",
      normalizedQuery: "AI 产品增长顾问",
      prefill: {
        name: "AI 产品增长顾问",
        focus: "AI 产品增长和留存优化",
        categories: [],
        bestFor: [],
        notBestFor: [],
        notes: "",
      },
    });
    vi.mocked(createAdvisorBuild).mockResolvedValue({
      id: "ab_preserved",
      status: "queued",
      slug: "ai-growth-advisor",
    });

    render(<AdvisorBuildForm onCreated={vi.fn()} />);

    choosePersonaType();
    fireEvent.click(screen.getByRole("button", { name: "展开补充资料和高级设置" }));
    fireEvent.change(screen.getByLabelText(promptLabel.persona), {
      target: { value: "AI 产品增长顾问" },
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
    fireEvent.change(screen.getByLabelText("补充说明"), {
      target: { value: "回答要具体，避免泛泛而谈。" },
    });

    fireEvent.click(screen.getByRole("button", { name: "开始判断并生成" }));
    await screen.findByRole("button", { name: "开始生成顾问" });

    expect(screen.getByLabelText("适合咨询的问题")).toHaveProperty(
      "value",
      "产品增长、留存优化",
    );
    expect(screen.getByLabelText("不适合处理的问题")).toHaveProperty("value", "医疗诊断");
    expect(screen.getByLabelText("分类或标签")).toHaveProperty("value", "产品，增长");
    expect(screen.getByLabelText("补充说明")).toHaveProperty(
      "value",
      "回答要具体，避免泛泛而谈。",
    );

    fireEvent.click(screen.getByRole("button", { name: "开始生成顾问" }));

    await waitFor(() => {
      expect(createAdvisorBuild).toHaveBeenCalledWith(
        expect.objectContaining({
          best_for: ["产品增长", "留存优化"],
          not_best_for: ["医疗诊断"],
          categories: ["产品", "增长"],
          notes: "回答要具体，避免泛泛而谈。",
        }),
      );
    });
  });

  it("asks for an advisor idea before submitting", () => {
    render(<AdvisorBuildForm onCreated={vi.fn()} />);

    fireEvent.click(screen.getByRole("button", { name: "开始判断并生成" }));

    expect(screen.getByRole("alert").textContent).toContain("先选择你要创建的人物顾问或方向顾问。");
    expect(createAdvisorBuild).not.toHaveBeenCalled();
  });

  it("disables all editable inputs while intake is analyzing", async () => {
    let resolveIntake: ((value: Awaited<ReturnType<typeof requestAdvisorCreateIntake>>) => void) |
      undefined;
    vi.mocked(requestAdvisorCreateIntake).mockImplementation(
      () =>
        new Promise((resolve) => {
          resolveIntake = resolve;
        }),
    );

    render(<AdvisorBuildForm onCreated={vi.fn()} />);

    choosePersonaType();
    fireEvent.click(screen.getByRole("button", { name: "展开补充资料和高级设置" }));
    fireEvent.change(screen.getByLabelText(promptLabel.persona), {
      target: { value: "李想" },
    });
    fireEvent.change(screen.getByLabelText(useCaseLabel.persona), {
      target: { value: "帮我判断产品方向" },
    });
    fireEvent.change(screen.getByLabelText("聚焦方向"), {
      target: { value: "长期主义" },
    });
    fireEvent.change(screen.getByLabelText("适合咨询的问题"), {
      target: { value: "产品方向" },
    });
    fireEvent.change(screen.getByLabelText("不适合处理的问题"), {
      target: { value: "医疗诊断" },
    });
    fireEvent.change(screen.getByLabelText("分类或标签"), {
      target: { value: "产品，创业" },
    });
    fireEvent.change(screen.getByLabelText("补充说明"), {
      target: { value: "强调长期价值。" },
    });
    fireEvent.click(screen.getByRole("button", { name: "开始判断并生成" }));

    expect(screen.getByLabelText(promptLabel.persona)).toHaveProperty("disabled", true);
    expect(screen.getByLabelText(useCaseLabel.persona)).toHaveProperty(
      "disabled",
      true,
    );
    expect(screen.getByLabelText("聚焦方向")).toHaveProperty("disabled", true);
    expect(screen.getByLabelText("补充资料文本")).toHaveProperty("disabled", true);
    expect(screen.getByLabelText("上传资料文件")).toHaveProperty("disabled", true);
    expect(screen.getByLabelText("适合咨询的问题")).toHaveProperty("disabled", true);
    expect(screen.getByLabelText("不适合处理的问题")).toHaveProperty("disabled", true);
    expect(screen.getByLabelText("分类或标签")).toHaveProperty("disabled", true);
    expect(screen.getByLabelText("补充说明")).toHaveProperty("disabled", true);

    resolveIntake?.({
      mode: "direct_build",
      normalizedQuery: "李想",
      prefill: {
        name: "李想",
        useCase: "帮我判断产品方向",
      },
    });

    await screen.findByRole("button", { name: "开始生成顾问" });
    expect(screen.getByLabelText(promptLabel.persona)).toHaveProperty("disabled", false);
    expect(screen.getByLabelText(useCaseLabel.persona)).toHaveProperty(
      "disabled",
      false,
    );
    expect(screen.getByLabelText("聚焦方向")).toHaveProperty("disabled", false);
    expect(screen.getByLabelText("补充资料文本")).toHaveProperty("disabled", false);
    expect(screen.getByLabelText("上传资料文件")).toHaveProperty("disabled", false);
    expect(screen.getByLabelText("适合咨询的问题")).toHaveProperty("disabled", false);
    expect(screen.getByLabelText("不适合处理的问题")).toHaveProperty("disabled", false);
    expect(screen.getByLabelText("分类或标签")).toHaveProperty("disabled", false);
    expect(screen.getByLabelText("补充说明")).toHaveProperty("disabled", false);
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
          candidateRank: "primary",
          generationSource: "llm",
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
    chooseDirectionType();
    fireEvent.change(screen.getByLabelText(promptLabel.direction), {
      target: { value: "我想找一个更会做投资判断的人" },
    });
    fireEvent.click(screen.getByRole("button", { name: "开始判断并生成" }));

    expect(await screen.findByText("为什么适合你")).toBeTruthy();
    expect(screen.getByText("适用边界")).toBeTruthy();
    expect(screen.getByText("把投资问题拆成假设、赔率、风险暴露和认知偏差。")).toBeTruthy();
    expect(screen.getByText("更像是在找一种判断框架。")).toBeTruthy();
    expect(screen.getByText("不提供实时荐股。")).toBeTruthy();

    await screen.findByRole("button", { name: "按此方向创建" });
    fireEvent.click(screen.getByRole("button", { name: "按此方向创建" }));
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

  it("requires intake again after editing the draft-confirm inputs", async () => {
    vi.mocked(requestAdvisorCreateIntake)
      .mockResolvedValueOnce({
        mode: "direct_build",
        normalizedQuery: "李想",
        prefill: {
          name: "李想",
          useCase: "帮我判断产品方向",
        },
      })
      .mockResolvedValueOnce({
        mode: "direct_build",
        normalizedQuery: "李想（长期主义）",
        prefill: {
          name: "李想（长期主义）",
          useCase: "帮我判断长期产品方向",
        },
      });
    vi.mocked(createAdvisorBuild).mockResolvedValue({
      id: "ab_reintake",
      status: "queued",
      slug: "li-xiang-long-term",
    });

    render(<AdvisorBuildForm onCreated={vi.fn()} />);

    choosePersonaType();
    fireEvent.change(screen.getByLabelText(promptLabel.persona), {
      target: { value: "李想" },
    });
    fireEvent.change(screen.getByLabelText(useCaseLabel.persona), {
      target: { value: "帮我判断产品方向" },
    });
    fireEvent.click(screen.getByRole("button", { name: "开始判断并生成" }));
    await screen.findByRole("button", { name: "开始生成顾问" });

    fireEvent.change(screen.getByLabelText(promptLabel.persona), {
      target: { value: "李想（长期主义）" },
    });

    await screen.findByRole("button", { name: "开始判断并生成" });
    expect(createAdvisorBuild).not.toHaveBeenCalled();

    fireEvent.click(screen.getByRole("button", { name: "开始判断并生成" }));
    await screen.findByRole("button", { name: "开始生成顾问" });
    fireEvent.click(screen.getByRole("button", { name: "开始生成顾问" }));

    expect(requestAdvisorCreateIntake).toHaveBeenNthCalledWith(2, {
      query: "李想（长期主义）",
      creationType: "persona",
      useCase: "帮我判断产品方向",
      notes: undefined,
    });
    await waitFor(() => {
      expect(createAdvisorBuild).toHaveBeenCalledWith(
        expect.objectContaining({
          name: "李想（长期主义）",
          use_case: "帮我判断长期产品方向",
        }),
      );
    });
  });

  it("requires intake again after editing inputs after candidate selection", async () => {
    vi.mocked(requestAdvisorCreateIntake)
      .mockResolvedValueOnce({
        mode: "candidate_choice",
        normalizedNeed: "用户需要投资判断顾问方向。",
        candidates: [
          {
            key: "investment-decision",
            name: "投资决策复盘顾问",
            candidateType: "advisor_direction",
            candidateRank: "primary",
            generationSource: "llm",
            coreLens: "把投资问题拆成假设、赔率、风险暴露和认知偏差。",
            whyFit: "更像是在找一种判断框架。",
            limitations: "不提供实时荐股。",
            prefill: {
              name: "投资决策复盘顾问",
              focus: "投资判断与风险复盘",
            },
          },
        ],
      })
      .mockResolvedValueOnce({
        mode: "direct_build",
        normalizedQuery: "投资风险控制顾问",
        prefill: {
          name: "投资风险控制顾问",
          focus: "投资判断与风险控制",
        },
      });
    vi.mocked(createAdvisorBuild).mockResolvedValue({
      id: "ab_candidate_reintake",
      status: "queued",
      slug: "investment-risk-control",
    });

    render(<AdvisorBuildForm onCreated={vi.fn()} />);

    chooseDirectionType();
    fireEvent.change(screen.getByLabelText(promptLabel.direction), {
      target: { value: "我想找一个更会做投资判断的人" },
    });
    fireEvent.click(screen.getByRole("button", { name: "开始判断并生成" }));
    await screen.findByRole("button", { name: "按此方向创建" });
    fireEvent.click(screen.getByRole("button", { name: "按此方向创建" }));
    await screen.findByRole("button", { name: "开始生成顾问" });

    fireEvent.change(screen.getByLabelText(promptLabel.direction), {
      target: { value: "投资风险控制顾问" },
    });

    await screen.findByRole("button", { name: "开始判断并生成" });
    expect(createAdvisorBuild).not.toHaveBeenCalled();

    fireEvent.click(screen.getByRole("button", { name: "开始判断并生成" }));
    await screen.findByRole("button", { name: "开始生成顾问" });
    fireEvent.click(screen.getByRole("button", { name: "开始生成顾问" }));

    expect(requestAdvisorCreateIntake).toHaveBeenNthCalledWith(2, {
      query: "投资风险控制顾问",
      creationType: "direction",
      useCase: undefined,
      notes: undefined,
    });
    await waitFor(() => {
      expect(createAdvisorBuild).toHaveBeenCalledWith(
        expect.objectContaining({
          name: "投资风险控制顾问",
          focus: "投资判断与风险控制",
        }),
      );
    });
  });

  it("clears candidate-only advanced fields when re-intaking a different explicit direction", async () => {
    vi.mocked(requestAdvisorCreateIntake)
      .mockResolvedValueOnce({
        mode: "candidate_choice",
        normalizedNeed: "用户需要投资判断顾问方向。",
        candidates: [
          {
            key: "investment-decision",
            name: "投资决策复盘顾问",
            candidateType: "advisor_direction",
            candidateRank: "primary",
            generationSource: "llm",
            coreLens: "把投资问题拆成假设、赔率、风险暴露和认知偏差。",
            whyFit: "更像是在找一种判断框架。",
            limitations: "不提供实时荐股。",
            prefill: {
              name: "投资决策复盘顾问",
              focus: "投资判断与风险复盘",
              categories: ["投资", "决策"],
              bestFor: ["投资复盘"],
              notBestFor: ["实时荐股"],
            },
          },
        ],
      })
      .mockResolvedValueOnce({
        mode: "direct_build",
        normalizedQuery: "AI 战略顾问 - 面向企业 AI 转型",
        prefill: {
          name: "AI 战略顾问",
          useCase: "面向企业 AI 转型",
        },
      });
    vi.mocked(createAdvisorBuild).mockResolvedValue({
      id: "ab_direction_reset",
      status: "queued",
      slug: "ai-strategy-advisor",
    });

    render(<AdvisorBuildForm onCreated={vi.fn()} />);

    chooseDirectionType();
    fireEvent.click(screen.getByRole("button", { name: "展开补充资料和高级设置" }));
    fireEvent.change(screen.getByLabelText(promptLabel.direction), {
      target: { value: "我想找一个更会做投资判断的人" },
    });
    fireEvent.click(screen.getByRole("button", { name: "开始判断并生成" }));
    await screen.findByRole("button", { name: "按此方向创建" });
    fireEvent.click(screen.getByRole("button", { name: "按此方向创建" }));
    await screen.findByRole("button", { name: "开始生成顾问" });

    expect(screen.getByLabelText("聚焦方向")).toHaveProperty("value", "投资判断与风险复盘");
    expect(screen.getByLabelText("适合咨询的问题")).toHaveProperty("value", "投资复盘");
    expect(screen.getByLabelText("不适合处理的问题")).toHaveProperty("value", "实时荐股");
    expect(screen.getByLabelText("分类或标签")).toHaveProperty("value", "投资，决策");

    fireEvent.change(screen.getByLabelText(promptLabel.direction), {
      target: { value: "AI 战略顾问 - 面向企业 AI 转型" },
    });

    await screen.findByRole("button", { name: "开始判断并生成" });
    fireEvent.click(screen.getByRole("button", { name: "开始判断并生成" }));
    await screen.findByRole("button", { name: "开始生成顾问" });

    expect(screen.getByLabelText("聚焦方向")).toHaveProperty("value", "");
    expect(screen.getByLabelText("适合咨询的问题")).toHaveProperty("value", "");
    expect(screen.getByLabelText("不适合处理的问题")).toHaveProperty("value", "");
    expect(screen.getByLabelText("分类或标签")).toHaveProperty("value", "");

    fireEvent.click(screen.getByRole("button", { name: "开始生成顾问" }));

    await waitFor(() => {
      expect(createAdvisorBuild).toHaveBeenCalledWith(
        expect.objectContaining({
          name: "AI 战略顾问",
          focus: undefined,
          use_case: "面向企业 AI 转型",
          best_for: [],
          not_best_for: [],
          categories: [],
        }),
      );
    });
  });
});
