import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";

const ha1 = (v: number) => `${new Intl.NumberFormat("fr-FR", { minimumFractionDigits: 1, maximumFractionDigits: 1 }).format(v)} ha`;
type Sector = { id: string; eligible: boolean; selection_A: number | null; verses_ha: Record<string, number>; question?: string; situation_libelle: string | null };

/** RFC 4180 rows (quoted fields may hold commas) */
function parseCsv(text: string): string[][] {
  const rows: string[][] = []; let row: string[] = []; let f = ""; let q = false;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (q) { if (ch === '"' && text[i + 1] === '"') { f += '"'; i++; } else if (ch === '"') q = false; else f += ch; }
    else if (ch === '"') q = true;
    else if (ch === ",") { row.push(f); f = ""; }
    else if (ch === "\n") { row.push(f); rows.push(row); row = []; f = ""; }
    else if (ch !== "\r") f += ch;
  }
  if (f || row.length) { row.push(f); rows.push(row); }
  return rows;
}

async function serious(page: Page) {
  const axe = await new AxeBuilder({ page }).analyze();
  return axe.violations.filter((v) => v.impact === "serious" || v.impact === "critical").map((v) => `${v.id}: ${v.nodes[0]?.target}`);
}

test("secteurs à reconnaître : carte, première fiche, souris, clavier et lien direct", async ({ page, request }) => {
  const r = await (await request.get("/api/secteurs/secteurs.json")).json();
  const byId = new Map<string, Sector>(r.secteurs.map((s: Sector) => [s.id, s]));
  const ids: string[] = r.selection_A.map((x: { id: string }) => x.id);
  const last = r.periode[r.periode.length - 1];
  const card = page.getByRole("complementary", { name: "Fiche du secteur" });

  await page.goto("/");
  await page.getByRole("tab", { name: "Secteurs à reconnaître" }).click();
  await expect(page).toHaveURL(/vue=secteurs/);
  // on opening: the map of the retained sectors and why the first one deserves attention
  await expect(card.getByRole("heading", { level: 2 })).toHaveText(ids[0]);
  await expect(page.getByText(`Commencer par ${ids[0]}`)).toBeVisible();
  const marks = page.getByRole("button", { name: /^Secteur \d, S500-/ });
  await expect(marks).toHaveCount(ids.length);
  await expect(card.getByText(byId.get(ids[0])!.question!)).toBeVisible();
  for (const img of await card.locator(".sect-crop img").all()) await expect.poll(() => img.evaluate((e) => (e as HTMLImageElement).naturalWidth)).toBeGreaterThan(0);
  expect(await serious(page)).toEqual([]);

  // mouse on the map opens the same card as the list
  await marks.nth(2).click();
  await expect(card.getByRole("heading", { level: 2 })).toHaveText(ids[2]);
  await expect(page).toHaveURL(new RegExp(`secteur=${ids[2]}`));
  await expect(card.getByText(`Verses ${r.periode[0]} → ${last}`).locator("..")).toContainText(ha1(byId.get(ids[2])!.verses_ha[String(last)]));
  // keyboard: on the map mark and in the list
  await marks.nth(1).focus();
  await page.keyboard.press("Enter");
  await expect(card.getByRole("heading", { level: 2 })).toHaveText(ids[1]);
  await page.getByRole("list", { name: "Secteurs retenus par la méthode A" }).getByRole("button").nth(4).focus();
  await page.keyboard.press("Enter");
  await expect(card.getByRole("heading", { level: 2 })).toHaveText(ids[4]);

  // direct link to a card (portfolio), also for an eligible sector that was not retained
  await page.goto(`/?vue=secteurs&secteur=${ids[3]}`);
  await expect(card.getByRole("heading", { level: 2 })).toHaveText(ids[3]);
  await expect(card.getByRole("link", { name: new RegExp(`secteur=${ids[3]}`) })).toBeVisible();
  const other = r.secteurs.find((s: Sector) => s.eligible && !s.selection_A)!;
  await page.goto(`/?vue=secteurs&secteur=${other.id}`);
  await expect(card.getByText("Secteur admissible, non retenu")).toBeVisible();
});

test("secteurs à reconnaître : comparaison des méthodes et exports cohérents avec le calcul", async ({ page, request }) => {
  const r = await (await request.get("/api/secteurs/secteurs.json")).json();
  await page.goto("/?vue=secteurs");
  const table = page.getByRole("table", { name: /Même ensemble de \d+ secteurs admissibles/ });
  await expect(table.getByRole("row", { name: /^A — méthode proposée/ }).getByRole("cell").first()).toHaveText(String(r.comparaison.A.situations_couvertes));
  await expect(table.getByRole("row", { name: /^B — plus grande surface/ }).getByRole("cell").first()).toHaveText(String(r.comparaison.B.situations_couvertes));
  await expect(page.getByText(`Calcul ${r.calcul}`, { exact: false })).toBeVisible();

  const csv = await (await request.get("/api/secteurs/secteurs.csv")).text();
  const lines = csv.trim().split("\n");
  expect(lines.length - 1).toBe(r.secteurs.length);
  const head = lines[0].split(",");
  const rankCol = head.indexOf("selection_A_rang");
  const retained = lines.slice(1).map((l) => l.split(",")).filter((c) => c[rankCol]).map((c) => c[0]).sort();
  expect(retained).toEqual(r.selection_A.map((x: { id: string }) => x.id).sort());
  const gj = await (await request.get("/api/secteurs/secteurs.geojson")).json();
  expect(gj.features).toHaveLength(r.secteurs.length);
  for (const f of gj.features.slice(0, 50)) for (const [lon, lat] of f.geometry.coordinates[0]) { expect(lon).toBeGreaterThan(-8.5); expect(lon).toBeLessThan(-7); expect(lat).toBeGreaterThan(31.5); expect(lat).toBeLessThan(33); }
  for (const href of await page.locator(".sect .tool-files a").evaluateAll((as) => as.map((a) => (a as HTMLAnchorElement).getAttribute("href")!)))
    expect((await request.head(href)).ok(), href).toBeTruthy();
  expect((await request.get("/api/secteurs/../protocole.json")).ok()).toBeFalsy();
});
