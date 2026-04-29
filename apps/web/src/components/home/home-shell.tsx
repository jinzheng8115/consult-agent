type HomeShellProps = {
  ctas: {
    href: string;
    label: string;
  }[];
  featuredPersonasMarkup: string;
  title: string;
};

export function renderHomeShell({
  ctas,
  featuredPersonasMarkup,
  title,
}: HomeShellProps): string {
  const ctaMarkup = ctas
    .map(
      ({ href, label }) =>
        `      <a href="${href}" role="link">${label}</a>`,
    )
    .join("\n");

  return [
    '<main data-home-shell="true">',
    `  <section aria-label="hero">`,
    `    <h1>${title}</h1>`,
    '    <form aria-label="Ask a question form">',
    '      <input type="text" placeholder="Ask a question..." aria-label="Ask a question..." />',
    "    </form>",
    '    <nav aria-label="Primary actions">',
    ctaMarkup,
    "    </nav>",
    "  </section>",
    '  <section aria-labelledby="featured-personas-title">',
    '    <h2 id="featured-personas-title">Featured personas</h2>',
    `    <div data-featured-personas="true">\n${featuredPersonasMarkup}\n    </div>`,
    "  </section>",
    "</main>",
  ].join("\n");
}
