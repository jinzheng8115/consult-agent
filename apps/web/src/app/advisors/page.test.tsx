// @vitest-environment jsdom
import React from "react";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

vi.mock("../../lib/api", () => ({
  listPersonas: vi.fn().mockResolvedValue([
    {
      name: "Steve Jobs",
      slug: "steve-jobs",
      summary: "更适合陪你打磨产品判断、品味取舍与关键战略选择。",
      editable: false,
    },
    {
      name: "Naval Ravikant",
      slug: "naval",
      summary: "更适合陪你想清长期选择、杠杆路径与人生/事业判断。",
      editable: false,
    },
    {
      name: "Paul Graham",
      slug: "paul-graham",
      summary: "更适合陪你拆创业问题、识别模式并回到真实建设现场。",
      editable: false,
    },
    {
      name: "增长顾问",
      slug: "ai-growth-advisor",
      summary: "帮你拆解 AI 产品增长、留存和转化问题。",
      editable: true,
      profile: {
        categories: ["增长"],
      },
    },
    {
      name: "Andrej Karpathy",
      slug: "andrej-karpathy",
      summary: "更适合分析 AI、编程、模型、技术判断与学习路线。",
      editable: false,
    },
    {
      name: "张雪峰",
      slug: "zhangxuefeng",
      summary: "更适合分析教育选择、职业规划、留学和升学问题。",
      editable: false,
    },
    {
      name: "Taleb",
      slug: "taleb",
      summary: "更适合分析黑天鹅、反脆弱与极端风险。",
      editable: false,
    },
    {
      name: "MrBeast",
      slug: "mrbeast",
      summary: "更适合分析内容增长、标题、缩略图与留存。",
      editable: false,
    },
    {
      name: "张一鸣",
      slug: "zhang-yiming",
      summary: "更适合分析组织、全球化、人才和团队效率。",
      editable: false,
    },
  ]),
  requestAdvisorRouting: vi.fn().mockResolvedValue({
    recommendedMode: "compare",
    primaryAdvisorSlug: "naval",
    backupAdvisorSlugs: ["paul-graham", "steve-jobs"],
    confidence: 0.88,
    intent: "career",
    reason: "这个问题适合先看长期选择，再补充创业和产品视角。",
    shouldSwitch: false,
    switchType: "none",
    candidates: [],
  }),
}));

import AdvisorsPage from "./page";
import { requestAdvisorRouting } from "../../lib/api";

afterEach(() => {
  cleanup();
  vi.clearAllMocks();
});

describe("AdvisorsPage", () => {
  it("defaults to category mode and supports switching to all advisors", async () => {
    render(await AdvisorsPage());

    expect(
      screen.getByRole("heading", { level: 1, name: "想先看看谁适合聊这件事" }),
    ).toBeTruthy();
    expect(screen.getByRole("link", { name: "返回首页" }).getAttribute("href")).toBe("/");
    expect(
      screen.getByRole("button", { name: "按类别挑选" }).getAttribute("aria-pressed"),
    ).toBe("true");
    expect(screen.getByRole("button", { name: "查看全部" })).toBeTruthy();
    expect(screen.getByRole("button", { name: /产品与战略\s*1 位顾问/ })).toBeTruthy();
    expect(screen.getByRole("button", { name: /长期与人生\s*1 位顾问/ })).toBeTruthy();
    expect(
      screen.getByRole("link", { name: "查看顾问 史蒂夫·乔布斯（Steve Jobs）" }).getAttribute("href"),
    ).toBe("/personas/steve-jobs");
    expect(screen.getByRole("link", { name: "直接开聊" }).getAttribute("href")).toBe(
      "/chat?persona=steve-jobs",
    );

    fireEvent.click(screen.getByRole("button", { name: /AI 与工程\s*1 位顾问/ }));
    expect(
      screen.getByRole("link", { name: "查看顾问 安德烈·卡帕西（Andrej Karpathy）" }),
    ).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: "查看全部" }));
    expect(
      screen.getByRole("button", { name: "查看全部" }).getAttribute("aria-pressed"),
    ).toBe("true");
    expect(screen.getByText("当前显示全部 9 位顾问")).toBeTruthy();
    expect(
      screen.getByRole("link", { name: "查看顾问 增长顾问" }).getAttribute("href"),
    ).toBe("/personas/ai-growth-advisor");
    expect(
      screen.getByRole("link", { name: "查看顾问 张一鸣（Zhang Yiming）" }),
    ).toBeTruthy();
    expect(
      screen.getByRole("link", { name: "查看顾问 吉米·唐纳森（MrBeast）" }),
    ).toBeTruthy();

    fireEvent.change(screen.getByRole("textbox", { name: "搜索顾问" }), {
      target: { value: "张一鸣" },
    });
    expect(
      screen.getByRole("link", { name: "查看顾问 张一鸣（Zhang Yiming）" }),
    ).toBeTruthy();
    expect(screen.queryByRole("link", { name: "查看顾问 保罗·格雷厄姆（Paul Graham）" })).toBeNull();
  });

  it("supports system recommendation in compare preparation mode", async () => {
    render(
      await AdvisorsPage({
        searchParams: Promise.resolve({
          mode: "compare",
          q: "我想比较几个职业选择",
        }),
      }),
    );

    expect(screen.getByRole("heading", { name: "准备一次多顾问咨询" })).toBeTruthy();
    expect(screen.getByRole("button", { name: /系统智能推荐/ }).getAttribute("aria-pressed")).toBe(
      "true",
    );
    expect(
      (screen.getByRole("textbox", { name: "多顾问咨询问题" }) as HTMLInputElement).value,
    ).toBe("我想比较几个职业选择");

    fireEvent.click(screen.getByRole("button", { name: "生成推荐顾问" }));

    await waitFor(() => {
      expect(requestAdvisorRouting).toHaveBeenCalledWith(
        expect.objectContaining({
          mode: "compare",
          question: "我想比较几个职业选择",
        }),
      );
    });
    expect(screen.getByText("系统推荐了这几位顾问")).toBeTruthy();
    expect(screen.getByText("纳瓦尔·拉维坎特（Naval Ravikant）")).toBeTruthy();
    expect(screen.getByText("保罗·格雷厄姆（Paul Graham）")).toBeTruthy();
    expect(
      screen.getByRole("link", { name: "开始多顾问咨询" }).getAttribute("href"),
    ).toContain(
      "/compare?q=%E6%88%91%E6%83%B3%E6%AF%94%E8%BE%83%E5%87%A0%E4%B8%AA%E8%81%8C%E4%B8%9A%E9%80%89%E6%8B%A9&personas=naval%2Cpaul-graham%2Csteve-jobs",
    );
  });

  it("supports manually selecting up to three advisors for compare mode", async () => {
    render(
      await AdvisorsPage({
        searchParams: Promise.resolve({
          mode: "multi",
          q: "我想比较几个职业选择",
        }),
      }),
    );

    expect(screen.getByRole("button", { name: /手动选择顾问/ }).getAttribute("aria-pressed")).toBe(
      "true",
    );
    expect(
      (screen.getByRole("textbox", { name: "多顾问咨询问题" }) as HTMLInputElement).value,
    ).toBe("我想比较几个职业选择");
    expect(screen.getByRole("button", { name: "开始多顾问咨询" }).hasAttribute("disabled")).toBe(
      true,
    );

    fireEvent.click(screen.getByRole("button", { name: /选择 史蒂夫·乔布斯/ }));
    expect(
      screen.getByText("多顾问咨询建议选择 2-3 位；如果只想聊一位，也可以进入单聊。"),
    ).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: /选择 纳瓦尔·拉维坎特/ }));
    fireEvent.click(screen.getByRole("button", { name: /选择 保罗·格雷厄姆/ }));

    expect(screen.getByText("已选择 3/3 位顾问")).toBeTruthy();
    expect(
      screen.getByRole("link", { name: "开始多顾问咨询" }).getAttribute("href"),
    ).toContain(
      "/compare?q=%E6%88%91%E6%83%B3%E6%AF%94%E8%BE%83%E5%87%A0%E4%B8%AA%E8%81%8C%E4%B8%9A%E9%80%89%E6%8B%A9&personas=steve-jobs%2Cnaval%2Cpaul-graham",
    );

    fireEvent.click(screen.getByRole("button", { name: /选择 安德烈·卡帕西/ }));
    expect(screen.getByRole("alert").textContent).toContain("最多选择 3 位顾问");

    fireEvent.click(screen.getByRole("button", { name: "清空选择" }));
    expect(screen.getByText("已选择 0/3 位顾问")).toBeTruthy();
  });

  it("asks for a question before starting manual multi-advisor consultation", async () => {
    render(
      await AdvisorsPage({
        searchParams: Promise.resolve({
          mode: "compare",
        }),
      }),
    );

    fireEvent.click(screen.getByRole("button", { name: /手动选择顾问/ }));
    fireEvent.click(screen.getByRole("button", { name: /选择 史蒂夫·乔布斯/ }));
    fireEvent.click(screen.getByRole("button", { name: "开始多顾问咨询" }));

    expect(screen.getByRole("alert").textContent).toContain(
      "先补充一个问题，顾问才能围绕同一件事给建议。",
    );
  });

  it("asks for a question before system recommendation", async () => {
    render(
      await AdvisorsPage({
        searchParams: Promise.resolve({
          mode: "compare",
        }),
      }),
    );

    fireEvent.click(screen.getByRole("button", { name: "生成推荐顾问" }));

    expect(screen.getByRole("alert").textContent).toContain(
      "先输入你想咨询的问题，我再帮你推荐顾问。",
    );
    expect(requestAdvisorRouting).not.toHaveBeenCalled();
  });

  it("shows manage entry on advisors list cards", async () => {
    render(await AdvisorsPage());

    fireEvent.click(screen.getByRole("button", { name: "查看全部" }));

    const manageLinks = screen.getAllByRole("link", { name: "管理" });
    expect(manageLinks).toHaveLength(1);
    expect(manageLinks[0].getAttribute("href")).toBe("/personas/ai-growth-advisor#manage");
  });
});
