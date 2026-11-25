import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";

/**
 * The date timelines replace the date drop-downs. In every view, the date shown by the timeline must drive the map
 * (the layer MapLibre really carries, or the image of the atlas), its legend and the measurements next to it.
 * Each view is driven once with the mouse, once with the keyboard, and once with the automatic reading.
 */

const fr = (v: number, digits: number) => new Intl.NumberFormat("fr-FR", { minimumFractionDigits: digits, maximumFractionDigits: digits }).format(v);
const km2 = (v: number) => `${fr(v, v < 1 ? 3 : 2)} km²`;
const shown = (page: Page) => page.getByTestId("dtl-value");
async function accessible(page: Page, selector: string) {
  const axe = await new AxeBuilder({ page }).include(selector).analyze();
  expect(axe.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(" ")).join(", ")}`)).toEqual([]);
}
/** The date part of the timeline label, as also printed by the legend ("17 juin 2026 → 29 juin 2026"). */
const dates = async (page: Page) => (await shown(page).textContent())!.split(" (")[0];

test("étude NISAR : la carte, la légende et la surface signalée suivent la fenêtre", async ({ page }) => {
  const list = await (await page.request.get("/api/studies")).json();
  const data = await (await page.request.get(`/api/studies/${list[0].study_id}`)).json();
  type W = { window_id: string; direction: string; before_date: string; status: string; pols: { pol: string; flags?: { study_flagged_area_km2: { value: number } } }[] };
  const windows: W[] = data.windows;
  const asc = windows.filter((w) => w.direction === "ascending").sort((a, b) => a.before_date.localeCompare(b.before_date));
  const check = async (w: W) => {
    const slider = page.locator("#step-changes [role=slider]");
    await expect(slider).toHaveAttribute("data-value", w.window_id);
    await expect(page.locator(".map__canvas")).toHaveAttribute("data-result", `delta_HH_${w.window_id}`);
    await expect(page.locator(".legend__layer .legend__meta").first()).toContainText(await dates(page));
    const flags = w.pols.find((p) => p.pol === "HH")?.flags;
    if (flags) await expect(page.locator("#step-changes")).toContainText(`Surface signalée : ${km2(flags.study_flagged_area_km2.value)}`);
    await expect(page).toHaveURL(new RegExp(`pair=${w.window_id}`));
  };

  await page.goto(`/?pair=${asc[0].window_id}`);
  const slider = page.locator("#step-changes [role=slider]");
  await expect(slider).toHaveAttribute("data-value", asc[0].window_id);
  await slider.press("ArrowRight");                       // keyboard
  await check(asc[1]);
  await page.locator(`.dtl__mark[data-id="${asc[3].window_id}"]`).click();   // mouse
  await check(asc[3]);
  await expect(slider).toBeFocused();
  await page.getByRole("button", { name: "Lecture automatique" }).click();   // automatic reading
  await check(asc[4]);
  await page.getByRole("button", { name: "Pause" }).click();
  await page.waitForTimeout(2500);
  await expect(slider).toHaveAttribute("data-value", asc[4].window_id);     // paused: the date stays
  await accessible(page, ".dtl");
});

test("cas v2 : la carte, la légende et les mesures suivent la paire ; les paires écartées sont sautées", async ({ page, request }) => {
  const c = await (await request.get("/api/cases/benguerir-2026-low-coherence")).json();
  type P = { pair_id: string; geometry_id: string; reference_date: string; status: string; profiles: { id: string; study_flagged_area_km2: { value: number } }[] };
  const pairs: P[] = c.pairs;
  const check = async (p: P) => {
    await expect(page.getByRole("slider", { name: "Paire affichée" })).toHaveAttribute("data-value", p.pair_id);
    await expect(page.locator(".map__canvas")).toHaveAttribute("data-result", `flags_${p.pair_id}`);
    await expect(page.locator(".legend__layer .legend__meta").first()).toContainText(await dates(page));
    const main = p.profiles.find((x) => x.id === c.method.main_profile)!;
    await expect(page.locator(".kpi--lead")).toContainText(km2(main.study_flagged_area_km2.value));
  };
  const lane = pairs.filter((p) => p.geometry_id === pairs.find((x) => x.status !== "ok")!.geometry_id)
    .sort((a, b) => a.reference_date.localeCompare(b.reference_date));
  const rejected = lane.findIndex((p) => p.status !== "ok");
  const before = lane.slice(0, rejected).reverse().find((p) => p.status === "ok")!;
  const after = lane.slice(rejected).find((p) => p.status === "ok")!;

  await page.goto("/?view=case");
  await page.locator(`.dtl__mark[data-id="${before.pair_id}"]`).click();    // mouse
  await check(before);
  await expect(page.locator(`.dtl__mark[data-id="${lane[rejected].pair_id}"]`)).toHaveClass(/is-disabled/);
  await page.locator(`.dtl__mark[data-id="${lane[rejected].pair_id}"]`).click({ force: true });   // a rejected pair cannot be chosen
  await check(before);
  await page.getByRole("slider", { name: "Paire affichée" }).press("ArrowRight");   // keyboard skips the rejected pair
  await check(after);
  await accessible(page, ".dtl");
});

test("pilote 2025 : la carte de variation, sa légende et les mesures du jour suivent la date", async ({ page, request }) => {
  const data = await (await request.get("/api/public-pilot/summary.json")).json();
  type S = { pol: string; date: string; median_db: Record<string, number | null>; rain_mm: number | null };
  const row = (d: string) => (data.series as S[]).find((r) => r.pol === "VV" && r.date === d)!;
  const check = async (d: string) => {
    await expect(page.getByRole("slider", { name: "Date UTC" })).toHaveAttribute("data-value", d);
    await expect(page.locator(".map__canvas")).toHaveAttribute("data-result", `VV_${d}`);
    const day = page.locator(".pilot-day");
    await expect(day).toHaveAttribute("data-date", d);
    await expect(day).toContainText(`${fr(row(d).median_db.study!, 2)} dB`);
    await expect(day).toContainText(`${fr(row(d).median_db.control_screened!, 2)} dB`);
    await expect(page.locator("tr.pilot-current th")).toHaveText(d);
  };
  await page.goto("/pilot");
  await page.getByRole("combobox", { name: "Couche", exact: true }).selectOption("delta");
  await page.locator('.dtl__mark[data-id="2025-07-12"]').click();             // mouse
  await check("2025-07-12");
  await expect(page.locator(".legend__layer .legend__meta").first()).toContainText("12 juil. 2025");
  await page.getByRole("slider", { name: "Date UTC" }).press("ArrowRight");    // keyboard
  await check("2025-07-24");
  await page.getByRole("button", { name: "Lecture automatique" }).click();     // automatic reading
  await check("2025-08-05");
  await page.getByRole("button", { name: "Pause" }).click();
  await accessible(page, ".dtl");
});

test("images optiques : les images, la légende et les surfaces suivent la période", async ({ page, request }) => {
  const csv = await (await request.get("/historique/optique/surfaces.csv")).text();
  const [head, ...lines] = csv.trim().split(/\r?\n/);
  const cols = head.split(",");
  const rows = lines.map((l) => Object.fromEntries(l.split(",").map((v, i) => [cols[i], v])));
  const summary = await (await request.get("/historique/optique/resume.json")).json();
  const pct = (pair: string, zone: string) => {
    const r = rows.find((x) => x.pair === pair && x.zone === zone && Number(x.threshold) === summary.threshold)!;
    return new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 2 }).format(Number(r.changed_pct)) + " %";
  };
  const check = async (pair: string) => {
    const [a, b] = pair.split("-");
    await expect(page.getByRole("slider", { name: "Période" })).toHaveAttribute("data-value", pair);
    await expect(page.locator("#end")).toHaveAttribute("src", `/historique/optique/ete-${b}.png`);
    await expect(page.locator("#start")).toHaveAttribute("src", `/historique/optique/ete-${a}.png`);
    await expect(page.locator(".opt-panel h2").first()).toHaveText(`Été ${a} à gauche · été ${b} à droite`);
    await expect(page.locator("#mesures .opt-number")).toHaveText(pct(pair, "study"));
    await expect(page.locator("#mesures")).toContainText(`contre ${pct(pair, "control_screened")} dans le témoin`);
  };
  await page.goto("/optique");
  await page.locator('.dtl__mark[data-id="2019-2020"]').click();               // mouse
  await check("2019-2020");
  await page.getByRole("slider", { name: "Période" }).press("ArrowRight");     // keyboard
  await check("2020-2021");
  await page.getByRole("slider", { name: "Période" }).press("ArrowDown");      // longest gap on its own row
  await check("2018-2025");
  await page.locator('.dtl__mark[data-id="2023-2024"]').click();
  await page.getByRole("button", { name: "Lecture automatique" }).click();     // automatic reading
  await check("2024-2025");
  await expect(page.getByRole("button", { name: "Lecture automatique" })).toHaveAttribute("aria-pressed", "false");   // stopped at the end
  await accessible(page, ".dtl");
});

test("atlas 2020–2025 : la carte choisie, sa légende, les dates et les mesures suivent l’été", async ({ page, request }) => {
  await page.goto("/historique/#atlas");
  const json = await page.locator("#atlas-data").textContent();
  const atlas = JSON.parse(json!);
  type R = { year: number; polarization: string; region: string; persistent_fraction: number };
  const pctFmt = new Intl.NumberFormat("fr-FR", { style: "percent", maximumFractionDigits: 2 });
  const slider = page.getByRole("slider", { name: "Été affiché" });
  const check = async (y: number) => {
    await expect(slider).toHaveAttribute("data-value", String(y));
    await expect(page.locator("#atlas-frise-value")).toHaveText(new RegExp(`^Été ${y} · `));
    await expect(page.locator("#map")).toHaveAttribute("src", `maps/${y}_VV_persistence.png`);
    await expect(page.locator("#map")).toHaveAttribute("alt", `Été ${y} · Persistance VV`);
    await expect(page.locator("#legend")).toContainText("Hausse persistante");
    await expect(page.locator("#dates")).toContainText(atlas.years[y].early[0]);
    const study = (atlas.results as R[]).find((r) => r.year === y && r.polarization === "VV" && r.region === "study")!;
    await expect(page.locator("#regions tbody tr").first()).toContainText(pctFmt.format(study.persistent_fraction));
  };
  expect((await request.head("/historique/maps/2024_VV_persistence.png")).ok()).toBeTruthy();
  await page.getByRole("combobox", { name: "Carte" }).selectOption("persistence");
  await check(2025);
  await slider.press("ArrowLeft");                                                       // keyboard keeps « Persistance »
  await check(2024);
  await page.locator('.atlas-frise__mark[data-id="2021"]').click();               // mouse
  await check(2021);
  await slider.press("End");
  await check(2025);
  await slider.press(" ");                                                                 // automatic reading restarts at 2020
  await check(2020);
  await check(2021);
  await page.getByRole("button", { name: "Pause" }).click();
  await page.getByRole("button", { name: "Comparaison 2020–2025" }).click();
  await expect(page.locator("#map")).toHaveAttribute("src", "maps/2025_2020_VV_delta.png");
  await expect(slider).toHaveAttribute("data-value", "all");
  await accessible(page, ".atlas-frise");
});
