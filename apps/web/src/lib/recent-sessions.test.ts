// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from "vitest";

import {
  CHAT_HISTORY_UPDATED_EVENT,
  buildRecentSessionRecord,
  clearChatHistory,
  formatSessionDate,
  markPersonaArchivedInHistory,
  mergeRecentSessions,
  readChatHistory,
  readRecentSessions,
  removeChatSession,
  upsertChatSession,
} from "./recent-sessions";

describe("recent sessions storage", () => {
  afterEach(() => {
    vi.restoreAllMocks();
    window.localStorage.clear();
  });

  it("builds a chat href for a saved recent session", () => {
    vi.useFakeTimers();
    vi.setSystemTime(new Date("2026-04-30T08:20:00Z"));

    expect(
      buildRecentSessionRecord({
        personaSlug: "paul-graham",
        personaName: "Paul Graham",
        question: "我现在该优先做产品还是先找用户？",
      }),
    ).toMatchObject({
      id: "chat-1777537200000",
      title: "我现在该优先做产品还是先找用户？",
      href: "/chat?persona=paul-graham&history=chat-1777537200000",
    });

    vi.useRealTimers();
  });

  it("builds a compare href for a saved compare session", () => {
    vi.useFakeTimers();
    vi.setSystemTime(new Date("2026-04-30T08:30:00Z"));

    expect(
      buildRecentSessionRecord({
        mode: "compare",
        personaSlug: "steve-jobs",
        personaName: "史蒂夫·乔布斯 (Steve Jobs)",
        comparePersonaSlugs: ["steve-jobs", "naval", "paul-graham"],
        question: "我要不要先做产品还是先验证用户？",
      }),
    ).toMatchObject({
      id: "chat-1777537800000",
      mode: "compare",
      href: "/compare?history=chat-1777537800000",
      comparePersonaSlugs: ["steve-jobs", "naval", "paul-graham"],
    });

    vi.useRealTimers();
  });

  it("prefers local sessions and keeps only the latest one", () => {
    const merged = mergeRecentSessions(
      [
        {
          id: "sess_1",
          title: "旧问题",
          updatedAt: "2026-04-29T00:00:00Z",
          href: "/chat?persona=steve-jobs&history=sess_1",
        },
      ],
      [
        {
          id: "sess_2",
          title: "新问题",
          updatedAt: "2026-04-30T00:00:00Z",
          href: "/chat?persona=steve-jobs&history=sess_2",
        },
        {
          id: "sess_3",
          title: "新问题重复",
          updatedAt: "2026-04-28T00:00:00Z",
          href: "/chat?persona=steve-jobs&history=sess_2",
        },
      ],
    );

    expect(merged).toHaveLength(1);
    expect(merged[0].title).toBe("新问题");
  });

  it("saves full chat history and exposes the most recent session", () => {
    const eventSpy = vi.fn();
    window.addEventListener(CHAT_HISTORY_UPDATED_EVENT, eventSpy);

    upsertChatSession({
      routeMode: "adaptive",
      personaSlug: "steve-jobs",
      personaName: "Steve Jobs",
      initialPersonaSlug: "steve-jobs",
      initialPersonaName: "Steve Jobs",
      switchCount: 0,
      question: "我该先做哪一步",
      messages: [
        {
          id: "msg-1",
          role: "user",
          text: "我该先做哪一步",
        },
        {
          id: "msg-2",
          role: "advisor",
          text: "先把方向定清楚。",
          personaSlug: "steve-jobs",
          personaName: "Steve Jobs",
        },
      ],
    });

    expect(readChatHistory()[0]).toMatchObject({
      title: "我该先做哪一步",
      personaSlug: "steve-jobs",
    });
    expect(readRecentSessions()).toEqual([
      expect.objectContaining({
        title: "我该先做哪一步",
        personaSlug: "steve-jobs",
      }),
    ]);
    expect(eventSpy).toHaveBeenCalledTimes(1);

    window.removeEventListener(CHAT_HISTORY_UPDATED_EVENT, eventSpy);
  });

  it("saves compare history with compare route metadata", () => {
    upsertChatSession({
      mode: "compare",
      routeMode: "adaptive",
      personaSlug: "steve-jobs",
      personaName: "史蒂夫·乔布斯 (Steve Jobs)",
      initialPersonaSlug: "steve-jobs",
      initialPersonaName: "史蒂夫·乔布斯 (Steve Jobs)",
      switchCount: 0,
      comparePersonaSlugs: ["steve-jobs", "naval", "paul-graham"],
      question: "我该先做产品还是先找用户？",
      messages: [
        {
          id: "cmp-1",
          role: "advisor",
          text: "先明确你到底在验证什么。",
          personaSlug: "steve-jobs",
          personaName: "史蒂夫·乔布斯 (Steve Jobs)",
        },
      ],
    });

    expect(readChatHistory()[0]).toMatchObject({
      mode: "compare",
      href: expect.stringContaining("/compare?history="),
      comparePersonaSlugs: ["steve-jobs", "naval", "paul-graham"],
      question: "我该先做产品还是先找用户？",
    });
  });

  it("exposes the latest history item in the homepage recent list even after it ended", () => {
    window.localStorage.setItem(
      "ai-consult-chat-history",
      JSON.stringify([
        {
          id: "sess_1",
          title: "第一个问题",
          personaSlug: "steve-jobs",
          personaName: "Steve Jobs",
          updatedAt: "2026-04-30T08:00:00Z",
          href: "/chat?persona=steve-jobs&history=sess_1",
          messages: [],
        },
        {
          id: "sess_2",
          title: "第二个问题",
          personaSlug: "naval",
          personaName: "Naval Ravikant",
          updatedAt: "2026-04-30T09:00:00Z",
          endedAt: "2026-04-30T09:00:00Z",
          href: "/chat?persona=naval&history=sess_2",
          messages: [],
        },
      ]),
    );

    expect(readRecentSessions()).toEqual([
      expect.objectContaining({
        title: "第二个问题",
        endedAt: "2026-04-30T09:00:00Z",
      }),
    ]);
  });

  it("formats session dates down to year-month-day", () => {
    expect(formatSessionDate("2026-04-30T07:32:12.274Z")).toBe("2026-04-30");
  });

  it("preserves archived advisor labels in recent sessions", () => {
    window.localStorage.setItem(
      "ai-consult-chat-history",
      JSON.stringify([
        {
          id: "sess_1",
          title: "我还想继续问段永平",
          personaSlug: "duan-yongping",
          personaName: "段永平",
          updatedAt: "2026-04-30T07:32:12.274Z",
          href: "/chat?persona=duan-yongping&history=sess_1",
          messages: [],
        },
      ]),
    );

    markPersonaArchivedInHistory("duan-yongping", "段永平");

    expect(readChatHistory()[0]).toMatchObject({
      personaName: "已删除顾问（原：段永平）",
      personaLifecycleState: "archived",
      href: "/chat?persona=duan-yongping&history=sess_1",
    });
    expect(readRecentSessions()[0]).toMatchObject({
      personaName: "已删除顾问（原：段永平）",
      personaLifecycleState: "archived",
    });
  });

  it("removes one session and clears all history", () => {
    window.localStorage.setItem(
      "ai-consult-chat-history",
      JSON.stringify([
        {
          id: "sess_1",
          title: "问题一",
          personaSlug: "steve-jobs",
          personaName: "Steve Jobs",
          updatedAt: "2026-04-30T00:00:00Z",
          href: "/chat?persona=steve-jobs&history=sess_1",
          messages: [],
        },
        {
          id: "sess_2",
          title: "问题二",
          personaSlug: "naval",
          personaName: "Naval Ravikant",
          updatedAt: "2026-04-30T00:10:00Z",
          href: "/chat?persona=naval&history=sess_2",
          messages: [],
        },
      ]),
    );

    removeChatSession("sess_1");
    expect(readChatHistory()).toHaveLength(1);
    expect(readChatHistory()[0].title).toBe("问题二");

    clearChatHistory();
    expect(readChatHistory()).toEqual([]);
  });
});
