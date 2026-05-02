// @vitest-environment jsdom
import React from "react";
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import PersonaDetailPage from "./page";

describe("PersonaDetailPage", () => {
  it("renders persona detail fallback data", async () => {
    render(await PersonaDetailPage({ params: Promise.resolve({ slug: "steve-jobs" }) }));

    expect(
      screen.getByRole("heading", { level: 1, name: "这位顾问是史蒂夫·乔布斯 (Steve Jobs)" }),
    ).toBeTruthy();
    expect(screen.getByRole("link", { name: "现在就和 TA 聊" })).toBeTruthy();
    expect(screen.getByRole("link", { name: "加入多顾问一起看看" })).toBeTruthy();
    expect(screen.getByText("适合这样开场")).toBeTruthy();
    expect(screen.getByRole("heading", { level: 2, name: "回答风格" })).toBeTruthy();
    expect(screen.getByText("更偏第一性原理，重视品味、取舍与关键判断。")).toBeTruthy();
    expect(screen.queryByText("steve-jobs-perspective")).toBeNull();
  });
});
