import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";

const ha = (v: number) => new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 0 }).format(v);
const km2 = (v: number) => `${new Intl.NumberFormat("fr-FR", { minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(v / 100)} km²`;
type Row = { annee: number; residus_ha: number; exploitee_cumulee_ha: number | null; nouvelle_exploitee_ha: number | null; remaniee_lisse_ha: number };

async function serious(page: Page) {
  const axe = await new AxeBuilder({ page }).analyze();
  return axe.violations.filter((v) => v.impact === "serious" || v.impact === "critical").map((v) => `${v.id}: ${v.nodes[0]?.target}`);
}

test("l’application s’ouvre sur l’outil de suivi des travaux ; vue générale et onglets au clavier", async ({ page, request }) => {
  const summary = await (await request.get("/api/suivi/resume.json")).json();
  const rows: Row[] = summary.surfaces;
  const last = rows[rows.length - 1], first = rows[0];
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Suivi des travaux miniers à Benguerir");
  await expect(page.getByRole("link", { name: "Suivi des travaux" })).toHaveAttribute("aria-current", "page");
  await expect(page.getByText(`Surface exploitée cumulée, été ${last.annee}`).locator("..")).toContainText(km2(last.exploitee_cumulee_ha!));
  // mean of the published yearly openings (confirmed openings only; summers out of the cumulative series have none)
  const opened = rows.map((r) => r.nouvelle_exploitee_ha).filter((v): v is number => v !== null);
  const rate = opened.reduce((x, v) => x + v, 0) / opened.length;
  expect(first.annee).toBe(summary.annees[0]);
  await expect(page.getByText("Rythme moyen d’ouverture").locator("..")).toContainText(`${ha(rate)} ha/an`);
  await expect(page.getByText(`Surface de résidus, été ${last.annee}`).locator("..")).toContainText(km2(last.residus_ha));
  await expect(page.locator("figure.sc")).toHaveCount(2);
  expect(await serious(page)).toEqual([]);

  // tabs: arrows move between sections, the URL follows
  await page.getByRole("tab", { name: "Vue générale" }).focus();
  await page.keyboard.press("ArrowRight");
  await expect(page.getByRole("tab", { name: "Cartes d’évolution" })).toHaveAttribute("aria-selected", "true");
  await expect(page).toHaveURL(/vue=cartes/);
  await page.keyboard.press("End");
  await expect(page.getByRole("tab", { name: "Données et méthode" })).toBeFocused();
  await expect(page.getByRole("table", { name: /Surfaces par été/ }).locator("tbody tr")).toHaveCount(rows.length);

  // former study links keep opening the NISAR study
  await page.goto("/?view=case");
  await expect(page.getByRole("button", { name: "Cas historique v2 (cohérence)" })).toBeVisible();
  await page.goto("/etude");
  await expect(page.locator(".steps li")).toHaveCount(5);
});

test("cartes d’évolution : la carte, la légende et les mesures suivent l’été et la couche choisis", async ({ page, request }) => {
  const summary = await (await request.get("/api/suivi/resume.json")).json();
  const evo = await (await request.get("/api/suivi/evolution/evolution.json")).json();
  const rows: Row[] = summary.surfaces;
  const years: number[] = summary.annees;
  for (const f of ["annee-ouverture.png", "annee-residus.png", "annee-ouverture.tif", "evolution.csv", "manifest.json",
    ...years.map((y) => `affichage-classes-${y}.png`), ...years.slice(1).flatMap((y) => [`changements-${y}.tif`, ...[1, 2, 3, 4, 5]
      .filter((k) => !(evo.masque?.transitions.includes(y) && evo.masque.types_de_changement.includes(k)))   // not published (amendment 1.0.6)
      .map((k) => `changements-${y}-${k}.png`)])]) {
    expect((await request.head("/api/suivi/evolution/" + f)).ok(), f).toBeTruthy();
  }

  await page.goto("/?vue=cartes");
  const side = page.getByRole("complementary", { name: "Légende et mesures" });
  const state = async (r: Row) => {
    await expect(page.getByAltText(`Classes calculées pour l’été ${r.annee}`)).toHaveAttribute("src", `/api/suivi/evolution/affichage-classes-${r.annee}.png`);
    const fond = summary.fonds?.[String(r.annee)] ? `/api/suivi/${summary.fonds[String(r.annee)]}` : `/historique/optique/ete-${r.annee}.png`;
    await expect(page.getByAltText(`Composite Sentinel‑2 en couleurs naturelles, été ${r.annee}`)).toHaveAttribute("src", fond);
    expect((await request.head(fond)).ok(), fond).toBeTruthy();
    const added = (summary.scenes_par_annee?.[String(r.annee)] ?? []).some((s: { catalogue: string }) => s.catalogue !== "earth-search");
    await expect(side.getByText(/[Ii]mages d’un autre catalogue/)).toHaveCount(added ? 1 : 0);
    await expect(side.getByRole("heading", { level: 2 })).toHaveText(`Été ${r.annee}`);
    await expect(side.getByText("Résidus", { exact: true }).locator("..")).toContainText(`${ha(r.residus_ha)} ha`);
    await expect(page).toHaveURL(new RegExp(`annee=${r.annee}`));
  };
  await state(rows[rows.length - 1]);
  await page.getByRole("slider", { name: "Été affiché" }).press("ArrowLeft");       // keyboard
  await state(rows[rows.length - 2]);
  await page.locator(`.dtl__mark[data-id="${years[0]}"]`).click();                     // mouse
  await state(rows[0]);
  await page.getByRole("button", { name: "Lecture automatique" }).click();             // automatic reading
  await state(rows[1]);
  await page.getByRole("button", { name: "Pause" }).click();

  // changes of the year: one image per checked type, areas from the published table
  await page.getByRole("radio", { name: /Changements de l’année/ }).check();
  const t = evo.transitions.find((x: { a: number }) => x.a === years[1]);
  await expect(side.getByRole("heading", { level: 2 })).toHaveText(`Été ${years[0]} → ${years[1]}`);
  await expect(side.getByText("Ouverture", { exact: true }).locator("..")).toContainText(`${ha(t.t1_ha)} ha`);
  await expect(page.getByAltText(`Ouverture, été ${years[0]} → ${years[1]}`)).toHaveAttribute("src", `/api/suivi/evolution/changements-${years[1]}-1.png`);
  await side.getByRole("checkbox", { name: /Ouverture/ }).uncheck();
  await expect(page.getByAltText(`Ouverture, été ${years[0]} → ${years[1]}`)).toHaveCount(0);

  // opening year: legend areas equal the published yearly openings
  await page.getByRole("radio", { name: /Année d’ouverture/ }).check();
  const openYears: number[] = evo.annees_ouverture ?? years;
  await expect(side.getByText(`Déjà exploité en ${openYears[0]}`).locator("..")).toContainText(`${ha(evo.deja_exploite_ha)} ha`);
  for (const y of openYears.slice(1)) {
    const r = rows.find((x) => x.annee === y)!;
    await expect(side.locator("li", { hasText: new RegExp(`^${y}`) })).toContainText(r.nouvelle_exploitee_ha === null ? "à confirmer" : `${ha(r.nouvelle_exploitee_ha)} ha`);
  }

  // compare two summers with the curtain
  await page.getByRole("radio", { name: /Comparer deux étés/ }).check();
  await page.getByRole("slider", { name: "Été à droite du rideau" }).press("End");
  await page.getByRole("combobox", { name: "Été à gauche" }).selectOption(String(years[0]));
  const a = rows[0], z = rows[rows.length - 1];
  await expect(side.getByText("Exploitée cumulée").locator("..")).toContainText(a.exploitee_cumulee_ha === null
    ? "comparée à partir de" : `${ha(a.exploitee_cumulee_ha)} → ${ha(z.exploitee_cumulee_ha!)} ha`);
  const curtain = page.getByRole("slider", { name: "Position du rideau" });
  await curtain.focus();
  await curtain.press("ArrowRight");
  await expect(curtain).toHaveValue("51");
  await page.getByRole("button", { name: "200 %" }).click();
  const viewport = page.getByRole("region", { name: /Comparer deux étés ; flèches/ });
  expect(await viewport.evaluate((el) => el.scrollHeight > el.clientHeight)).toBeTruthy();
  for (const img of await page.locator(".tool-map__plane img").all()) {
    await expect.poll(() => img.evaluate((e) => (e as HTMLImageElement).naturalWidth)).toBeGreaterThan(0);
  }
  expect(await serious(page)).toEqual([]);
});

test("courbes de suivi et données : cinq courbes, tableaux et fichiers téléchargeables", async ({ page, request }) => {
  const evo = await (await request.get("/api/suivi/evolution/evolution.json")).json();
  await page.goto("/?vue=courbes");
  await expect(page.locator("figure.sc")).toHaveCount(5);
  await expect(page.getByText("Surface exploitée cumulée et tendance")).toBeVisible();
  await expect(page.getByText(/Pente : [+−]\d/)).toBeVisible();
  await page.getByRole("tab", { name: "Données et méthode" }).click();
  await expect(page.getByRole("table", { name: /Changements entre deux étés consécutifs/ }).locator("tbody tr")).toHaveCount(evo.transitions.length);
  for (const href of await page.locator(".tool-files a").evaluateAll((as) => as.map((a) => (a as HTMLAnchorElement).getAttribute("href")!))) {
    expect((await request.head(href)).ok(), href).toBeTruthy();
  }
  expect((await request.get("/api/suivi/../etiquettes.json")).ok()).toBeFalsy();
  // catalogue bridge of the added summers: the table shows the published measurements
  const summary = await (await request.get("/api/suivi/resume.json")).json();
  const pubResp = await request.get("/api/suivi/publication.json");
  if (pubResp.ok()) {
    // a publication decided after the result is stated, and the masked quantities are not shown
    const pub = await pubResp.json();
    expect(pub.run_id).toBe(summary.run_id);
    await expect(page.getByText(`Publication décidée après le contrôle (amendement ${pub.amendement}).`)).toBeVisible();
    const table = page.getByRole("table", { name: /Surfaces par été/ });
    for (const y of pub.masque.annees) await expect(table.getByRole("row", { name: new RegExp(`^${y}`) })).toContainText("non publié");
    for (const y of pub.masque.transitions)
      await expect(page.getByRole("table", { name: /Changements entre deux étés consécutifs/ }).getByRole("row", { name: new RegExp(`→ ${y}`) })).toContainText("non publié");
  }
  if (summary.raccord_2018) {
    const bridge = page.getByRole("table", { name: /Été 2018, mêmes dates, deux catalogues/ });
    await expect(bridge.getByRole("row", { name: /^Résidus/ })).toContainText(ha(summary.raccord_2018.residus_ha.planetary_computer));
    if (summary.repli) {
      // fallback of amendment 1.0.4: the corrected calculation and its failed criteria are stated, the indicative summers stay out of the cumul
      await expect(page.getByRole("heading", { name: "Correction tentée, puis repli (amendement 1.0.4)" })).toBeVisible();
      await expect(page.getByText(summary.repli.apres_calcul)).toBeVisible();
      const surfaces = page.getByRole("table", { name: /Surfaces par été/ });
      for (const r of summary.surfaces.filter((x: { exploitee_cumulee_ha: number | null }) => x.exploitee_cumulee_ha === null))
        await expect(surfaces.getByRole("row", { name: new RegExp(`^${r.annee}`) })).toContainText("hors cumul");
    } else {
      // the bridge that decides publication (2019 when the catalogue correction of amendment 1.0.5 is applied)
      const decisive = summary.criteres?.raccord_decisif === 2019 ? summary.raccord_2019 : summary.raccord_2018;
      await expect(page.getByText(/Critère fixé avant le calcul/)).toContainText(decisive.satisfait ? "satisfait" : "non satisfait");
      if (summary.raccord_2019) {
        const ctl = page.getByRole("table", { name: /Été 2019, mêmes dates, deux catalogues — contrôle indépendant/ });
        await expect(ctl.getByRole("row", { name: /^Résidus/ })).toContainText(ha(summary.raccord_2019.residus_ha.planetary_computer));
      }
    }
  }
  expect(await serious(page)).toEqual([]);

  // the studies stay one click away on the second line of the navigation
  await page.getByRole("link", { name: "Vue d’ensemble" }).click();
  await expect(page).toHaveURL(/\/resultats$/);
  await page.getByRole("link", { name: "Suivi des travaux" }).click();
  await expect(page).toHaveURL(/\/$/);
});
