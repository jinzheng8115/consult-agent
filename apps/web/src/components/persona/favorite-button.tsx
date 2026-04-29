"use client";

import { useState } from "react";

type FavoriteButtonProps = {
  initialFavorite?: boolean;
  onToggle?: (isFavorite: boolean) => void;
};

export function FavoriteButton({
  initialFavorite = false,
  onToggle,
}: FavoriteButtonProps) {
  const [isFavorite, setIsFavorite] = useState(initialFavorite);

  function handleClick() {
    setIsFavorite((currentValue) => {
      const nextValue = !currentValue;
      onToggle?.(nextValue);
      return nextValue;
    });
  }

  return (
    <button aria-pressed={isFavorite} onClick={handleClick} type="button">
      {isFavorite ? "Favorited" : "Add to favorites"}
    </button>
  );
}
