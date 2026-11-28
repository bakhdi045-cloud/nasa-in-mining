import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

const ha = (v: number) => new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 0 }).format(v);

test("suivi des surfaces : la carte, la légende et les surfaces suivent l’année, au clavier et à la souris", async ({ page, request }) => {
  const summary = await (await request.get("/api/suivi/resume.json")).json();
  type Row = { annee: number; residus_ha: number; exploitee_cumulee_ha: number; nouvelle_exploitee_ha: number | null };
  const rows: Row[] = summary.surfaces;
  const last = rows[rows.length - 1], before = rows[rows.length - 2];
  for (const f of ["surfaces.csv", "manifest.json", "empreinte-cumulee.tif", "hors-domaine.png", ...rows.flatMap((r) => [`classes-${r.annee}.png`, `classes-${r.annee}.tif`])]) {
    expect((await request.head("/api/suivi/" + f)).ok(), f).toBeTruthy();
  }
  expect((await request.get("/api/suivi/../etiquettes.json")).ok()).toBeFalsy();

  await page.goto("/resultats");
  await page.getByRole("navigation", { name: "Navigation du site" }).getByRole("link", { name: "Suivi des surfaces" }).press("Enter");
  await expect(page).toHaveURL(new RegExp(`/suivi\\?annee=${last.annee}$`));
  await expect(page.locator(".presentation")).toContainText("aucune personne n’a encore vérifiées");

  const check = async (r: Row) => {
    const box = page.getByRole("complementary", { name: `Été ${r.annee}` });
    await expect(box.locator(".suivi-kpi--residus dd").first()).toHaveText(`${ha(r.residus_ha)} ha`);
    await expect(box.locator(".suivi-kpi--exploitee dd").first()).toHaveText(`${ha(r.exploitee_cumulee_ha)} ha`);
    await expect(page.getByAltText(`Classes calculées pour l’été ${r.annee}`)).toHaveAttribute("src", `/api/suivi/classes-${r.annee}.png`);
    await expect(page.getByAltText(`Composite Sentinel‑2 en couleurs naturelles, été ${r.annee}`)).toHaveAttribute("src", `/historique/optique/ete-${r.annee}.png`);
    await expect(page.locator(".suivi-table tr.is-current th")).toContainText(String(r.annee));
    await expect(page).toHaveURL(new RegExp(`annee=${r.annee}$`));
  };
  await check(last);
  await page.getByRole("slider", { name: "Année affichée" }).press("ArrowLeft");          // keyboard
  await check(before);
  await page.locator(`.dtl__mark[data-id="${rows[0].annee}"]`).click();                    // mouse
  await check(rows[0]);
  await expect(page.getByText("première année : pas d’accroissement mesurable")).toBeVisible();
  await page.getByRole("button", { name: "Lecture automatique" }).click();                  // automatic reading
  await check(rows[1]);
  await page.getByRole("button", { name: "Pause" }).click();

  await expect(page.getByRole("table", { name: /Surfaces par année/ }).locator("tbody tr")).toHaveCount(rows.length);
  for (const img of await page.locator(".suivi-map__frame img").all()) {
    await expect.poll(() => img.evaluate((e) => (e as HTMLImageElement).naturalWidth)).toBeGreaterThan(0);
  }
  await page.getByRole("checkbox", { name: "Classes calculées" }).uncheck();
  await expect(page.getByAltText(/^Classes calculées pour/)).toHaveCount(0);

  const axe = await new AxeBuilder({ page }).analyze();
  expect(axe.violations.filter((v) => v.impact === "serious" || v.impact === "critical").map((v) => `${v.id}: ${v.nodes[0]?.target}`)).toEqual([]);
});
