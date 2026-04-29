import { afterEach, describe, expect, it, vi } from "vitest";

import {
  FALLBACK_PERSONAS,
  buildChatPayload,
  getPersonaBySlug,
  requestAdvisorAnswer,
} from "./api";

afterEach(() => {
  vi.restoreAllMocks();
  // @ts-expect-error test cleanup
  delete globalThis.window;
});

describe("buildChatPayload", () => {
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
});
