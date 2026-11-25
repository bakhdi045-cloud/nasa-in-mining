import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

const fr0 = (v: number) => new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 0 }).format(v);

test("volumes : les hypothèses de terrain se modifient à la souris et au clavier, le scénario suit", async ({ page, request }) => {
  // expected central scenario recomputed from the published surfaces
  const csv = await (await request.get("/historique/optique/surfaces.csv")).text();
  const resume = await (await request.get("/historique/optique/resume.json")).json();
  const [head, ...lines] = csv.trim().split(/\r?\n/);
  const cols = head.split(",");
  const rows = lines.map((l) => Object.fromEntries(l.split(",").map((v, i) => [cols[i], v])));
  const at = (pair: string, zone: string) => rows.find((r) => r.pair === pair && r.zone === zone && Number(r.threshold) === resume.threshold)!;
  const pairs = [...new Set(rows.map((r) => r.pair))].filter((p) => Number(p.slice(5)) - Number(p.slice(0, 4)) === 1);
  const excess = pairs.reduce((s, p) => {
    const st = at(p, "study"), c = at(p, "control_screened");
    return s + Math.max(0, Number(st.changed_ha) - Number(c.changed_ha) / Number(c.common_ha) * Number(st.common_ha));
  }, 0);
  const volume = (share: number, depth: number) => excess * share / 100 * 10_000 * depth / 1e6;

  await page.goto("/resultats");
  await page.getByRole("link", { name: "Volumes (scénario)" }).press("Enter");
  await expect(page).toHaveURL(/\/volumes$/);
  await expect(page.locator(".presentation")).toContainText("pas une mesure");
  await expect(page.locator(".vol-table tbody tr")).toHaveCount(7);
  const radar = page.getByRole("table", { name: /Changements radar/ });
  await expect(radar.locator("tbody tr")).toHaveCount(5);
  const firstRadarVolume = radar.locator("tbody tr").first().locator("td").last();
  await expect(firstRadarVolume).toHaveText("0,71");
  const kpi = page.locator(".vol-kpis div").first().locator("dd").first();
  await expect(kpi).toContainText(fr0(volume(20, 30)));

  // keyboard: the depth slider moves by one metre
  const depth = page.getByRole("slider", { name: "Profondeur moyenne excavée (recouvrement compris)" });
  await depth.focus();
  await depth.press("ArrowRight");
  await expect(page).toHaveURL(/profondeur=31/);
  await expect(firstRadarVolume).toHaveText("0,73");
  await expect(kpi).toContainText(fr0(volume(20, 31)));

  // typed value, clamped to the range, shared through the URL and kept on reload
  await page.getByRole("spinbutton", { name: /Part du changement qui est une nouvelle excavation/ }).fill("40");
  await expect(kpi).toContainText(fr0(volume(40, 31)));
  await page.reload();
  await expect(kpi).toContainText(fr0(volume(40, 31)));
  await expect(page.getByText("revenir au défaut")).toHaveCount(2);

  // other surface source changes the retained surface
  await page.getByRole("radio", { name: /Changement brut dans l’emprise/ }).check();
  await expect(page).toHaveURL(/surface=raw/);
  await page.getByRole("button", { name: "Revenir aux hypothèses par défaut" }).click();
  await expect(page).toHaveURL(/\/volumes$/);
  await expect(kpi).toContainText(fr0(volume(20, 30)));

  // each hypothesis states where its default comes from; the provisional one is flagged
  await expect(page.locator(".vol-param")).toHaveCount(5);
  await expect(page.locator(".vol-flag")).toHaveText(["Valeur provisoire"]);
  await page.getByText("D’où vient cette valeur ?").nth(1).click();
  await expect(page.locator(".vol-param").nth(1)).toContainText("25,3 et 27,1 m");

  // the CSV carries the hypotheses with the results
  const download = await Promise.all([page.waitForEvent("download"), page.getByRole("link", { name: /Télécharger ce scénario/ }).click()]).then(([d]) => d);
  const text = await (await download.createReadStream()).toArray().then((chunks) => Buffer.concat(chunks).toString("utf-8"));
  expect(text).toContain("pas une mesure");
  expect(text).toContain("Part du changement qui est une nouvelle excavation : 20 %");

  const axe = await new AxeBuilder({ page }).analyze();
  expect(axe.violations.filter((v) => v.impact === "serious" || v.impact === "critical").map((v) => v.id)).toEqual([]);
});
