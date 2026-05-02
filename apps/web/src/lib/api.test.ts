import { afterEach, describe, expect, it, vi } from "vitest";

import {
  FALLBACK_PERSONAS,
  buildChatPayload,
  createAdvisorBuild,
  getApiBaseUrl,
  getPersonaBySlug,
  publishAdvisorBuild,
  requestAdvisorAnswer,
  requestFollowUpSuggestions,
  requestAdvisorRouting,
} from "./api";

afterEach(() => {
  vi.restoreAllMocks();
  // @ts-expect-error test cleanup
  delete globalThis.window;
});

describe("buildChatPayload", () => {
  it("derives the API base from the browser host for LAN access", () => {
    vi.stubGlobal("window", {
      location: {
        protocol: "http:",
        hostname: "192.168.1.23",
      },
    });

    expect(getApiBaseUrl()).toBe("http://192.168.1.23:8000");
  });

  it("creates a single persona payload", () => {
    expect(
      buildChatPayload({
        mode: "single_persona",
        question: "What would Jobs say?",
        personaSlugs: ["steve-jobs"],
      }),
    ).toEqual({
      mode: "single_persona",
      question: "What would Jobs say?",
      personaSlugs: ["steve-jobs"],
    });
  });

  it("returns fallback persona detail when the API is unavailable", async () => {
    await expect(getPersonaBySlug("steve-jobs")).resolves.toMatchObject({
      slug: "steve-jobs",
      name: "Steve Jobs",
    });
    expect(FALLBACK_PERSONAS).toHaveLength(3);
  });

  it("throws in the browser when the chat API returns a non-ok response", async () => {
    vi.stubGlobal("window", {});
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: false,
        status: 500,
        text: vi.fn().mockResolvedValue("backend exploded"),
      }),
    );

    await expect(
      requestAdvisorAnswer({
        mode: "single_persona",
        question: "这次后端到底有没有被调用？",
        personaSlugs: ["steve-jobs"],
      }),
    ).rejects.toThrow("API chat request failed with status 500: backend exploded");
  });

  it("keeps the server-side fallback when the chat API is unavailable", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockRejectedValue(new Error("connect ECONNREFUSED")),
    );

    await expect(
      requestAdvisorAnswer({
        mode: "single_persona",
        question: "服务端回退是否还在？",
        personaSlugs: ["steve-jobs"],
      }),
    ).resolves.toMatchObject({
      model: "fallback-web-client",
    });
  });

  it("requests semantic advisor routing", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        json: vi.fn().mockResolvedValue({
          recommendedMode: "single",
          primaryAdvisorSlug: "naval",
          backupAdvisorSlugs: ["paul-graham"],
          confidence: 0.91,
          intent: "career_choice",
          reason: "这个问题更像长期选择，需要先看清自由度和复利。",
          shouldSwitch: false,
          switchType: "none",
          candidates: [],
        }),
      }),
    );

    await expect(
      requestAdvisorRouting({
        question: "我该不该换工作？",
        mode: "single",
      }),
    ).resolves.toMatchObject({
      primaryAdvisorSlug: "naval",
      reason: expect.stringContaining("长期选择"),
    });
  });

  it("requests LLM follow-up suggestions", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: vi.fn().mockResolvedValue({
        suggestions: [
          "先验证哪个用户场景？",
          "原型第一版该砍掉什么？",
        ],
      }),
    });
    vi.stubGlobal("fetch", fetchMock);

    await expect(
      requestFollowUpSuggestions({
        question: "我想做一个 AI 硬件原型",
        advisorName: "Andrej Karpathy 思维操作系统",
        advisorSummary: "适合把 AI 想法拆成原型。",
        messages: [
          { role: "user", text: "我想做一个 AI 硬件原型" },
          { role: "advisor", text: "先做最小原型。" },
        ],
      }),
    ).resolves.toEqual([
      "先验证哪个用户场景？",
      "原型第一版该砍掉什么？",
    ]);
    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringContaining("/api/chat/follow-ups"),
      expect.objectContaining({
        method: "POST",
        body: expect.stringContaining("我想做一个 AI 硬件原型"),
      }),
    );
  });

  it("creates and publishes advisor builds", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce({
        ok: true,
        json: vi.fn().mockResolvedValue({
          id: "ab_123",
          status: "queued",
          slug: "test-advisor",
        }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: vi.fn().mockResolvedValue({
          slug: "test-advisor",
          detail_url: "/personas/test-advisor",
          source_path: "examples/custom/test-advisor-perspective/SKILL.md",
        }),
      });
    vi.stubGlobal("fetch", fetchMock);

    await expect(
      createAdvisorBuild({
        name: "Test Advisor",
        focus: "产品判断",
        reference_urls: ["https://example.com"],
        best_for: ["产品战略", "取舍判断"],
        not_best_for: ["医疗诊断"],
        categories: ["产品", "战略"],
      }),
    ).resolves.toMatchObject({
      id: "ab_123",
      slug: "test-advisor",
    });
    await expect(publishAdvisorBuild("ab_123")).resolves.toMatchObject({
      detail_url: "/personas/test-advisor",
    });

    expect(fetchMock).toHaveBeenNthCalledWith(
      1,
      expect.stringContaining("/api/advisor-builds"),
      expect.objectContaining({
        method: "POST",
        body: expect.stringContaining("Test Advisor"),
      }),
    );
    expect(JSON.parse(fetchMock.mock.calls[0][1].body)).toMatchObject({
      best_for: ["产品战略", "取舍判断"],
      not_best_for: ["医疗诊断"],
      categories: ["产品", "战略"],
    });
    expect(fetchMock).toHaveBeenNthCalledWith(
      2,
      expect.stringContaining("/api/advisor-builds/ab_123/publish"),
      expect.objectContaining({
        method: "POST",
      }),
    );
  });
});
