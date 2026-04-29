// @vitest-environment jsdom
import React from "react";
import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import ChatPage from "./page";

describe("ChatPage", () => {
  it("renders the chat shell with contract-shaped compare data", () => {
    const { container } = render(<ChatPage />);

    expect(
      screen.getByPlaceholderText("Continue the conversation..."),
    ).toBeTruthy();
    expect(
      screen.getByRole("link", { name: "Compare advisors" }).getAttribute("href"),
    ).toBe("/compare");
    expect(
      screen.getByRole("heading", {
        level: 2,
        name: "Same question, different minds",
      }),
    ).toBeTruthy();

    const compareSection = screen
      .getByRole("heading", {
        level: 2,
        name: "Same question, different minds",
      })
      .closest("section");

    expect(compareSection).toBeTruthy();

    const compareList = within(compareSection as HTMLElement).getByRole("list", {
      name: "Advisor comparison responses",
    });
    const compareItems = within(compareList).getAllByRole("listitem");

    expect(compareItems).toHaveLength(2);
    expect(within(compareItems[0] as HTMLElement).getByText("Steve Jobs")).toBeTruthy();
    expect(
      within(compareItems[1] as HTMLElement).getByText("Naval Ravikant"),
    ).toBeTruthy();

    expect(
      container.querySelector('[data-message-id="cmp-steve-jobs-001"]'),
    ).toBeTruthy();
    expect(
      container.querySelector('[data-persona-slug="steve-jobs"]'),
    ).toBeTruthy();
    expect(container.querySelector('[data-mode="single_persona"]')).toBeTruthy();
  });
});
