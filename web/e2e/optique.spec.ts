import { test, expect } from "@playwright/test";

test("le relief ASTER conserve ses dates et affiche le résultat des contrôles", async ({ page, request }) => {
  await page.goto("/optique#relief");
  const panel = page.locator("#relief");
  await expect(panel).toContainText("Volume et tonnage indéterminés");
  await expect(panel).toContainText("55,97 m");
  await expect(panel).toContainText("20 février 2018");
  await expect(panel).toContainText("251,73");
  await expect.poll(() => panel.locator("img").evaluate(e => (e as HTMLImageElement).naturalWidth)).toBeGreaterThan(0);
  await panel.getByLabel("Agrandissement du relief").selectOption("2");
  await page.locator('.dtl__mark[data-id="2021-2022"]').click();
  await expect(panel).toContainText("16 mars 2025");
  for (const url of await panel.locator("a").evaluateAll(links => links.map(a => (a as HTMLAnchorElement).href))) {
    expect((await request.head(url)).ok()).toBeTruthy();
  }
});

test("le comparateur autonome conserve ses cartes et ses commandes", async ({ page, request }) => {
  await page.goto("/historique/optique/index.html");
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

test("images, mesures et acquisitions dans la navigation de l’application", async ({ page, request }) => {
  await page.goto("/");
  await page.getByRole("link", { name: "Images optiques", exact: true }).press("Enter");
  await expect(page).toHaveURL(/\/optique$/);
  await expect(page.locator("#years")).toContainText("8 étés de 2018 à 2025");
  await expect(page.getByRole("link", { name: "Images optiques", exact: true })).toHaveAttribute("aria-current", "page");
  await expect(page.locator(".dtl__mark")).toHaveCount(9);
  await expect(page.locator("#mesures")).toContainText("53,38 %");
  await expect(page.locator("#mesures")).toContainText("20,71 %");
  const sources = page.getByRole("table", { name: "Acquisitions et bandes sources Sentinel‑2A" });
  await expect(sources.locator("tbody tr")).toHaveCount(8);
  await page.getByLabel("Afficher les 32 acquisitions").check();
  await expect(sources.locator("tbody tr")).toHaveCount(32);
  await sources.locator("summary").first().click();
  await expect(sources.getByRole("link", { name: "Masque de qualité" }).first()).toHaveAttribute("href", /^https:.*SCL\.tif$/i);
  await page.locator('.dtl__mark[data-id="2019-2020"]').click();
  await expect(page.locator("#mesures")).toContainText("455,76");
  const separator = page.getByRole("slider", { name: "Position du séparateur avant / après" });
  await separator.press("ArrowRight");
  await expect(separator).toHaveValue("51");
  await expect(page.locator("#start")).toHaveCSS("background-color", "rgb(112, 123, 130)");
  await page.getByLabel("Zoom").selectOption("4");
  const viewport = page.getByRole("region", { name: /Carte, utiliser/ });
  expect(await viewport.evaluate(el => el.scrollWidth > el.clientWidth && el.scrollHeight > el.clientHeight)).toBeTruthy();
  for (const [view, file] of [["change", "changement"], ["support", "support"]]) {
    await page.getByRole("combobox", { name: "Vue", exact: true }).selectOption(view);
    await expect(page.locator("#end")).toHaveAttribute("src", `/historique/optique/${file}-2019-2020.png`);
    await expect.poll(() => page.locator("#end").evaluate(el => (el as HTMLImageElement).naturalWidth)).toBeGreaterThan(0);
  }
  await page.getByLabel("Contours").uncheck();
  await expect(page.locator("#overlay")).toHaveCount(0);
  await page.getByText("Sensibilité aux seuils et méthode", { exact: true }).click();
  await expect(page.getByRole("table", { name: "Surfaces pour 2019–2020" }).locator("tbody tr")).toHaveCount(6);
  const manifest = await (await request.get("/historique/optique/manifest.json")).json();
  const files = new Set<string>();
  for (const pair of await page.locator(".dtl__mark").evaluateAll(marks => marks.map(m => (m as HTMLElement).dataset.id!))) {
    await page.locator(`.dtl__mark[data-id="${pair}"]`).click();
    for (const name of await page.locator("#fichiers a").evaluateAll(links => links.map(l => (l as HTMLAnchorElement).pathname.split("/").pop()!))) files.add(name);
  }
  expect([...files].sort()).toEqual([...Object.keys(manifest.outputs), "manifest.json"].sort());
  for (const file of files) expect((await request.head("/historique/optique/" + file)).ok(), file).toBeTruthy();
  await page.goto("/historique/");
  await page.getByRole("link", { name: "Images optiques de Benguerir" }).click();
  await expect(page).toHaveURL(/\/optique$/);
  await page.getByRole("link", { name: "Vue d’ensemble", exact: true }).click();
  // the period of the overview spans the published results (the surface monitoring starts in 2015 since amendment 1.0.3)
  const inventory = await (await request.get("/api/resultats")).json();
  const items: { periode: { debut: number; fin: number } }[] = inventory.resultats ?? inventory;
  const span = `${Math.min(...items.map((e) => e.periode.debut))} à ${Math.max(...items.map((e) => e.periode.fin))}`;
  expect(span).toBe("2015 à 2026");
  await expect(page.locator(".masthead__tagline")).toContainText(span);
  await page.getByRole("link", { name: "Ouvrir « Comparateur optique de Benguerir »" }).click();
  await expect(page).toHaveURL(/\/optique$/);
});
