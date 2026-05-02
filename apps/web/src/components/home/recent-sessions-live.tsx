"use client";

import React, { useEffect, useState } from "react";

import type { SessionSummary } from "../../lib/api";
import {
  CHAT_HISTORY_UPDATED_EVENT,
  hasPersistedChatHistory,
  mergeRecentSessions,
  readRecentSessions,
  type RecentSessionRecord,
} from "../../lib/recent-sessions";
import { RecentSessions } from "./recent-sessions";

type RecentSessionsLiveProps = {
  initialItems: SessionSummary[];
};

function withFallbackHref(items: SessionSummary[]): RecentSessionRecord[] {
  return items.slice(0, 1).map((item) => ({
    ...item,
    endedAt: undefined,
    href: `/chat?q=${encodeURIComponent(item.title)}`,
  }));
}

export function RecentSessionsLive({
  initialItems,
}: RecentSessionsLiveProps) {
  const [items, setItems] = useState<RecentSessionRecord[]>(() =>
    withFallbackHref(initialItems),
  );

  useEffect(() => {
    function refreshItems() {
      const localItems = readRecentSessions();
      if (hasPersistedChatHistory()) {
        setItems(localItems);
        return;
      }

      setItems(mergeRecentSessions(withFallbackHref(initialItems), localItems));
    }

    refreshItems();
    window.addEventListener("focus", refreshItems);
    window.addEventListener("storage", refreshItems);
    window.addEventListener(CHAT_HISTORY_UPDATED_EVENT, refreshItems);
    document.addEventListener("visibilitychange", refreshItems);

    return () => {
      window.removeEventListener("focus", refreshItems);
      window.removeEventListener("storage", refreshItems);
      window.removeEventListener(CHAT_HISTORY_UPDATED_EVENT, refreshItems);
      document.removeEventListener("visibilitychange", refreshItems);
    };
  }, [initialItems]);

  if (!items.length) {
    return null;
  }

  return <RecentSessions items={items} />;
}
