import { describe, expect, it } from "vitest";

import type { PersonaSummary } from "./api";
import { chooseBestComparePersonas, chooseBestPersonaSlug } from "./persona-selection";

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
    name: "张雪峰",
    slug: "zhangxuefeng",
    summary: "更适合分析教育选择、职业规划、留学和升学问题。",
  },
  {
    name: "Taleb",
    slug: "taleb",
    summary: "更适合分析黑天鹅、反脆弱与极端风险。",
  },
  {
    name: "MrBeast",
    slug: "mrbeast",
    summary: "更适合分析内容增长、标题、缩略图与留存。",
  },
  {
    name: "张一鸣",
    slug: "zhang-yiming",
    summary: "更适合分析组织、全球化、人才和团队效率。",
  },
];

describe("chooseBestPersonaSlug", () => {
  it("returns the fallback when the question is empty", () => {
    expect(chooseBestPersonaSlug("", PERSONAS, "steve-jobs")).toBe("steve-jobs");
  });

  it("picks Steve Jobs for product questions", () => {
    expect(
      chooseBestPersonaSlug("我想重新梳理产品定位和设计取舍", PERSONAS, "steve-jobs"),
    ).toBe("steve-jobs");
  });

  it("picks Naval for life and career choice questions", () => {
    expect(
      chooseBestPersonaSlug("我现在该不该换工作，长期方向怎么选？", PERSONAS, "steve-jobs"),
    ).toBe("naval");
  });

  it("picks Paul Graham for startup questions", () => {
    expect(
      chooseBestPersonaSlug("这个创业方向有没有用户和市场？", PERSONAS, "steve-jobs"),
    ).toBe("paul-graham");
  });

  it("picks Karpathy for AI and engineering questions", () => {
    expect(
      chooseBestPersonaSlug("我该怎么学 AI 工程和模型训练？", PERSONAS, "steve-jobs"),
    ).toBe("andrej-karpathy");
  });

  it("picks Zhang Xuefeng for education and study-abroad questions", () => {
    expect(
      chooseBestPersonaSlug("目前出国留学是否合适，专业应该怎么选？", PERSONAS, "steve-jobs"),
    ).toBe("zhangxuefeng");
  });

  it("picks Taleb for tail-risk questions", () => {
    expect(
      chooseBestPersonaSlug("这个决定会不会有黑天鹅和尾部风险？", PERSONAS, "steve-jobs"),
    ).toBe("taleb");
  });

  it("picks MrBeast for content growth questions", () => {
    expect(
      chooseBestPersonaSlug("这条视频标题和缩略图怎么改，留存会更高？", PERSONAS, "steve-jobs"),
    ).toBe("mrbeast");
  });

  it("picks Zhang Yiming for organization questions", () => {
    expect(
      chooseBestPersonaSlug("团队组织效率和全球化管理应该怎么做？", PERSONAS, "steve-jobs"),
    ).toBe("zhang-yiming");
  });
});

describe("chooseBestComparePersonas", () => {
  it("falls back to a stable general-purpose trio for generic questions", () => {
    expect(
      chooseBestComparePersonas("我现在最该想清楚的是什么？", PERSONAS, "steve-jobs"),
    ).toEqual(["steve-jobs", "naval", "paul-graham"]);
  });

  it("returns a startup-oriented trio for startup questions", () => {
    expect(
      chooseBestComparePersonas("这个创业方向有没有用户和市场？", PERSONAS, "steve-jobs"),
    ).toEqual(["paul-graham", "steve-jobs", "zhang-yiming"]);
  });

  it("returns an AI-oriented trio for AI questions", () => {
    expect(
      chooseBestComparePersonas("我该怎么学 AI 工程和模型训练？", PERSONAS, "steve-jobs"),
    ).toEqual(["andrej-karpathy", "zhang-yiming", "steve-jobs"]);
  });
});
