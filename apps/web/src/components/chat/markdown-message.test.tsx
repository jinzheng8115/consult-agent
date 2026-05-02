// @vitest-environment jsdom
import React from "react";
import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";

import { MarkdownMessage } from "./markdown-message";

describe("MarkdownMessage", () => {
  afterEach(() => {
    cleanup();
  });

  it("renders markdown-style bullets and bold labels as readable chat content", () => {
    render(
      <MarkdownMessage
        text={[
          "具体可以拆成几个层面：",
          "",
          "- **信息过载与判断压力**：每天接收海量情报，必须在有限时间内做出判断。",
          "- **孤立与信任的稀缺**：身边每个人都可能带有自己的议程。",
        ].join("\n")}
      />,
    );

    expect(screen.getByText("具体可以拆成几个层面：")).toBeTruthy();
    const items = screen.getAllByRole("listitem");
    expect(items).toHaveLength(2);
    expect(within(items[0]).getByText("信息过载与判断压力")).toBeTruthy();
    expect(within(items[0]).getByText(/每天接收海量情报/)).toBeTruthy();
    expect(screen.queryByText(/\*\*信息过载/)).toBeNull();
  });
});
