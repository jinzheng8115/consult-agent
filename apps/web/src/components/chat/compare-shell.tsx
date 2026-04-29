import React from "react";

import { MessageCard, type CompareMessageItem } from "./message-card";

type CompareShellProps = {
  items: CompareMessageItem[];
  listLabel: string;
  question?: string;
  title: string;
};

export function CompareShell({
  items,
  listLabel,
  question,
  title,
}: CompareShellProps) {
  return (
    <section
      aria-labelledby="compare-shell-title"
      className="compare-results"
    >
      <div className="section-heading">
        <h2 id="compare-shell-title">{title}</h2>
        {question ? <p className="question-strip">你正在讨论：{question}</p> : null}
      </div>
      <ul
        aria-label={listLabel}
        className="compare-list"
        data-compare-count={items.length}
      >
        {items.map((item) => (
          <li key={item.id}>
            <MessageCard item={item} question={question} />
          </li>
        ))}
      </ul>
    </section>
  );
}
