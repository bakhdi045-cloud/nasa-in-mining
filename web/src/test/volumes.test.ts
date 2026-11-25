import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { DEFAULTS, PARAMS, bounds, intervals, readHypotheses, scenario, toCsv, total, writeHypotheses, type SurfaceRow } from "../volumes/model";

// the published optical run (vitest runs from web/)
const OPT = resolve(process.cwd(), "..", "cases/benguerir-opera-history/output/optique");
const resume = JSON.parse(readFileSync(resolve(OPT, "resume.json"), "utf-8"));
const [head, ...lines] = readFileSync(resolve(OPT, "surfaces.csv"), "utf-8").trim().split(/\r?\n/);
const rows = lines.map((l) => Object.fromEntries(l.split(",").map((v, i) => [head.split(",")[i], v])) as unknown as SurfaceRow);
const cellHa = resume.grid.resolution ** 2 / 10_000;
const list = intervals(rows, resume.threshold, cellHa);
const row = (pair: string, zone: string) => rows.find((r) => r.pair === pair && r.zone === zone && Number(r.threshold) === resume.threshold)!;

describe("scénario de volumes", () => {
  it("ne garde que les intervalles d’un été au suivant, au seuil publié", () => {
    expect(list.map((i) => i.pair)).toEqual(["2018-2019", "2019-2020", "2020-2021", "2021-2022", "2022-2023", "2023-2024", "2024-2025"]);
  });

  it("retire du changement de l’emprise ce que le taux du témoin y aurait produit", () => {
    const s = row("2018-2019", "study"), c = row("2018-2019", "control_screened");
    const expected = Number(s.changed_ha) - (Number(c.changed_ha) / Number(c.common_ha)) * Number(s.common_ha);
    expect(list[0].excessHa).toBeCloseTo(expected, 6);
    expect(list[0].rawHa).toBe(Number(s.changed_ha));
    expect(list.every((i) => i.excessHa >= 0 && i.confirmedHa >= 0)).toBe(true);
    expect(list.filter((i) => i.unstableControl).map((i) => i.pair)).toEqual(["2021-2022", "2022-2023"]);
  });

  it("volume = surface excavée × profondeur, réparti entre phosphate et stériles", () => {
    const [r] = scenario(list, DEFAULTS);
    const m2 = list[0].excessHa * DEFAULTS.excavatedShare / 100 * 10_000;
    expect(r.totalMm3).toBeCloseTo(m2 * DEFAULTS.depth / 1e6, 9);
    expect(r.oreMm3 + r.wasteMm3).toBeCloseTo(r.totalMm3, 9);
    expect(r.oreMt).toBeCloseTo(m2 * DEFAULTS.oreThickness / 1e6 * DEFAULTS.oreCoefficient, 9);
    expect(r.wasteMt).toBeCloseTo(m2 * (DEFAULTS.depth - DEFAULTS.oreThickness) / 1e6 * DEFAULTS.wasteDensity, 9);
  });

  it("le phosphate ne dépasse jamais la profondeur excavée", () => {
    const [r] = scenario(list, { ...DEFAULTS, depth: 10, oreThickness: 15 });
    expect(r.wasteMm3).toBe(0);
    expect(r.oreMm3).toBeCloseTo(r.totalMm3, 9);
  });

  it("la plage encadre le scénario central et la source « brute » est la plus grande", () => {
    const { low, high } = bounds(list, DEFAULTS);
    const mid = total(scenario(list, DEFAULTS)).totalMm3;
    expect(total(low).totalMm3).toBeLessThan(mid);
    expect(total(high).totalMm3).toBeGreaterThan(mid);
    expect(total(scenario(list, { ...DEFAULTS, source: "raw" })).totalMm3).toBeGreaterThan(mid);
  });

  it("les hypothèses passent par l’URL, bornées à leur plage", () => {
    expect(writeHypotheses(DEFAULTS)).toBe("");
    const h = readHypotheses("?profondeur=45&part=200&densite=1,9&surface=confirmed&phosphate=abc");
    expect(h).toMatchObject({ depth: 45, excavatedShare: PARAMS.find((p) => p.key === "excavatedShare")!.max, wasteDensity: 1.9, source: "confirmed", oreThickness: DEFAULTS.oreThickness });
    expect(readHypotheses(writeHypotheses(h))).toEqual(h);
  });

  it("le CSV porte les hypothèses avec les résultats et signale la valeur provisoire", () => {
    const csv = toCsv(scenario(list, DEFAULTS), DEFAULTS, "RUN");
    expect(csv).toContain("pas une mesure");
    expect(csv).toContain("Profondeur moyenne excavée (recouvrement compris) : 30 m");
    expect(csv).toContain("(valeur provisoire)");
    expect(csv.trim().split("\n").filter((l) => /^\d{4}-\d{4},/.test(l))).toHaveLength(7);
  });
});
