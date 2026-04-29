// @vitest-environment jsdom
import React from "react";
import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import ComparePage from "./page";

describe("ComparePage", () => {
  it("renders a compare workspace with advisor answers", async () => {
    const question = "我该怎么比较不同顾问的建议？";

    render(
      await ComparePage({
        searchParams: Promise.resolve({
          q: question,
        }),
      }),
    );

    expect(screen.getByRole("heading", { name: "让几位顾问一起看看" })).toBeTruthy();
    expect(screen.getByText("同一个问题，几位顾问会从不同角度回应你。")).toBeTruthy();
    expect(screen.getByDisplayValue(question)).toBeTruthy();
    const list = screen.getByRole("list", { name: "顾问会诊结果" });
    expect(within(list).getAllByRole("listitem").length).toBeGreaterThanOrEqual(2);
    expect(screen.getAllByRole("link", { name: /继续和 .* 深聊/ }).length).toBeGreaterThanOrEqual(1);
    expect(
      screen
        .getByRole("link", { name: "继续和 Steve Jobs 深聊" })
        .getAttribute("href"),
    ).toContain(
      `/chat?persona=steve-jobs&q=${encodeURIComponent(question)}`,
    );
  });
});
