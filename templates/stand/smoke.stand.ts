import { expect, test } from "@playwright/test";

// Keep it to what proves the deploy is alive: health, the first screen, no console errors.
// Read-only or throwaway data only: the stand is shared with the owner.
test("health answers", async ({ request }) => {
  const res = await request.get("{{HEALTH_PATH}}");
  expect(res.status()).toBe(200);
});

test("first screen renders without errors", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
  await page.goto("/");
  await expect(page).toHaveTitle("{{TITLE}}");
  expect(errors).toEqual([]);
});
