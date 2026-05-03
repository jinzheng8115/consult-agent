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
    <article className="advisor-card persona-card" data-persona-card="true">
      <a className="advisor-card-main persona-card-link" href={href} aria-label={`打开顾问 ${name}`}>
        <p className="persona-kicker">顾问</p>
        <h3 className="advisor-card-title">{name}</h3>
        <p className="advisor-card-summary">{summary}</p>
        <span className="persona-card-cta">看看这位顾问怎么想</span>
      </a>
    </article>
  );
}
