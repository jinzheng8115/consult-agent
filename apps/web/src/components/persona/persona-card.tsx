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
      <a href={href} aria-label={`${name} persona`}>
        <h3>{name}</h3>
        <p>{summary}</p>
      </a>
    </article>
  );
}
