/**
 * Scenario of yearly excavated volumes at Benguerir.
 *
 * Nothing here is a volume measurement. The only observed quantity is, for each pair of consecutive summers, the
 * surface whose Sentinel-2 reflectance changed (published run, surfaces.csv), compared with a screened control.
 * Every other quantity is a field hypothesis the reader can change. Default values and ranges come from the public
 * sources documented in docs/agent-history/20261125T102746Z-geologie-volumes and 20261125T103303Z-aster-deblais.
 */

export type SurfaceSource = "excess" | "confirmed" | "raw";

export interface Hypotheses {
  source: SurfaceSource;
  /** Share of the retained changed surface that is newly excavated ground (the rest: dumps, backfill, tracks, other). */
  excavatedShare: number;   // %
  /** Mean depth removed over the newly excavated surface, overburden included. */
  depth: number;            // m
  /** Cumulated thickness of the phosphate layers taken within that depth. */
  oreThickness: number;     // m
  /** Bulk density of the overburden and interlayers (marl). */
  wasteDensity: number;     // t/m³
  /** Phosphate conversion coefficient (THC, units ambiguous in the source). */
  oreCoefficient: number;   // t/m³
}

export type NumericKey = Exclude<keyof Hypotheses, "source">;

export interface ParamSpec {
  key: NumericKey;
  label: string;
  unit: string;
  min: number;
  max: number;
  step: number;
  value: number;
  /** Why this default, in one or two sentences, with its limits. */
  basis: string;
  sources: { label: string; url: string }[];
  /** True when no public figure supports the default: it must be replaced as soon as one is transcribed. */
  provisional?: boolean;
}

const MEMOIRE = { label: "Mémoire FST Marrakech, Boumarete et Asfar, 2014", url: "https://www.saidi.ma/memoires/Boumarete-Asfar-2014.pdf" };
const CHLAHBI = { label: "Chlahbi et al., Minerals, 2023", url: "https://doi.org/10.3390/min13101291" };
const ASTER = { label: "Essai ASTER 2018–2025 du projet", url: "/optique#relief" };

export const PARAMS: ParamSpec[] = [
  {
    key: "excavatedShare", label: "Part du changement qui est une nouvelle excavation", unit: "%", min: 5, max: 60, step: 1, value: 20,
    basis: "Le changement optique mêle fosses, verses, remblais et pistes. Repère : dans l’essai ASTER 2018–2025, 252 ha baissent et 1 051 ha montent au‑delà du seuil, soit 19 % de baisses. Ce repère est fragile (une seule paire, seuil de 56 m).",
    sources: [ASTER],
  },
  {
    key: "depth", label: "Profondeur moyenne excavée (recouvrement compris)", unit: "m", min: 10, max: 60, step: 1, value: 30,
    basis: "Le puits 693 recoupe la couche C3 inférieure entre 25,3 et 27,1 m sous le collet. Les sondages profonds de 60 à 95,5 m bornent la série. La profondeur réelle varie d’un panneau à l’autre.",
    sources: [MEMOIRE, CHLAHBI],
  },
  {
    key: "oreThickness", label: "Épaisseur cumulée des couches phosphatées exploitées", unit: "m", min: 1, max: 15, step: 0.5, value: 5,
    basis: "Valeur provisoire : aucune moyenne publique n’a encore été transcrite. À remplacer par la moyenne des puissances minéralisées des annexes du mémoire. Repères ponctuels : C3 inférieure épaisse de 1,8 m au puits 693 et de 0,7 m au puits 783.",
    sources: [MEMOIRE], provisional: true,
  },
  {
    key: "wasteDensity", label: "Masse volumique des stériles (marne)", unit: "t/m³", min: 1.6, max: 2.2, step: 0.01, value: 1.87,
    basis: "Moyenne de quatre échantillons de marne de tranchée, de 1,824 à 1,917 t/m³ à l’humidité naturelle. Les autres stériles peuvent différer.",
    sources: [CHLAHBI],
  },
  {
    key: "oreCoefficient", label: "Coefficient de conversion du phosphate", unit: "t/m³", min: 1.3, max: 1.8, step: 0.01, value: 1.42,
    basis: "1,42 pour les couches C5 à C2, 1,62 pour C0, C1, SA2 et SB, utilisés pour le tonnage humide criblé. Le mémoire mêle t et m³ pour ce tonnage : unité à confirmer.",
    sources: [MEMOIRE],
  },
];

export const SOURCES: { value: SurfaceSource; label: string; basis: string }[] = [
  { value: "excess", label: "Excès sur le témoin", basis: "Surface changée dans l’emprise moins ce que le taux du témoin y aurait produit : retire le fond de changement naturel (pluie, végétation)." },
  { value: "confirmed", label: "Excès confirmé par deux autres images", basis: "Même calcul limité aux cellules dont le changement est retrouvé sur les deux acquisitions de contrôle." },
  { value: "raw", label: "Changement brut dans l’emprise", basis: "Toute la surface changée, sans retirer le fond du témoin : borne haute." },
];

export const DEFAULTS: Hypotheses = {
  source: "excess",
  ...Object.fromEntries(PARAMS.map((p) => [p.key, p.value])) as Record<NumericKey, number>,
};

/** One row of the published surfaces.csv (all values are strings in the file). */
export interface SurfaceRow {
  pair: string; zone: string; threshold: string; common_cells: string; common_ha: string; changed_ha: string;
  changed_pct: string; repeated_cells: string;
}

export interface Interval {
  pair: string;
  from: number;
  to: number;
  studyHa: number;
  controlPct: number;
  rawHa: number;
  excessHa: number;
  confirmedHa: number;
  /** The control changed a lot (≥ 10 %): the background correction then removes most of the signal. */
  unstableControl: boolean;
}

const num = (s: string) => Number(s);

/** Consecutive-summer intervals at the published threshold; `cellHa` is the area of one grid cell in hectares. */
export function intervals(rows: SurfaceRow[], threshold: number, cellHa: number): Interval[] {
  const at = rows.filter((r) => num(r.threshold) === threshold);
  const pairs = [...new Set(at.map((r) => r.pair))]
    .filter((p) => { const [a, b] = p.split("-").map(Number); return b - a === 1; })
    .sort();
  return pairs.flatMap((pair) => {
    const s = at.find((r) => r.pair === pair && r.zone === "study");
    const c = at.find((r) => r.pair === pair && r.zone === "control_screened");
    if (!s || !c) return [];
    const [from, to] = pair.split("-").map(Number);
    const studyHa = num(s.common_ha);
    const controlRate = num(c.changed_ha) / num(c.common_ha);
    const confirmedRate = num(c.repeated_cells) / num(c.common_cells);
    return [{
      pair, from, to, studyHa, controlPct: 100 * controlRate,
      rawHa: num(s.changed_ha),
      excessHa: Math.max(0, num(s.changed_ha) - controlRate * studyHa),
      confirmedHa: Math.max(0, num(s.repeated_cells) * cellHa - confirmedRate * studyHa),
      unstableControl: controlRate >= 0.1,
    }];
  });
}

export interface YearResult {
  pair: string;
  retainedHa: number;
  excavatedHa: number;
  /** Million m³. */
  totalMm3: number;
  oreMm3: number;
  wasteMm3: number;
  /** Million t. */
  oreMt: number;
  wasteMt: number;
}

export function scenario(list: Interval[], h: Hypotheses): YearResult[] {
  const ore = Math.min(h.oreThickness, h.depth);
  return list.map((iv) => {
    const retainedHa = h.source === "raw" ? iv.rawHa : h.source === "confirmed" ? iv.confirmedHa : iv.excessHa;
    const excavatedHa = retainedHa * h.excavatedShare / 100;
    const m2 = excavatedHa * 10_000;
    const oreMm3 = m2 * ore / 1e6;
    const wasteMm3 = m2 * (h.depth - ore) / 1e6;
    return {
      pair: iv.pair, retainedHa, excavatedHa,
      totalMm3: oreMm3 + wasteMm3, oreMm3, wasteMm3,
      oreMt: oreMm3 * h.oreCoefficient, wasteMt: wasteMm3 * h.wasteDensity,
    };
  });
}

/** All parameters at their lower or upper bound, the surface source unchanged: the spread the hypotheses allow. */
export function bounds(list: Interval[], h: Hypotheses): { low: YearResult[]; high: YearResult[] } {
  const at = (side: "min" | "max"): Hypotheses => ({ ...h, ...Object.fromEntries(PARAMS.map((p) => [p.key, p[side]])) as Record<NumericKey, number> });
  return { low: scenario(list, at("min")), high: scenario(list, at("max")) };
}

export function total(rows: YearResult[]): Omit<YearResult, "pair"> {
  const keys = ["retainedHa", "excavatedHa", "totalMm3", "oreMm3", "wasteMm3", "oreMt", "wasteMt"] as const;
  return Object.fromEntries(keys.map((k) => [k, rows.reduce((s, r) => s + r[k], 0)])) as Omit<YearResult, "pair">;
}

/** Hypotheses in the URL, so that a scenario can be shared and reopened. */
const QUERY: Record<keyof Hypotheses, string> = {
  source: "surface", excavatedShare: "part", depth: "profondeur", oreThickness: "phosphate", wasteDensity: "densite", oreCoefficient: "coefficient",
};

export function readHypotheses(search: string): Hypotheses {
  const q = new URLSearchParams(search);
  const h: Hypotheses = { ...DEFAULTS };
  const src = q.get(QUERY.source);
  if (SOURCES.some((s) => s.value === src)) h.source = src as SurfaceSource;
  for (const p of PARAMS) {
    const raw = q.get(QUERY[p.key]);
    const v = raw === null ? NaN : Number(raw.replace(",", "."));
    if (Number.isFinite(v)) h[p.key] = Math.min(p.max, Math.max(p.min, v));
  }
  return h;
}

export function writeHypotheses(h: Hypotheses): string {
  const q = new URLSearchParams();
  if (h.source !== DEFAULTS.source) q.set(QUERY.source, h.source);
  for (const p of PARAMS) if (h[p.key] !== DEFAULTS[p.key]) q.set(QUERY[p.key], String(h[p.key]));
  const s = q.toString();
  return s ? `?${s}` : "";
}

/** CSV of the scenario, hypotheses first, so that the file is never separated from what produced it. */
export function toCsv(rows: YearResult[], h: Hypotheses, runId: string): string {
  const fmt = (v: number, d: number) => v.toFixed(d);
  const head = [
    "# Scénario de volumes à Benguerir : hypothèses de terrain, pas une mesure",
    `# Surface : ${SOURCES.find((s) => s.value === h.source)!.label} ; calcul optique ${runId}`,
    ...PARAMS.map((p) => `# ${p.label} : ${h[p.key]} ${p.unit}${p.provisional ? " (valeur provisoire)" : ""}`),
    "intervalle,surface_retenue_ha,surface_excavee_ha,volume_total_Mm3,volume_phosphate_Mm3,volume_steriles_Mm3,phosphate_Mt,steriles_Mt",
  ];
  return [...head, ...rows.map((r) => [r.pair, fmt(r.retainedHa, 2), fmt(r.excavatedHa, 2), fmt(r.totalMm3, 3), fmt(r.oreMm3, 3),
    fmt(r.wasteMm3, 3), fmt(r.oreMt, 3), fmt(r.wasteMt, 3)].join(","))].join("\n") + "\n";
}
