import React from "react";

type MarkdownBlock =
  | {
      id: string;
      kind: "paragraph" | "heading";
      text: string;
    }
  | {
      id: string;
      kind: "ordered-list" | "unordered-list";
      items: string[];
    };

function joinWrappedLines(lines: string[]) {
  return lines.reduce((result, line) => {
    const trimmed = line.trim();
    if (!trimmed) {
      return result;
    }

    if (!result) {
      return trimmed;
    }

    if (/[,.;:!?，。；：！？、）】》”’]$/.test(result) || /^[,.;:!?，。；：！？、）】》”’]/.test(trimmed)) {
      return `${result}${trimmed}`;
    }

    return `${result} ${trimmed}`;
  }, "");
}

function parseMarkdownBlocks(text: string): MarkdownBlock[] {
  const blocks: MarkdownBlock[] = [];
  const paragraphLines: string[] = [];
  let activeList:
    | {
        kind: "ordered-list" | "unordered-list";
        items: string[];
      }
    | null = null;

  function flushParagraph() {
    const paragraph = joinWrappedLines(paragraphLines);
    if (paragraph) {
      blocks.push({
        id: `paragraph-${blocks.length}`,
        kind: "paragraph",
        text: paragraph,
      });
    }
    paragraphLines.length = 0;
  }

  function flushList() {
    if (activeList?.items.length) {
      blocks.push({
        id: `${activeList.kind}-${blocks.length}`,
        kind: activeList.kind,
        items: activeList.items,
      });
    }
    activeList = null;
  }

  for (const rawLine of text.replace(/\r\n/g, "\n").split("\n")) {
    const line = rawLine.trim();
    if (!line) {
      flushParagraph();
      flushList();
      continue;
    }

    const headingMatch = line.match(/^#{1,6}\s+(.+)$/);
    if (headingMatch) {
      flushParagraph();
      flushList();
      blocks.push({
        id: `heading-${blocks.length}`,
        kind: "heading",
        text: headingMatch[1].trim(),
      });
      continue;
    }

    const unorderedMatch = line.match(/^[-*•]\s+(.+)$/);
    const orderedMatch = line.match(/^\d+[.)]\s+(.+)$/);
    if (unorderedMatch || orderedMatch) {
      flushParagraph();
      const listKind = orderedMatch ? "ordered-list" : "unordered-list";
      if (!activeList || activeList.kind !== listKind) {
        flushList();
        activeList = {
          kind: listKind,
          items: [],
        };
      }
      activeList.items.push((orderedMatch?.[1] ?? unorderedMatch?.[1] ?? "").trim());
      continue;
    }

    if (activeList?.items.length) {
      const lastIndex = activeList.items.length - 1;
      activeList.items[lastIndex] = joinWrappedLines([
        activeList.items[lastIndex],
        line,
      ]);
      continue;
    }

    paragraphLines.push(line);
  }

  flushParagraph();
  flushList();

  return blocks;
}

function renderInlineMarkdown(text: string, keyPrefix: string) {
  const nodes: React.ReactNode[] = [];
  const strongPattern = /\*\*([^*]+)\*\*/g;
  let lastIndex = 0;
  let match: RegExpExecArray | null;

  while ((match = strongPattern.exec(text)) !== null) {
    if (match.index > lastIndex) {
      nodes.push(text.slice(lastIndex, match.index));
    }
    nodes.push(
      <strong key={`${keyPrefix}-strong-${match.index}`}>
        {match[1]}
      </strong>,
    );
    lastIndex = match.index + match[0].length;
  }

  if (lastIndex < text.length) {
    nodes.push(text.slice(lastIndex));
  }

  return nodes.length ? nodes : text;
}

export function MarkdownMessage({ text }: { text: string }) {
  const blocks = parseMarkdownBlocks(text);
  const safeBlocks = blocks.length
    ? blocks
    : [{
        id: "paragraph-empty",
        kind: "paragraph" as const,
        text,
      }];

  return (
    <>
      {safeBlocks.map((block) => {
        switch (block.kind) {
          case "heading":
            return (
              <h4 key={block.id} className="message-markdown-heading">
                {renderInlineMarkdown(block.text, block.id)}
              </h4>
            );
          case "ordered-list":
          case "unordered-list": {
            const ListTag = block.kind === "ordered-list" ? "ol" : "ul";
            return (
              <ListTag key={block.id} className="message-markdown-list">
                {block.items.map((item, index) => (
                  <li key={`${block.id}-${index}`}>
                    {renderInlineMarkdown(item, `${block.id}-${index}`)}
                  </li>
                ))}
              </ListTag>
            );
          }
          case "paragraph":
            return (
              <p key={block.id}>
                {renderInlineMarkdown(block.text, block.id)}
              </p>
            );
        }
      })}
    </>
  );
}
