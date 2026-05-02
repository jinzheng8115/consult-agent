import React from "react";

export type PersonaCardProps = {
  href: string;
  name: string;
  summary: string;
};

export function PersonaCard({
  href,
  name,
  summary,
}: PersonaCardProps) {
  return (
    <article data-persona-card="true">
      <a href={href} aria-label={`打开顾问 ${name}`}>
        <p className="persona-kicker">顾问</p>
        <h3>{name}</h3>
        <p>{summary}</p>
        <span className="persona-card-cta">看看这位顾问怎么想</span>
      </a>
    </article>
  );
}
