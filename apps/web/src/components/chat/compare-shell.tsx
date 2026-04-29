import React from "react";

import { MessageCard, type CompareMessageItem } from "./message-card";

type CompareShellProps = {
  items: CompareMessageItem[];
  listLabel: string;
  title: string;
};

export function CompareShell({ items, listLabel, title }: CompareShellProps) {
  return (
    <section aria-labelledby="compare-shell-title">
      <h2 id="compare-shell-title">{title}</h2>
      <ul aria-label={listLabel} data-compare-count={items.length}>
        {items.map((item) => (
          <li key={item.id}>
            <MessageCard item={item} />
          </li>
        ))}
      </ul>
    </section>
  );
}
