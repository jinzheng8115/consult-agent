// @vitest-environment jsdom
import React from "react";
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

vi.mock("../../lib/api", async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../lib/api")>();

  return {
    ...actual,
    compareAdvisorAnswers: vi.fn(),
  };
});

import ComparePage from "./page";
import { compareAdvisorAnswers } from "../../lib/api";

function buildItems(question: string) {
  return [
    {
      id: "cmp-steve-jobs-1",
      personaSlug: "steve-jobs",
      displayName: "Steve Jobs",
      message: `Steve 对这个问题的看法：${question}`,
    },
    {
      id: "cmp-naval-2",
      personaSlug: "naval",
      displayName: "Naval Ravikant",
      message: `Naval 对这个问题的看法：${question}`,
    },
    {
      id: "cmp-paul-graham-3",
      personaSlug: "paul-graham",
      displayName: "Paul Graham",
      message: `Paul 对这个问题的看法：${question}`,
    },
  ];
}

function createDeferred<T>() {
  let resolve!: (value: T) => void;
  let reject!: (reason?: unknown) => void;
  const promise = new Promise<T>((res, rej) => {
    resolve = res;
    reject = rej;
  });

  return { promise, resolve, reject };
}

describe("ComparePage", () => {
  afterEach(() => {
    cleanup();
    vi.clearAllMocks();
  });

  it("renders the Chinese compare workspace and keeps submitted question semantics stable", async () => {
    const initialQuestion = "我该怎么比较不同顾问的建议？";
    const nextQuestion = "我现在应该先看哪个角度？";

    vi.mocked(compareAdvisorAnswers)
      .mockResolvedValueOnce(buildItems(initialQuestion))
      .mockResolvedValueOnce(buildItems(nextQuestion));

    render(
      await ComparePage({
        searchParams: Promise.resolve({
          q: initialQuestion,
        }),
      }),
    );

    expect(screen.getByRole("heading", { name: "让几位顾问一起看看" })).toBeTruthy();
    expect(screen.getByText("同一个问题，几位顾问会从不同角度回应你。")).toBeTruthy();
    expect(screen.getByDisplayValue(initialQuestion)).toBeTruthy();
    expect(screen.getByText(`你正在讨论：${initialQuestion}`)).toBeTruthy();

    const list = screen.getByRole("list", { name: "顾问会诊结果" });
    expect(within(list).getAllByRole("listitem").length).toBeGreaterThanOrEqual(2);
    expect(screen.getAllByRole("link", { name: /继续和 .* 深聊/ }).length).toBeGreaterThanOrEqual(1);
    expect(
      screen.getByRole("link", { name: "继续和 Steve Jobs 深聊" }).getAttribute("href"),
    ).toContain(`/chat?persona=steve-jobs&q=${encodeURIComponent(initialQuestion)}`);

    fireEvent.change(screen.getByRole("textbox", { name: "多顾问问题" }), {
      target: { value: nextQuestion },
    });

    expect(screen.getByDisplayValue(nextQuestion)).toBeTruthy();
    expect(screen.getByText(`你正在讨论：${initialQuestion}`)).toBeTruthy();
    expect(
      screen.getByRole("link", { name: "继续和 Steve Jobs 深聊" }).getAttribute("href"),
    ).toContain(`/chat?persona=steve-jobs&q=${encodeURIComponent(initialQuestion)}`);

    fireEvent.click(screen.getByRole("button", { name: "开始会诊" }));

    await waitFor(() => {
      expect(compareAdvisorAnswers).toHaveBeenLastCalledWith(nextQuestion, [
        "steve-jobs",
        "naval",
        "paul-graham",
      ]);
    });
    await waitFor(() => {
      expect(screen.getByText(`你正在讨论：${nextQuestion}`)).toBeTruthy();
    });
    expect(
      screen.getByRole("link", { name: "继续和 Steve Jobs 深聊" }).getAttribute("href"),
    ).toContain(`/chat?persona=steve-jobs&q=${encodeURIComponent(nextQuestion)}`);
    expect(screen.getByText(`Steve 对这个问题的看法：${nextQuestion}`)).toBeTruthy();
  });

  it("normalizes an empty server question to the default Chinese prompt", async () => {
    vi.mocked(compareAdvisorAnswers).mockResolvedValueOnce(
      buildItems("我现在最该想清楚的是什么？"),
    );

    render(
      await ComparePage({
        searchParams: Promise.resolve({
          q: "   ",
        }),
      }),
    );

    await waitFor(() => {
      expect(compareAdvisorAnswers).toHaveBeenCalledWith("我现在最该想清楚的是什么？", [
        "steve-jobs",
        "naval",
        "paul-graham",
      ]);
    });
    expect(screen.getByDisplayValue("我现在最该想清楚的是什么？")).toBeTruthy();
  });

  it("shows a Chinese error and keeps the last successful result semantics when compare fails", async () => {
    const initialQuestion = "我该怎么比较不同顾问的建议？";
    const failedQuestion = "帮我换个角度再看一遍。";

    vi.mocked(compareAdvisorAnswers)
      .mockResolvedValueOnce(buildItems(initialQuestion))
      .mockRejectedValueOnce(new Error("network error"));

    render(
      await ComparePage({
        searchParams: Promise.resolve({
          q: initialQuestion,
        }),
      }),
    );

    fireEvent.change(screen.getByRole("textbox", { name: "多顾问问题" }), {
      target: { value: failedQuestion },
    });
    fireEvent.click(screen.getByRole("button", { name: "开始会诊" }));

    await waitFor(() => {
      expect(screen.getByRole("alert")).toBeTruthy();
    });
    expect(screen.getByText("这次会诊没有成功，你可以再试一次。")).toBeTruthy();
    expect(screen.getByDisplayValue(failedQuestion)).toBeTruthy();
    expect(screen.getByText(`你正在讨论：${initialQuestion}`)).toBeTruthy();
    expect(
      screen.getByRole("link", { name: "继续和 Steve Jobs 深聊" }).getAttribute("href"),
    ).toContain(`/chat?persona=steve-jobs&q=${encodeURIComponent(initialQuestion)}`);
  });

  it("disables repeat submit while pending", async () => {
    const initialQuestion = "我该怎么比较不同顾问的建议？";
    const deferred = createDeferred<ReturnType<typeof buildItems>>();

    vi.mocked(compareAdvisorAnswers)
      .mockResolvedValueOnce(buildItems(initialQuestion))
      .mockReturnValueOnce(deferred.promise);

    render(
      await ComparePage({
        searchParams: Promise.resolve({
          q: initialQuestion,
        }),
      }),
    );

    fireEvent.change(screen.getByRole("textbox", { name: "多顾问问题" }), {
      target: { value: "我应该怎么排序这些建议？" },
    });
    fireEvent.click(screen.getByRole("button", { name: "开始会诊" }));

    await waitFor(() => {
      expect(
        screen.getByRole("button", { name: "顾问们正在整理…" }).hasAttribute("disabled"),
      ).toBe(true);
    });
    fireEvent.click(screen.getByRole("button", { name: "顾问们正在整理…" }));
    expect(compareAdvisorAnswers).toHaveBeenCalledTimes(2);

    deferred.resolve(buildItems("我应该怎么排序这些建议？"));

    await waitFor(() => {
      expect(screen.getByRole("button", { name: "开始会诊" })).toBeTruthy();
    });
  });
});
