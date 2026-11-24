import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

test("vue d’ensemble : tous les résultats publiés, au clavier sur ordinateur", async ({ page, request }) => {
  const api = await request.get("/api/resultats");
  expect(api.ok()).toBeTruthy();
  const items: { id: string; titre: string; page: string; preuves: { url: string }[] }[] = await api.json();
  expect(items.map((e) => e.id)).toEqual(expect.arrayContaining(["robustesse", "atlas", "synthese", "pilote-2025", "etude-nisar", "cas-v2"]));
  for (const e of items) for (const p of e.preuves) expect((await request.head(p.url)).ok(), p.url).toBeTruthy();

  // reached from the study through the shared navigation
  await page.goto("/");
  await page.getByRole("navigation", { name: "Navigation du site" }).getByRole("link", { name: "Vue d’ensemble" }).press("Enter");
  await expect(page).toHaveURL(/\/resultats$/);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Ce que les archives radar et optiques montrent à Benguerir");
  await expect(page.locator("article.result")).toHaveCount(items.length);
  await expect(page.locator("article.result").first()).toContainText("Résultat principal");
  await expect(page.locator("#r-robustesse .result__finding")).toContainText("+1,41 point en VH");
  await expect(page.locator(".result__status-limit")).toHaveCount(items.length);

  // the time axis jumps to an entry with the keyboard
  await page.getByRole("link", { name: /^Pilote public 2025, Mai à octobre 2025/ }).press("Enter");
  await expect(page).toHaveURL(/#r-pilote-2025$/);

  const axe = await new AxeBuilder({ page }).analyze();
  expect(axe.violations.filter((v) => v.impact === "serious" || v.impact === "critical")).toEqual([]);

  // the main result opens the robustness section of the atlas, which links back to the overview
  await page.getByRole("link", { name: "Ouvrir « Robustesse des changements radar, étés 2020–2025 »" }).press("Enter");
  await expect(page).toHaveURL(/\/historique\/#robustesse$/);
  await page.getByRole("link", { name: "Vue d’ensemble de tous les résultats publiés" }).press("Enter");
  await expect(page).toHaveURL(/\/resultats$/);
});
