import { afterEach, describe, expect, it, vi } from "vitest";

import {
  deletePersona,
  FALLBACK_PERSONAS,
  buildChatPayload,
  createAdvisorBuild,
  getApiBaseUrl,
  getAdvisorBuild,
  getPersonaBySlug,
  publishAdvisorBuild,
  rebuildPersona,
  requestAdvisorAnswer,
  requestAdvisorCreateIntake,
  requestFollowUpSuggestions,
  requestAdvisorRouting,
  uploadAdvisorSource,
  updatePersona,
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

  it("does not masquerade unknown persona detail as a fallback advisor", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: false,
        status: 404,
        text: vi.fn().mockResolvedValue(JSON.stringify({ detail: "Persona not found" })),
      }),
    );

    await expect(getPersonaBySlug("missing-advisor")).rejects.toThrow("Persona not found");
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

  it("requests create intake before creating a vague-need advisor", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: vi.fn().mockResolvedValue({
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
      }),
    });
    vi.stubGlobal("fetch", fetchMock);

    await expect(
      requestAdvisorCreateIntake({
        query: "我想找一个更会做投资判断的人",
        creationType: "direction",
        useCase: "帮我复盘投资决策",
        notes: "强调赔率和风险暴露",
      }),
    ).resolves.toMatchObject({
      mode: "candidate_choice",
      candidates: [
        expect.objectContaining({
          candidateRank: "primary",
          generationSource: "llm",
        }),
      ],
    });
    expect(fetchMock).toHaveBeenCalledWith(
      `${getApiBaseUrl()}/api/advisor-create/intake`,
      expect.objectContaining({
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          query: "我想找一个更会做投资判断的人",
          creationType: "direction",
          useCase: "帮我复盘投资决策",
          notes: "强调赔率和风险暴露",
        }),
      }),
    );
  });

  it("uploads staged advisor source files", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: vi.fn().mockResolvedValue({
        items: [
          {
            sourceId: "src_demo_1",
            kind: "uploaded_file",
            title: "duan.txt",
          },
        ],
      }),
    });
    vi.stubGlobal("fetch", fetchMock);

    await expect(
      uploadAdvisorSource(new File(["段永平访谈"], "duan.txt", { type: "text/plain" })),
    ).resolves.toMatchObject({
      items: [expect.objectContaining({ sourceId: "src_demo_1" })],
    });
    expect(fetchMock).toHaveBeenCalledWith(
      `${getApiBaseUrl()}/api/advisor-sources/upload`,
      expect.objectContaining({
        method: "POST",
        body: expect.any(FormData),
      }),
    );
  });

  it("parses research preview fields on advisor build status", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: vi.fn().mockResolvedValue({
        id: "ab_1",
        status: "needs_review",
        name: "段永平",
        slug: "duan-yongping",
        current_step: "ready_for_review",
        error: null,
        artifact_preview: "# 段永平",
        profile_preview: {},
        research_preview: {
          mode: " public_figure ",
          qualityTier: " strong ",
          sourceCount: "4",
          artifacts: ["research-plan.json", " research-score.json "],
          plan: {
            advisorType: " public_figure ",
            slots: ["identity", " signature_beliefs ", "", null],
            publicWebEnabled: true,
          },
          score: {
            overallTier: " strong ",
            coverageScore: "0.9",
            sourceQualityScore: 0.8,
            consistencyScore: "0.85",
            specificityScore: 0.88,
            hallucinationRisk: "0.2",
            warnings: ["需要补充一手来源", " 交叉验证仍偏少 "],
          },
        },
        darwin_preview: {
          enabled: true,
          threshold: "78",
          provider: " openai ",
          attempted: true,
          applied: true,
          reason: " score_improved ",
          before: {
            mode: " darwin_lite_static ",
            overallScore: "61",
            weakestDimensions: [
              {
                key: " workflow ",
                label: " 工作流清晰度 ",
                rawScore: "4",
                suggestion: " 把回答路径拆成更稳定的 Step 结构。 ",
              },
            ],
          },
          after: {
            overallScore: 86,
            dimensions: [
              {
                key: "grounding",
                label: "人物还原与落地感",
                rawScore: "8",
                weightedScore: "20",
              },
            ],
          },
        },
        sources: [],
        validation: { ok: true, errors: [], warnings: [] },
        events: [],
      }),
    });
    vi.stubGlobal("fetch", fetchMock);

    await expect(getAdvisorBuild("ab_1")).resolves.toMatchObject({
      research_preview: {
        mode: "public_figure",
        qualityTier: "strong",
        sourceCount: 4,
        artifacts: ["research-plan.json", "research-score.json"],
        plan: {
          advisorType: "public_figure",
          slots: ["identity", "signature_beliefs"],
          publicWebEnabled: true,
        },
        score: {
          overallTier: "strong",
          coverageScore: 0.9,
          sourceQualityScore: 0.8,
          consistencyScore: 0.85,
          specificityScore: 0.88,
          hallucinationRisk: 0.2,
          warnings: ["需要补充一手来源", "交叉验证仍偏少"],
        },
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
          ],
        },
        after: {
          overallScore: 86,
          dimensions: [
            {
              key: "grounding",
              label: "人物还原与落地感",
              rawScore: 8,
              weightedScore: 20,
            },
          ],
        },
      },
    });

    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringContaining("/api/advisor-builds/ab_1"),
      { cache: "no-store" },
    );
  });

  it("normalizes dirty sourceCount values to non-negative finite integers", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce({
        ok: true,
        json: vi.fn().mockResolvedValue({
          id: "ab_nan",
          status: "running",
          name: "NaN 顾问",
          slug: "nan-advisor",
          current_step: "source_collect",
          error: null,
          artifact_preview: null,
          profile_preview: null,
          research_preview: {
            mode: "public_figure",
            qualityTier: "medium",
            sourceCount: "NaN",
          },
          sources: [],
          validation: null,
          events: [],
        }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: vi.fn().mockResolvedValue({
          id: "ab_inf",
          status: "running",
          name: "Infinity 顾问",
          slug: "infinity-advisor",
          current_step: "source_collect",
          error: null,
          artifact_preview: null,
          profile_preview: null,
          research_preview: {
            mode: "public_figure",
            qualityTier: "medium",
            sourceCount: Infinity,
          },
          sources: [],
          validation: null,
          events: [],
        }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: vi.fn().mockResolvedValue({
          id: "ab_negative",
          status: "running",
          name: "负数顾问",
          slug: "negative-advisor",
          current_step: "source_collect",
          error: null,
          artifact_preview: null,
          profile_preview: null,
          research_preview: {
            mode: "public_figure",
            qualityTier: "medium",
            sourceCount: "-4",
          },
          sources: [],
          validation: null,
          events: [],
        }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: vi.fn().mockResolvedValue({
          id: "ab_empty",
          status: "running",
          name: "空字符串顾问",
          slug: "empty-advisor",
          current_step: "source_collect",
          error: null,
          artifact_preview: null,
          profile_preview: null,
          research_preview: {
            mode: "public_figure",
            qualityTier: "medium",
            sourceCount: "   ",
          },
          sources: [],
          validation: null,
          events: [],
        }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: vi.fn().mockResolvedValue({
          id: "ab_decimal",
          status: "running",
          name: "小数顾问",
          slug: "decimal-advisor",
          current_step: "source_collect",
          error: null,
          artifact_preview: null,
          profile_preview: null,
          research_preview: {
            mode: "public_figure",
            qualityTier: "medium",
            sourceCount: "3.9",
          },
          sources: [],
          validation: null,
          events: [],
        }),
      });
    vi.stubGlobal("fetch", fetchMock);

    await expect(getAdvisorBuild("ab_nan")).resolves.toMatchObject({
      research_preview: { sourceCount: 0 },
    });
    await expect(getAdvisorBuild("ab_inf")).resolves.toMatchObject({
      research_preview: { sourceCount: 0 },
    });
    await expect(getAdvisorBuild("ab_negative")).resolves.toMatchObject({
      research_preview: { sourceCount: 0 },
    });
    await expect(getAdvisorBuild("ab_empty")).resolves.toMatchObject({
      research_preview: { sourceCount: 0 },
    });
    await expect(getAdvisorBuild("ab_decimal")).resolves.toMatchObject({
      research_preview: { sourceCount: 3 },
    });
  });

  it("keeps research preview backward compatible when plan and score are missing", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: vi.fn().mockResolvedValue({
        id: "ab_legacy",
        status: "running",
        name: "旧版研究顾问",
        slug: "legacy-advisor",
        current_step: "source_collect",
        error: null,
        artifact_preview: null,
        profile_preview: null,
        research_preview: {
          mode: "known_topic_or_brand",
          qualityTier: "medium",
          sourceCount: 2,
        },
        sources: [],
        validation: null,
        events: [],
      }),
    });
    vi.stubGlobal("fetch", fetchMock);

    await expect(getAdvisorBuild("ab_legacy")).resolves.toMatchObject({
      research_preview: {
        mode: "known_topic_or_brand",
        qualityTier: "medium",
        sourceCount: 2,
        artifacts: [],
        plan: null,
        score: null,
      },
    });
  });

  it("parses slot_summary and distillation_summary from build status", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: vi.fn().mockResolvedValue({
        id: "ab_demo",
        status: "needs_review",
        name: "段永平",
        slug: "duan-yong-ping",
        current_step: "ready_for_review",
        error: null,
        artifact_preview: "# 段永平",
        profile_preview: null,
        slot_summary: {
          completedSlots: [" writings "],
          degradedSlots: [" timeline "],
          items: [
            {
              key: " writings ",
              status: " ok ",
              sourceCount: "3",
              highlights: [" 长期主义 ", "", "能力圈"],
            },
          ],
        },
        distillation_summary: {
          coreMentalModels: [" 长期主义 "],
          decisionHeuristics: [" 先看长期回报 "],
          voiceProfile: [" 克制 "],
          boundaryNotes: [" 不替代医疗诊断 "],
        },
        research_preview: null,
        darwin_preview: null,
        sources: [],
        validation: null,
        events: [],
      }),
    });
    vi.stubGlobal("fetch", fetchMock);

    await expect(getAdvisorBuild("ab_demo")).resolves.toMatchObject({
      slot_summary: {
        completedSlots: ["writings"],
        degradedSlots: ["timeline"],
        items: [
          {
            key: "writings",
            status: "ok",
            sourceCount: 3,
            highlights: ["长期主义", "能力圈"],
          },
        ],
      },
      distillation_summary: {
        coreMentalModels: ["长期主义"],
        decisionHeuristics: ["先看长期回报"],
        voiceProfile: ["克制"],
        boundaryNotes: ["不替代医疗诊断"],
      },
    });
  });

  it("keeps backward compatibility when slot_summary and distillation_summary are absent", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: vi.fn().mockResolvedValue({
        id: "ab_plain",
        status: "running",
        name: "普通顾问",
        slug: "plain-advisor",
        current_step: "source_collect",
        error: null,
        artifact_preview: null,
        profile_preview: null,
        research_preview: null,
        darwin_preview: null,
        sources: [],
        validation: null,
        events: [],
      }),
    });
    vi.stubGlobal("fetch", fetchMock);

    await expect(getAdvisorBuild("ab_plain")).resolves.toMatchObject({
      slot_summary: null,
      distillation_summary: null,
    });
  });

  it("updates, rebuilds, and deletes personas", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce({
        ok: true,
        json: vi.fn().mockResolvedValue({
          name: "AI 产品增长顾问",
          slug: "ai-product-growth",
          summary: "更聚焦长期主义与增长实验。",
          skill_name: "ai-product-growth-perspective",
          source_path: "examples/custom/ai-product-growth-perspective/SKILL.md",
          profile: {
            lifecycleState: "active",
          },
        }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: vi.fn().mockResolvedValue({
          id: "ab_rebuild",
          status: "queued",
          slug: "ai-product-growth",
        }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: vi.fn().mockResolvedValue({
          name: "AI 产品增长顾问",
          slug: "ai-product-growth",
          summary: "更聚焦长期主义与增长实验。",
          skill_name: "ai-product-growth-perspective",
          source_path: "examples/custom/ai-product-growth-perspective/SKILL.md",
          profile: {
            lifecycleState: "active",
          },
        }),
      });
    vi.stubGlobal("fetch", fetchMock);

    await expect(
      updatePersona("ai-product-growth", {
        summary: "更聚焦长期主义与增长实验。",
        bestFor: ["增长实验设计"],
      }),
    ).resolves.toMatchObject({
      summary: "更聚焦长期主义与增长实验。",
    });
    await expect(rebuildPersona("ai-product-growth")).resolves.toMatchObject({
      id: "ab_rebuild",
      status: "queued",
    });
    await expect(deletePersona("ai-product-growth")).resolves.toMatchObject({
      profile: {
        lifecycleState: "active",
      },
    });

    expect(fetchMock).toHaveBeenNthCalledWith(
      1,
      expect.stringContaining("/api/personas/ai-product-growth"),
      expect.objectContaining({
        method: "PATCH",
        body: JSON.stringify({
          summary: "更聚焦长期主义与增长实验。",
          bestFor: ["增长实验设计"],
        }),
      }),
    );
    expect(fetchMock).toHaveBeenNthCalledWith(
      2,
      expect.stringContaining("/api/personas/ai-product-growth/rebuild"),
      expect.objectContaining({
        method: "POST",
      }),
    );
    expect(fetchMock).toHaveBeenNthCalledWith(
      3,
      expect.stringContaining("/api/personas/ai-product-growth"),
      expect.objectContaining({
        method: "DELETE",
      }),
    );
  });
});
