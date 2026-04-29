import { expect, test } from "@playwright/test";

test("home question flows into compare page", async ({ page }) => {
  await page.goto("/");
  await page.getByPlaceholder("例如：我现在该不该换工作？").fill(
    "我应该怎么比较不同顾问的建议？",
  );
  await page.getByRole("link", { name: "让几位顾问一起看看" }).click();
  await expect(page).toHaveURL(/\/compare\?q=/);
  await expect(page.getByPlaceholder("把你现在最想想清楚的事写下来")).toHaveValue(
    "我应该怎么比较不同顾问的建议？",
  );
  await page.getByRole("link", { name: /继续和 .* 深聊/ }).first().click();
  await expect(page).toHaveURL(/\/chat\?persona=.*&q=/);
  await expect(
    page.getByRole("textbox", { name: "继续说说你的情况" }),
  ).toHaveValue("");
  await expect(page.getByText("我应该怎么比较不同顾问的建议？")).toBeVisible();
});
