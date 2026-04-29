// @vitest-environment jsdom
import React from "react";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { FavoriteButton } from "./favorite-button";

afterEach(() => {
  cleanup();
});

describe("FavoriteButton", () => {
  it("supports uncontrolled toggling and notifies callers", () => {
    const onToggle = vi.fn();

    render(<FavoriteButton defaultFavorite={false} onToggle={onToggle} />);

    fireEvent.click(screen.getByRole("button", { name: "Add to favorites" }));

    expect(screen.getByRole("button", { name: "Favorited" })).toBeTruthy();
    expect(onToggle).toHaveBeenCalledWith(true);
  });

  it("supports controlled favorite state", () => {
    const onToggle = vi.fn();
    const { rerender } = render(
      <FavoriteButton isFavorite={true} onToggle={onToggle} />,
    );

    expect(screen.getByRole("button", { name: "Favorited" })).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: "Favorited" }));

    expect(onToggle).toHaveBeenCalledWith(false);

    rerender(<FavoriteButton isFavorite={false} onToggle={onToggle} />);

    expect(screen.getByRole("button", { name: "Add to favorites" })).toBeTruthy();
  });
});
