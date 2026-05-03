import React from "react";

import { MarkdownMessage } from "./markdown-message";

export type CompareMessageItem = {
  id: string;
  personaSlug: string;
  displayName: string;
  summary: string;
  message: string;
};

export type MessageCardProps = {
  compareSessionId?: string;
  item: CompareMessageItem;
  question?: string;
};

export function MessageCard({ compareSessionId, item, question }: MessageCardProps) {
  const titleId = `${item.id}-title`;
  const continueHref = compareSessionId
    ? `/chat?persona=${item.personaSlug}&compareHistory=${encodeURIComponent(compareSessionId)}&source=compare`
    : question
    ? `/chat?persona=${item.personaSlug}&q=${encodeURIComponent(question)}&source=compare`
    : `/chat?persona=${item.personaSlug}`;
  const shortName = item.displayName.split("（")[0].split(" (")[0].trim();

  return (
    <article
      aria-labelledby={titleId}
      className="compare-card"
      data-message-id={item.id}
      data-persona-slug={item.personaSlug}
    >
      <div className="compare-card-head">
        <p className="persona-kicker">顾问发言</p>
        <h3 id={titleId}>{item.displayName}</h3>
        <p className="compare-card-summary">{item.summary}</p>
      </div>
      <div className="compare-card-content">
        <MarkdownMessage text={item.message} />
      </div>
      <a className="compare-card-cta" href={continueHref}>
        继续和 {shortName} 单聊
      </a>
    </article>
  );
}
