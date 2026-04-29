import { expect, test } from "@playwright/test";

test("home to compare entry renders", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText("Compare advisors")).toBeVisible();
});
