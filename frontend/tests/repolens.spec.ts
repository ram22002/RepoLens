import { expect, test } from "@playwright/test";

test.describe("RepoLens UI", () => {
  test("renders search-first landing page and toggles theme", async ({ page }) => {
    await page.goto("/");
    await expect(
      page.getByRole("heading", { name: /inspect repository health/i })
    ).toBeVisible();

    const html = page.locator("html");
    const themeBtn = page.getByRole("button", { name: /switch to (dark|light) theme/i });
    await themeBtn.click();
    await expect(html).toHaveClass(/dark/);
  });

  test("navigates to compare and settings pages", async ({ page }) => {
    await page.goto("/compare");
    await expect(page.getByRole("heading", { name: /compare repositories/i })).toBeVisible();

    await page.goto("/settings");
    await expect(page.getByRole("heading", { name: /preferences & account/i })).toBeVisible();
  });
});
