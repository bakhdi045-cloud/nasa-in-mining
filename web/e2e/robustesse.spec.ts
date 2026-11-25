import { expect, test } from "@playwright/test";

// Robustness section of /historique/ (desktop, French, mouse and keyboard).
test("the six-summer graph comes first and the results are reachable with the keyboard", async ({ page, request }) => {
  await page.goto("/historique/");
  const section = page.getByRole("region", { name: /L’écart observé en 2024 persiste/ });
  await expect(section).toBeVisible();
  // the six-summer figure is the first image of the page content
  const first = page.locator("main img").first();
  await expect(first).toHaveAttribute("alt", /Graphique des six étés/);
  await expect(first).toHaveJSProperty("complete", true);
  expect(await first.evaluate(img => (img as HTMLImageElement).naturalWidth)).toBeGreaterThan(0);
  await expect(section.getByText(/Réponse\./)).toBeVisible();
  // keyboard: reach the in-page navigation and open the sheets
  const nav = section.getByRole("navigation", { name: "Sections de la robustesse" });
  await nav.getByRole("link", { name: "Fiches" }).focus();
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL(/#rob-fiches$/);
  expect(await section.locator("article.fiche").count()).toBeGreaterThan(0);
  // a collapsed table opens from the keyboard
  const summary = section.getByText("Tableau à 2 dB");
  await summary.focus();
  await page.keyboard.press("Enter");
  await expect(section.getByRole("cell", { name: "témoins appariés" }).first().or(section.locator("details[open] table").first())).toBeVisible();
  // files exist; analyst and input folders are not served
  for (const path of ["output/robustness.csv", "output/figure_six_etes.svg", "pluie/pluie_acquisitions.csv", "t045/dates_appariees.csv", "optique/accord_radar_optique.csv"]) {
    const r = await request.head(`/historique/robustesse/${path}`);
    expect(r.ok(), path).toBeTruthy();
  }
  expect((await request.get("/historique/robustesse/inputs/provenance.json")).status()).toBe(404);
  expect((await request.get("/historique/robustesse/optique/analyste/unites_et_statut_radar.csv")).status()).toBe(404);
  expect((await request.get("/historique/robustesse/../benguerir-opera-history/protocol.json")).ok()).toBeFalsy();
  // the scientific atlas below still works
  await page.getByRole("link", { name: "Atlas des cartes" }).click();
  await expect(page.getByRole("slider", { name: "Été affiché" })).toBeVisible();
});
