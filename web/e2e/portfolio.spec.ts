import { expect, test } from "@playwright/test";

test("le rapport relie les résultats aux cartes de la bonne année", async ({ page, request }) => {
  await page.goto("/historique/");
  await page.getByRole("link", { name: "Résultats de l’étude et témoins appariés" }).click();
  await expect(page.getByRole("heading", { level: 1 })).toContainText("Six étés");
  await expect(page.locator("tbody tr")).toHaveCount(6);
  await page.getByText("Comparer la pluie et les séries radar sur les six étés", { exact: true }).click();
  for (const image of await page.locator("img").all()) {
    await expect.poll(() => image.evaluate(node => (node as HTMLImageElement).naturalWidth)).toBeGreaterThan(0);
  }
  for (const name of ["optique.csv", "pluie.csv", "reserve.json", "manifest.json"]) {
    expect((await request.get("/historique/portfolio/" + name)).ok()).toBeTruthy();
  }
  await page.getByRole("link", { name: "2024", exact: true }).press("Enter");
  await expect(page.getByRole("slider", { name: "Été affiché" })).toHaveAttribute("data-value", "2024");
  await expect(page.getByRole("img", { name: "Été 2024 · Persistance VV" })).toBeVisible();
});
