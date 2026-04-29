import React from "react";

type CompareShellProps = {
  children?: React.ReactNode;
  title: string;
};

export function CompareShell({ children, title }: CompareShellProps) {
  return (
    <section aria-labelledby="compare-shell-title">
      <h2 id="compare-shell-title">{title}</h2>
      <div data-compare-shell="true">{children}</div>
    </section>
  );
}
