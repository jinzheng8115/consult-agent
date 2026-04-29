import React from "react";

import { buildChatPayload, type ChatPayload } from "../../lib/api";

type ChatShellProps = {
  compareCtaLabel: string;
  compareHref: string;
  compareSection?: React.ReactNode;
  inputPlaceholder: string;
  payload?: ChatPayload;
};

export function ChatShell({
  compareCtaLabel,
  compareHref,
  compareSection,
  inputPlaceholder,
  payload,
}: ChatShellProps) {
  const chatPayload = buildChatPayload(
    payload ?? {
      mode: "single_persona",
      question: "",
      personaSlugs: ["steve-jobs"],
    },
  );

  return (
    <main data-chat-shell="true" data-mode={chatPayload.mode}>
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
