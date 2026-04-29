import { expect, test } from "@playwright/test";

test("home question flows into compare page", async ({ page }) => {
  await page.goto("/");
  await page.getByPlaceholder("Ask a question...").fill("How should I compare viewpoints?");
  await page.getByRole("link", { name: "Compare advisors" }).click();
  await expect(page).toHaveURL(/\/compare\?q=/);
  await expect(page.getByPlaceholder("Question for multiple advisors")).toHaveValue(
    "How should I compare viewpoints?",
  );
});
