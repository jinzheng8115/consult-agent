import React from "react";

export type CompareMessageItem = {
  id: string;
  personaSlug: string;
  displayName: string;
  message: string;
};

export type MessageCardProps = {
  item: CompareMessageItem;
};

export function MessageCard({ item }: MessageCardProps) {
  const titleId = `${item.id}-title`;

  return (
    <article
      aria-labelledby={titleId}
      data-message-id={item.id}
      data-persona-slug={item.personaSlug}
    >
      <h3 id={titleId}>{item.displayName}</h3>
      <p>{item.message}</p>
    </article>
  );
}
