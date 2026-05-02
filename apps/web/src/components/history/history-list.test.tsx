// @vitest-environment jsdom
import React from "react";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { HistoryList } from "./history-list";

describe("HistoryList", () => {
  afterEach(() => {
    cleanup();
    window.localStorage.clear();
    vi.restoreAllMocks();
  });

  it("renders all local chat history items with ended state", () => {
    window.localStorage.setItem(
      "ai-consult-chat-history",
      JSON.stringify([
        {
          id: "sess_2",
          title: "我要不要换个职业方向",
          personaSlug: "naval",
          personaName: "纳瓦尔·拉维坎特 (Naval Ravikant)",
          updatedAt: "2026-04-30T08:00:00Z",
          endedAt: "2026-04-30T08:00:00Z",
          href: "/chat?persona=naval&history=sess_2",
          messages: [],
        },
        {
          id: "sess_1",
          mode: "compare",
          title: "我先做产品还是先找用户",
          personaSlug: "paul-graham",
          personaName: "保罗·格雷厄姆 (Paul Graham)",
          updatedAt: "2026-04-29T08:00:00Z",
          href: "/compare?history=sess_1",
          messages: [],
        },
      ]),
    );

    render(<HistoryList />);

    expect(screen.getByRole("heading", { name: "之前聊过的都在这里" })).toBeTruthy();
    expect(screen.getByRole("button", { name: "清空记录" })).toBeTruthy();
    expect(screen.getAllByRole("button", { name: "删除" })).toHaveLength(2);
    expect(screen.getByRole("link", { name: /我要不要换个职业方向.*2026-04-30.*继续查看/ })).toBeTruthy();
    expect(screen.getByRole("link", { name: /我先做产品还是先找用户.*2026-04-29.*继续查看/ })).toBeTruthy();
  });

  it("deletes a single history item", () => {
    vi.spyOn(window, "confirm").mockReturnValue(true);
    window.localStorage.setItem(
      "ai-consult-chat-history",
      JSON.stringify([
        {
          id: "sess_1",
          title: "我先做产品还是先找用户",
          personaSlug: "paul-graham",
          personaName: "保罗·格雷厄姆 (Paul Graham)",
          updatedAt: "2026-04-29T08:00:00Z",
          href: "/chat?persona=paul-graham&history=sess_1",
          messages: [],
        },
      ]),
    );

    render(<HistoryList />);
    fireEvent.click(screen.getAllByRole("button", { name: "删除" })[0]);

    expect(screen.queryByRole("link", { name: /我先做产品还是先找用户/ })).toBeNull();
    expect(JSON.parse(window.localStorage.getItem("ai-consult-chat-history") ?? "[]")).toEqual([]);
  });

  it("keeps the history item when single delete is not confirmed", () => {
    vi.spyOn(window, "confirm").mockReturnValue(false);
    window.localStorage.setItem(
      "ai-consult-chat-history",
      JSON.stringify([
        {
          id: "sess_1",
          title: "我先做产品还是先找用户",
          personaSlug: "paul-graham",
          personaName: "保罗·格雷厄姆 (Paul Graham)",
          updatedAt: "2026-04-29T08:00:00Z",
          href: "/chat?persona=paul-graham&history=sess_1",
          messages: [],
        },
      ]),
    );

    render(<HistoryList />);
    fireEvent.click(screen.getAllByRole("button", { name: "删除" })[0]);

    expect(screen.getByRole("link", { name: /我先做产品还是先找用户/ })).toBeTruthy();
    expect(JSON.parse(window.localStorage.getItem("ai-consult-chat-history") ?? "[]")).toHaveLength(1);
  });

  it("clears all history items", () => {
    vi.spyOn(window, "confirm").mockReturnValue(true);
    window.localStorage.setItem(
      "ai-consult-chat-history",
      JSON.stringify([
        {
          id: "sess_1",
          title: "我先做产品还是先找用户",
          personaSlug: "paul-graham",
          personaName: "保罗·格雷厄姆 (Paul Graham)",
          updatedAt: "2026-04-29T08:00:00Z",
          href: "/chat?persona=paul-graham&history=sess_1",
          messages: [],
        },
      ]),
    );

    render(<HistoryList />);
    fireEvent.click(screen.getAllByRole("button", { name: "清空记录" })[0]);

    expect(screen.getByText("你还没有历史对话。先去首页提一个问题吧。")).toBeTruthy();
    expect(JSON.parse(window.localStorage.getItem("ai-consult-chat-history") ?? "[]")).toEqual([]);
  });
});
