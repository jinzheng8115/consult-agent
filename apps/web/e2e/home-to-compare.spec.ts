import { expect, test } from "@playwright/test";

test("home question flows into compare page", async ({ page }) => {
  await page.goto("/");
  await page.getByPlaceholder("例如：我现在该不该换工作？").fill(
    "How should I compare viewpoints?",
  );
  await page.getByRole("link", { name: "让几位顾问一起看看" }).click();
  await expect(page).toHaveURL(/\/compare\?q=/);
  await expect(page.getByPlaceholder("Question for multiple advisors")).toHaveValue(
    "How should I compare viewpoints?",
  );
  await page.getByRole("link", { name: /Continue with/i }).first().click();
  await expect(page).toHaveURL(/\/chat\?persona=.*&q=/);
  await expect(
    page
      .getByRole("form", { name: "Ask advisor form" })
      .getByPlaceholder("Continue the conversation..."),
  ).toHaveValue("How should I compare viewpoints?");
});
