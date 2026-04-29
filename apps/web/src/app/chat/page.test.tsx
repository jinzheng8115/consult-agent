// @vitest-environment jsdom
import React from "react";
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import ChatPage from "./page";

describe("ChatPage", () => {
  it("renders the single advisor chat shell entry points", () => {
    render(<ChatPage />);

    expect(
      screen.getByPlaceholderText("Continue the conversation..."),
    ).toBeTruthy();
    expect(screen.getByRole("link", { name: "Compare advisors" })).toBeTruthy();
    expect(
      screen.getByRole("heading", {
        level: 2,
        name: "Same question, different minds",
      }),
    ).toBeTruthy();
    expect(screen.getByText("Steve Jobs")).toBeTruthy();
    expect(screen.getByText("Naval Ravikant")).toBeTruthy();
  });
});
