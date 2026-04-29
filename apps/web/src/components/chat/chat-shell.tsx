import React from "react";

type ChatShellProps = {
  compareCtaLabel: string;
  compareHref: string;
  compareSection?: React.ReactNode;
  inputPlaceholder: string;
};

export function ChatShell({
  compareCtaLabel,
  compareHref,
  compareSection,
  inputPlaceholder,
}: ChatShellProps) {
  return (
    <main data-chat-shell="true">
      <section aria-label="Advisor chat">
        <form aria-label="Continue conversation form">
          <input
            type="text"
            placeholder={inputPlaceholder}
            aria-label={inputPlaceholder}
          />
        </form>
        <a href={compareHref}>{compareCtaLabel}</a>
      </section>
      {compareSection}
    </main>
  );
}
