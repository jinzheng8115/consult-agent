"use client";

import { useState } from "react";

type FavoriteButtonProps = {
  defaultFavorite?: boolean;
  isFavorite?: boolean;
  onToggle?: (isFavorite: boolean) => void;
};

export function FavoriteButton({
  defaultFavorite = false,
  isFavorite,
  onToggle,
}: FavoriteButtonProps) {
  const [uncontrolledFavorite, setUncontrolledFavorite] = useState(defaultFavorite);
  const favoriteValue = isFavorite ?? uncontrolledFavorite;
  const isControlled = typeof isFavorite === "boolean";

  function handleClick() {
    const nextValue = !favoriteValue;
    if (!isControlled) {
      setUncontrolledFavorite(nextValue);
    }
    onToggle?.(nextValue);
  }

  return (
    <button aria-pressed={favoriteValue} onClick={handleClick} type="button">
      {favoriteValue ? "Favorited" : "Add to favorites"}
    </button>
  );
}
