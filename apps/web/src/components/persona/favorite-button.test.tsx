// @vitest-environment jsdom
import React from "react";
import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { FavoriteButton } from "./favorite-button";

describe("FavoriteButton", () => {
  it("accepts an initial favorite state and reports toggle results", () => {
    const onToggle = vi.fn();

    render(<FavoriteButton initialFavorite={true} onToggle={onToggle} />);

    const button = screen.getByRole("button", { name: "Favorited" });

    expect(button).toBeTruthy();

    fireEvent.click(button);
    expect(onToggle).toHaveBeenNthCalledWith(1, false);
    expect(
      screen.getByRole("button", { name: "Add to favorites" }),
    ).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: "Add to favorites" }));
    expect(onToggle).toHaveBeenNthCalledWith(2, true);
    expect(screen.getByRole("button", { name: "Favorited" })).toBeTruthy();
  });
});
