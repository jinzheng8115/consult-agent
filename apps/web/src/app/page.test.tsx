// @vitest-environment jsdom
import React from "react";
import { fireEvent, render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import HomePage from "./page";

expect.extend({
  toBeInTheDocument(received: unknown) {
    const pass = received instanceof HTMLElement;

    return {
      pass,
      message: () =>
        pass
          ? "expected element not to be in the document"
          : "expected element to be in the document",
    };
  },
});

describe("HomePage", () => {
  it("renders the Chinese companion homepage entry points", async () => {
    render(await HomePage());

    expect(
      screen.getByRole("heading", { name: "先把你现在最想解决的事说出来" }),
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "和一位顾问聊聊" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "让几位顾问一起看看" })).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { name: "今天适合和谁聊聊" }),
    ).toBeInTheDocument();

    const featuredSection = screen
      .getByRole("heading", { level: 2, name: "今天适合和谁聊聊" })
      .closest("section");

    expect(featuredSection).toBeTruthy();
    expect(
      within(featuredSection as HTMLElement).getByRole("heading", {
        level: 3,
        name: "Steve Jobs",
      }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("heading", {
        level: 2,
        name: "继续上次的思路",
      }),
    ).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText("想聊什么"), {
      target: { value: "我现在适合多看几个角度吗？" },
    });
    expect(
      screen.getByRole("link", { name: "和一位顾问聊聊" }).getAttribute("href"),
    ).toBe("/chat?q=%E6%88%91%E7%8E%B0%E5%9C%A8%E9%80%82%E5%90%88%E5%A4%9A%E7%9C%8B%E5%87%A0%E4%B8%AA%E8%A7%92%E5%BA%A6%E5%90%97%EF%BC%9F&persona=steve-jobs");
    expect(
      screen.getByRole("link", { name: "让几位顾问一起看看" }).getAttribute("href"),
    ).toBe(
      "/compare?q=%E6%88%91%E7%8E%B0%E5%9C%A8%E9%80%82%E5%90%88%E5%A4%9A%E7%9C%8B%E5%87%A0%E4%B8%AA%E8%A7%92%E5%BA%A6%E5%90%97%EF%BC%9F",
    );
  });
});
