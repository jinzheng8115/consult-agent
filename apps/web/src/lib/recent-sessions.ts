"use client";

import type { SessionSummary } from "./api";

const STORAGE_KEY = "ai-consult-chat-history";
const LEGACY_STORAGE_KEY = "nuwa-chat-history";
const MAX_RECENT_SESSIONS = 1;
export const CHAT_HISTORY_UPDATED_EVENT = "ai-consult:chat-history-updated";

export type StoredChatMessage = {
  id: string;
  role: "user" | "advisor" | "system";
  text: string;
  model?: string;
  kind?: "handoff" | "suggestion";
  personaSlug?: string;
  personaName?: string;
  previousPersonaSlug?: string;
  previousPersonaName?: string;
};

export type ChatHistoryRecord = {
  id: string;
  mode?: "chat" | "compare";
  title: string;
  question?: string;
  routeMode?: "locked" | "adaptive";
  personaSlug: string;
  personaName: string;
  personaLifecycleState?: "active" | "archived";
  initialPersonaSlug?: string;
  initialPersonaName?: string;
  initialPersonaLifecycleState?: "active" | "archived";
  switchCount?: number;
  comparePersonaSlugs?: string[];
  updatedAt: string;
  endedAt?: string;
  href: string;
  messages: StoredChatMessage[];
};

export type RecentSessionRecord = SessionSummary & {
  endedAt?: string;
  href?: string;
  mode?: "chat" | "compare";
  personaSlug?: string;
  personaName?: string;
  personaLifecycleState?: "active" | "archived";
};

function canUseStorage() {
  return typeof window !== "undefined" && typeof window.localStorage !== "undefined";
}

export function hasPersistedChatHistory() {
  if (!canUseStorage()) {
    return false;
  }

  return (
    window.localStorage.getItem(STORAGE_KEY) !== null ||
    window.localStorage.getItem(LEGACY_STORAGE_KEY) !== null
  );
}

function normalizeSessionTitle(title: string) {
  return title.trim().replace(/\s+/g, " ").slice(0, 36);
}

function buildSessionHref(
  id: string,
  personaSlug: string,
  mode: "chat" | "compare" = "chat",
) {
  if (mode === "compare") {
    return `/compare?history=${encodeURIComponent(id)}`;
  }

  return `/chat?persona=${encodeURIComponent(personaSlug)}&history=${encodeURIComponent(id)}`;
}

function buildArchivedPersonaLabel(personaName: string) {
  const normalized = personaName.trim() || "这位顾问";
  if (normalized.startsWith("已删除顾问（原：")) {
    return normalized;
  }

  return `已删除顾问（原：${normalized}）`;
}

function toRecentSessionRecord(item: ChatHistoryRecord): RecentSessionRecord {
  return {
    id: item.id,
    title: item.title,
    updatedAt: item.updatedAt,
    endedAt: item.endedAt,
    href: item.href,
    mode: item.mode,
    personaSlug: item.personaSlug,
    personaName: item.personaName,
    personaLifecycleState: item.personaLifecycleState,
  };
}

export function formatSessionDate(dateTime: string) {
  const value = new Date(dateTime);
  if (Number.isNaN(value.getTime())) {
    return dateTime.slice(0, 10);
  }

  return value.toISOString().slice(0, 10);
}

export function readChatHistory(): ChatHistoryRecord[] {
  if (!canUseStorage()) {
    return [];
  }

  try {
    const raw =
      window.localStorage.getItem(STORAGE_KEY) ??
      window.localStorage.getItem(LEGACY_STORAGE_KEY);
    if (!raw) {
      return [];
    }

    const parsed = JSON.parse(raw) as ChatHistoryRecord[];
    if (!Array.isArray(parsed)) {
      return [];
    }
    if (
      window.localStorage.getItem(STORAGE_KEY) === null &&
      window.localStorage.getItem(LEGACY_STORAGE_KEY) !== null
    ) {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(parsed));
    }
    return parsed.map((item) => {
      const nextItem = { ...item };
      if (nextItem.personaLifecycleState === "archived") {
        nextItem.personaName = buildArchivedPersonaLabel(nextItem.personaName);
      }
      if (nextItem.initialPersonaLifecycleState === "archived" && nextItem.initialPersonaName) {
        nextItem.initialPersonaName = buildArchivedPersonaLabel(nextItem.initialPersonaName);
      }
      return nextItem;
    });
  } catch {
    return [];
  }
}

function writeChatHistory(items: ChatHistoryRecord[]) {
  if (!canUseStorage()) {
    return;
  }

  window.localStorage.setItem(STORAGE_KEY, JSON.stringify(items));
  window.localStorage.removeItem(LEGACY_STORAGE_KEY);
  window.dispatchEvent(new CustomEvent(CHAT_HISTORY_UPDATED_EVENT));
}

export function readChatSession(sessionId: string) {
  return readChatHistory().find((item) => item.id === sessionId) ?? null;
}

export function removeChatSession(sessionId: string) {
  const nextItems = readChatHistory().filter((item) => item.id !== sessionId);
  writeChatHistory(nextItems);
}

export function clearChatHistory() {
  writeChatHistory([]);
}

export function readRecentSessions(): RecentSessionRecord[] {
  return readChatHistory()
    .sort((left, right) => right.updatedAt.localeCompare(left.updatedAt))
    .slice(0, MAX_RECENT_SESSIONS)
    .map(toRecentSessionRecord);
}

export function mergeRecentSessions(
  initialItems: RecentSessionRecord[],
  localItems: RecentSessionRecord[],
) {
  const merged = [...localItems, ...initialItems];
  const byKey = new Map<string, RecentSessionRecord>();

  for (const item of merged) {
    const key = item.href ?? item.id;
    if (!byKey.has(key)) {
      byKey.set(key, item);
    }
  }

  return [...byKey.values()]
    .sort((left, right) => right.updatedAt.localeCompare(left.updatedAt))
    .slice(0, MAX_RECENT_SESSIONS);
}

export function buildRecentSessionRecord(input: {
  mode?: "chat" | "compare";
  routeMode?: "locked" | "adaptive";
  personaSlug: string;
  personaName: string;
  personaLifecycleState?: "active" | "archived";
  initialPersonaSlug?: string;
  initialPersonaName?: string;
  initialPersonaLifecycleState?: "active" | "archived";
  comparePersonaSlugs?: string[];
  question: string;
  title?: string;
}): ChatHistoryRecord {
  const question = input.question.trim();
  const title = normalizeSessionTitle(input.title ?? question);
  const id = `chat-${Date.now()}`;

  return {
    id,
    mode: input.mode ?? "chat",
    title,
    question,
    routeMode: input.routeMode ?? "adaptive",
    personaSlug: input.personaSlug,
    personaName: input.personaName,
    personaLifecycleState: input.personaLifecycleState ?? "active",
    initialPersonaSlug: input.initialPersonaSlug ?? input.personaSlug,
    initialPersonaName: input.initialPersonaName ?? input.personaName,
    initialPersonaLifecycleState: input.initialPersonaLifecycleState ?? "active",
    switchCount: 0,
    comparePersonaSlugs: input.comparePersonaSlugs,
    updatedAt: new Date().toISOString(),
    href: buildSessionHref(id, input.personaSlug, input.mode),
    messages: [] as StoredChatMessage[],
  };
}

export function upsertChatSession(input: {
  sessionId?: string;
  mode?: "chat" | "compare";
  routeMode: "locked" | "adaptive";
  personaSlug: string;
  personaName: string;
  personaLifecycleState?: "active" | "archived";
  initialPersonaSlug: string;
  initialPersonaName: string;
  initialPersonaLifecycleState?: "active" | "archived";
  switchCount: number;
  comparePersonaSlugs?: string[];
  question: string;
  title?: string;
  messages: StoredChatMessage[];
}) {
  const existingItems = readChatHistory();
  const now = new Date().toISOString();
  const existing =
    (input.sessionId
      ? existingItems.find((item) => item.id === input.sessionId)
      : null) ?? null;

  const nextRecord = existing ?? buildRecentSessionRecord(input);
  nextRecord.mode = input.mode ?? existing?.mode ?? "chat";
  nextRecord.title = existing?.title ?? normalizeSessionTitle(input.title ?? input.question);
  nextRecord.question = input.question;
  nextRecord.routeMode = input.routeMode;
  nextRecord.personaSlug = input.personaSlug;
  nextRecord.personaName = input.personaName;
  nextRecord.personaLifecycleState = input.personaLifecycleState ?? existing?.personaLifecycleState ?? "active";
  nextRecord.initialPersonaSlug = input.initialPersonaSlug;
  nextRecord.initialPersonaName = input.initialPersonaName;
  nextRecord.initialPersonaLifecycleState =
    input.initialPersonaLifecycleState ?? existing?.initialPersonaLifecycleState ?? "active";
  nextRecord.switchCount = input.switchCount;
  nextRecord.comparePersonaSlugs = input.comparePersonaSlugs ?? existing?.comparePersonaSlugs;
  nextRecord.updatedAt = now;
  nextRecord.endedAt = undefined;
  nextRecord.href = buildSessionHref(
    nextRecord.id,
    input.personaSlug,
    nextRecord.mode ?? "chat",
  );
  nextRecord.messages = input.messages;

  const nextItems = [nextRecord, ...existingItems.filter((item) => item.id !== nextRecord.id)]
    .sort((left, right) => right.updatedAt.localeCompare(left.updatedAt));
  writeChatHistory(nextItems);

  return nextRecord.id;
}

export function markPersonaArchivedInHistory(personaSlug: string, personaName: string) {
  const items = readChatHistory();
  if (!items.length) {
    return;
  }

  const archivedLabel = buildArchivedPersonaLabel(personaName);
  let didChange = false;
  const nextItems = items.map((item) => {
    const nextItem = { ...item };
    if (nextItem.personaSlug === personaSlug) {
      nextItem.personaName = archivedLabel;
      nextItem.personaLifecycleState = "archived";
      didChange = true;
    }
    if (nextItem.initialPersonaSlug === personaSlug) {
      nextItem.initialPersonaName = archivedLabel;
      nextItem.initialPersonaLifecycleState = "archived";
      didChange = true;
    }
    return nextItem;
  });

  if (didChange) {
    writeChatHistory(nextItems);
  }
}

export function endChatSession(sessionId: string) {
  const items = readChatHistory();
  const target = items.find((item) => item.id === sessionId);
  if (!target) {
    return;
  }

  target.endedAt = new Date().toISOString();
  target.updatedAt = target.endedAt;
  writeChatHistory(
    items.sort((left, right) => right.updatedAt.localeCompare(left.updatedAt)),
  );
}
