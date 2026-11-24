import { expect, test } from "@playwright/test";

test("the public pilot serves real map layers, dates and optical context", async ({ page, request }) => {
  const summary = await request.get("/api/public-pilot/summary.json");
  expect(summary.ok()).toBeTruthy();
  const data = await summary.json();
  expect(data.data_nature).toBe("real");
  expect(data.dates).toHaveLength(14);

  await page.goto("/");
  await page.getByRole("link", { name: "Pilote public 2025" }).click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Benguerir · Pilote radar 2025");
  await expect(page.getByRole("heading", { name: "Sensibilité aux témoins et au seuil · VV" })).toBeVisible();
  await expect(page.getByText("S2A_29SPR_20250711_1_L2A", { exact: true })).toBeVisible();

  await page.getByRole("combobox", { name: "Polarisation", exact: true }).selectOption("VH");
  await page.getByRole("combobox", { name: "Couche", exact: true }).selectOption("delta");
  await Promise.all([
    page.waitForResponse(r => r.url().endsWith("/layers/VH_2025-10-16.png") && r.ok(), { timeout: 15_000 }),
    page.getByRole("combobox", { name: "Date UTC", exact: true }).selectOption("2025-10-16"),
  ]);
  await expect(page.getByRole("heading", { name: "Série temporelle et pluie · VH" })).toBeVisible();
  await expect(page.getByRole("row", { name: /^2025-10-16/ })).toContainText("0,47");

  await expect(page.getByRole("group", { name: "Langue" })).toHaveCount(0);
  await page.getByRole("link", { name: "Étude NISAR", exact: true }).click();
  await expect(page).toHaveURL("http://127.0.0.1:8799/");
});
