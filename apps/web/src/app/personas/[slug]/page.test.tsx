// @vitest-environment jsdom
import React from "react";
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import PersonaDetailPage from "./page";

describe("PersonaDetailPage", () => {
  it("renders persona detail fallback data", async () => {
    render(await PersonaDetailPage({ params: Promise.resolve({ slug: "steve-jobs" }) }));

    expect(screen.getByRole("heading", { level: 1, name: "Steve Jobs" })).toBeTruthy();
    expect(screen.getByRole("link", { name: "Start conversation" })).toBeTruthy();
  });
});
