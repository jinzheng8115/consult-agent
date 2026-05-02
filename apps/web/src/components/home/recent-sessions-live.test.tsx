// @vitest-environment jsdom
import React from "react";
import { render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";

import { RecentSessionsLive } from "./recent-sessions-live";
import { CHAT_HISTORY_UPDATED_EVENT } from "../../lib/recent-sessions";

describe("RecentSessionsLive", () => {
  afterEach(() => {
    window.localStorage.clear();
  });

  it("merges local recent sessions with server items", async () => {
    window.localStorage.setItem(
      "ai-consult-chat-history",
      JSON.stringify([
        {
          id: "sess_local",
          title: "我该不该现在换工作",
          personaSlug: "naval",
          personaName: "Naval Ravikant",
          updatedAt: "2026-04-30T00:00:00Z",
          href: "/chat?persona=naval&history=sess_local",
          messages: [],
        },
      ]),
    );

    render(
      <RecentSessionsLive
        initialItems={[
          {
            id: "sess_1",
            title: "OpenAI vs Anthropic",
            updatedAt: "2026-04-29T00:00:00Z",
          },
        ]}
      />,
    );

    await waitFor(() => {
      expect(screen.getByRole("link", { name: "我该不该现在换工作" })).toBeTruthy();
    });
    expect(screen.queryByRole("link", { name: "OpenAI vs Anthropic" })).toBeNull();
  });

  it("refreshes immediately after the local history changes", async () => {
    render(
      <RecentSessionsLive
        initialItems={[
          {
            id: "sess_1",
            title: "OpenAI vs Anthropic",
            updatedAt: "2026-04-29T00:00:00Z",
          },
        ]}
      />,
    );

    expect(screen.getByRole("link", { name: "OpenAI vs Anthropic" })).toBeTruthy();

    window.localStorage.setItem(
      "ai-consult-chat-history",
      JSON.stringify([
        {
          id: "sess_local",
          title: "最近只保留这一条",
          personaSlug: "naval",
          personaName: "Naval Ravikant",
          updatedAt: "2026-04-30T00:00:00Z",
          href: "/chat?persona=naval&history=sess_local",
          messages: [],
        },
      ]),
    );
    window.dispatchEvent(new CustomEvent(CHAT_HISTORY_UPDATED_EVENT));

    await waitFor(() => {
      expect(screen.getByRole("link", { name: "最近只保留这一条" })).toBeTruthy();
    });
  });

  it("shows the latest local history item even when it has ended", async () => {
    window.localStorage.setItem(
      "ai-consult-chat-history",
      JSON.stringify([
        {
          id: "sess_old",
          title: "旧问题",
          personaSlug: "steve-jobs",
          personaName: "Steve Jobs",
          updatedAt: "2026-04-30T08:00:00Z",
          href: "/chat?persona=steve-jobs&history=sess_old",
          messages: [],
        },
        {
          id: "sess_latest",
          title: "最新结束的问题",
          personaSlug: "naval",
          personaName: "Naval Ravikant",
          updatedAt: "2026-04-30T09:00:00Z",
          endedAt: "2026-04-30T09:00:00Z",
          href: "/chat?persona=naval&history=sess_latest",
          messages: [],
        },
      ]),
    );

    render(
      <RecentSessionsLive
        initialItems={[
          {
            id: "sess_1",
            title: "OpenAI vs Anthropic",
            updatedAt: "2026-04-29T00:00:00Z",
          },
        ]}
      />,
    );

    await waitFor(() => {
      expect(screen.getByRole("link", { name: "最新结束的问题" })).toBeTruthy();
    });
    expect(screen.getByText("已结束")).toBeTruthy();
    expect(screen.queryByRole("link", { name: "旧问题" })).toBeNull();
  });

  it("does not fall back to server items after local history has been cleared", async () => {
    window.localStorage.setItem("ai-consult-chat-history", JSON.stringify([]));

    render(
      <RecentSessionsLive
        initialItems={[
          {
            id: "sess_1",
            title: "OpenAI vs Anthropic",
            updatedAt: "2026-04-29T00:00:00Z",
          },
        ]}
      />,
    );

    await waitFor(() => {
      expect(screen.queryByRole("link", { name: "OpenAI vs Anthropic" })).toBeNull();
    });
  });
});
