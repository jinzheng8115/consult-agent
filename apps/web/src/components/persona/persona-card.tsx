type PersonaCardProps = {
  href: string;
  name: string;
  summary: string;
};

export function renderPersonaCard({
  href,
  name,
  summary,
}: PersonaCardProps): string {
  return [
    `      <article data-persona-card="true">`,
    `        <a href="${href}" aria-label="${name} persona">`,
    `          <h3>${name}</h3>`,
    `          <p>${summary}</p>`,
    "        </a>",
    "      </article>",
  ].join("\n");
}
