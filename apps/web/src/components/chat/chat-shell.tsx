import React from "react";

type ChatShellProps = {
  children?: React.ReactNode;
  compareHref: string;
};

export function ChatShell({ children, compareHref }: ChatShellProps) {
  return (
    <main data-chat-shell="true">
      <section aria-label="Advisor chat">
        <form aria-label="Continue conversation form">
          <input
            type="text"
            placeholder="Continue the conversation..."
            aria-label="Continue the conversation..."
          />
        </form>
        <a href={compareHref}>Compare advisors</a>
      </section>
      {children}
    </main>
  );
}
