import { expect, test } from "@playwright/test";

test("home question flows through advisor recommendation into compare page", async ({ page }) => {
  await page.goto("/");
  await page.getByPlaceholder("例如：我现在该不该换工作？").fill(
    "我应该怎么比较不同顾问的建议？",
  );
  await page.getByRole("button", { name: "多顾问咨询" }).click();

  await expect(page).toHaveURL(/\/advisors\?mode=compare&q=/);
  await expect(page.getByRole("textbox", { name: "多顾问咨询问题" })).toHaveValue(
    "我应该怎么比较不同顾问的建议？",
  );

  await page.getByRole("button", { name: "生成推荐顾问" }).click();
  await expect(page.getByText("系统推荐了这几位顾问")).toBeVisible();
  await page.getByRole("link", { name: "开始多顾问咨询" }).click();

  await expect(page).toHaveURL(/\/compare\?q=/);
  await expect(page.getByText("你正在讨论：我应该怎么比较不同顾问的建议？")).toBeVisible();
  await expect(page.getByLabel("顾问咨询结果")).toBeVisible();

  await page.getByRole("link", { name: /继续和 .* 单聊/ }).first().click();
  await expect(page).toHaveURL(/\/chat\?persona=.*(&q=|&compareHistory=)/);
  await expect(
    page.getByRole("textbox", { name: "继续说说你的情况" }),
  ).toHaveValue("");
  await expect(
    page.getByText("我应该怎么比较不同顾问的建议？", { exact: true }).first(),
  ).toBeVisible();
});
