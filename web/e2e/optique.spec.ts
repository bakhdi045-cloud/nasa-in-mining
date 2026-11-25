import { test, expect } from "@playwright/test";

test("comparer les couleurs, les changements et le support sur ordinateur", async ({ page, request }) => {
  await page.goto("/resultats");
  await page.getByRole("link", { name: "Ouvrir « Comparateur optique de Benguerir »" }).press("Enter");
  await expect(page.getByLabel("Période")).toHaveValue("2018-2025");
  await expect(page.locator("#years")).toHaveText("8 étés de 2018 à 2025");
  await expect(page.locator("#period option")).toHaveCount(9);
  await expect(page.locator("#dates")).toContainText("2018-06-16");
  await expect.poll(() => page.locator("#start").evaluate(e => (e as HTMLImageElement).naturalWidth)).toBeGreaterThan(0);
  await expect(page.locator("#start")).toHaveCSS("background-color", "rgb(112, 123, 130)");
  await page.getByRole("slider").press("ArrowRight");
  await expect(page.getByRole("slider")).toHaveValue("51");
  for (const pair of ["2018-2019", "2019-2020", "2020-2021", "2021-2025"]) {
    await page.getByLabel("Période").selectOption(pair);
    await expect(page.locator("#geo")).toHaveAttribute("href", `distance-${pair}.tif`);
    expect((await request.head(`/historique/optique/distance-${pair}.tif`)).ok()).toBeTruthy();
  }
  await page.getByLabel("Période").selectOption("2022-2023");
  await page.getByRole("combobox", { name: "Vue", exact: true }).selectOption("change");
  await expect(page.locator("#end")).toHaveAttribute("src", "changement-2022-2023.png");
  await page.getByRole("combobox", { name: "Vue", exact: true }).selectOption("support");
  await expect.poll(() => page.locator("#end").evaluate(e => (e as HTMLImageElement).naturalWidth)).toBeGreaterThan(0);
  await page.getByLabel("Contours").uncheck();
  await expect(page.locator("#overlay")).toBeHidden();
  await page.getByLabel("Zoom").selectOption("2");
  expect((await request.head("/historique/optique/distance-2022-2023.tif")).ok()).toBeTruthy();
});
