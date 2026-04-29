"use client";

import { useState } from "react";

export function FavoriteButton() {
  const [isFavorite, setIsFavorite] = useState(false);

  return (
    <button onClick={() => setIsFavorite((value) => !value)}>
      {isFavorite ? "Favorited" : "Add to favorites"}
    </button>
  );
}
