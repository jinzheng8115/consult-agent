import React from "react";

export type CompareMessageItem = {
  id: string;
  personaSlug: string;
  displayName: string;
  message: string;
};

export type MessageCardProps = {
  item: CompareMessageItem;
  question?: string;
};

export function MessageCard({ item, question }: MessageCardProps) {
  const titleId = `${item.id}-title`;
  const continueHref = question
    ? `/chat?persona=${item.personaSlug}&q=${encodeURIComponent(question)}`
    : `/chat?persona=${item.personaSlug}`;

  return (
    <article
      aria-labelledby={titleId}
      className="compare-card"
      data-message-id={item.id}
      data-persona-slug={item.personaSlug}
    >
      <p className="persona-kicker">顾问视角</p>
      <h3 id={titleId}>{item.displayName}</h3>
      <p>{item.message}</p>
      <a href={continueHref}>继续和 {item.displayName} 深聊</a>
    </article>
  );
}
