import { useEffect, useMemo, useState } from "react";
import { DateTimeline } from "../components/DateTimeline";
import { SiteNav } from "../components/SiteNav";

const API = "/api/suivi/";
const OPT = "/historique/optique/";
const ha0 = new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 0 });
const n2 = new Intl.NumberFormat("fr-FR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const pct = new Intl.NumberFormat("fr-FR", { style: "percent", maximumFractionDigits: 0 });
const km2 = (ha: number) => `${n2.format(ha / 100)} km²`;

export interface SurfaceYear {
  annee: number;
  domaine_observe_ha: number;
  residus_ha: number;
  remaniee_lisse_ha: number;
  classe_4_ha: number;
  exploitee_cumulee_ha: number;
  nouvelle_exploitee_ha: number | null;
}
interface ClassScore { nom: string; pixels: number; rectangles: number; precision: number | null; rappel: number | null; f1: number | null }
export interface Summary {
  run_id: string;
  nature: string;
  etiquettes_version: string;
  calcul_optique: string;
  annees: number[];
  domaine_ha: number;
  surfaces: SurfaceYear[];
  validation: { exactitude_globale: number; pixels: number; par_classe: Record<string, ClassScore>; portee: string;
    matrice_confusion: { ordre: number[]; lignes_reference_colonnes_prediction: number[][] } };
  importance_variables: Record<string, number>;
}

export function isSummary(x: unknown): x is Summary {
  const s = x as Summary;
  return !!s && typeof s.run_id === "string" && Array.isArray(s.surfaces) && s.surfaces.length > 0
    && s.surfaces.every((r) => typeof r.annee === "number" && typeof r.residus_ha === "number" && typeof r.exploitee_cumulee_ha === "number")
    && typeof s.validation?.exactitude_globale === "number";
}

const LEGEND = [
  { k: 3, label: "Résidus (stériles en cordons et verses)", color: "rgb(196 72 42)" },
  { k: 2, label: "Surface remaniée claire et lisse (fosse, front, aire nivelée)", color: "rgb(246 236 210)" },
  { k: 4, label: "Installations et stocks", color: "rgb(44 92 196)" },
];

/** Two series on one axis (both in hectares): cumulated exploited footprint and residue surface, the shown year marked. */
function Evolution({ rows, year }: { rows: SurfaceYear[]; year: number }) {
  const W = 640, H = 230, L = 52, R = 150, T = 14, B = 26;
  const max = Math.max(...rows.map((r) => Math.max(r.exploitee_cumulee_ha, r.residus_ha))) * 1.1;
  const step = max > 2000 ? 500 : max > 800 ? 200 : 100;
  const x = (i: number) => L + (W - L - R) * (rows.length === 1 ? 0.5 : i / (rows.length - 1));
  const y = (v: number) => T + (H - T - B) * (1 - v / max);
  const line = (k: "exploitee_cumulee_ha" | "residus_ha") => rows.map((r, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(r[k]).toFixed(1)}`).join(" ");
  const sel = rows.findIndex((r) => r.annee === year);
  const last = rows.length - 1;
  return (
    <figure className="suivi-chart">
      <figcaption>Évolution des surfaces dans le domaine minier (hectares)</figcaption>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Évolution de la surface exploitée cumulée et de la surface de résidus ; valeurs dans le tableau ci-dessous">
        {Array.from({ length: Math.floor(max / step) + 1 }, (_, i) => i * step).map((t) => (
          <g key={t}><line x1={L} x2={W - R} y1={y(t)} y2={y(t)} className="suivi-chart__grid" />
            <text x={L - 6} y={y(t) + 4} textAnchor="end" className="suivi-chart__tick">{ha0.format(t)}</text></g>
        ))}
        {sel >= 0 ? <line x1={x(sel)} x2={x(sel)} y1={T} y2={H - B} className="suivi-chart__now" /> : null}
        <path d={line("exploitee_cumulee_ha")} className="suivi-chart__line suivi-chart__line--exploitee" />
        <path d={line("residus_ha")} className="suivi-chart__line suivi-chart__line--residus" />
        {rows.map((r, i) => (
          <g key={r.annee}>
            <title>{`${r.annee} : exploitée cumulée ${ha0.format(r.exploitee_cumulee_ha)} ha, résidus ${ha0.format(r.residus_ha)} ha`}</title>
            <rect x={x(i) - 18} y={T} width={36} height={H - T - B} className="suivi-chart__hit" />
            <circle cx={x(i)} cy={y(r.exploitee_cumulee_ha)} r={i === sel ? 5 : 3.5} className="suivi-chart__dot suivi-chart__dot--exploitee" />
            <circle cx={x(i)} cy={y(r.residus_ha)} r={i === sel ? 5 : 3.5} className="suivi-chart__dot suivi-chart__dot--residus" />
            <text x={x(i)} y={H - 8} textAnchor="middle" className="suivi-chart__tick">{r.annee}</text>
          </g>
        ))}
        <text x={x(last) + 10} y={y(rows[last].exploitee_cumulee_ha) + 4} className="suivi-chart__label">Exploitée cumulée</text>
        <text x={x(last) + 10} y={y(rows[last].residus_ha) + 4} className="suivi-chart__label">Résidus</text>
      </svg>
      <ul className="suivi-chart__legend">
        <li><span className="suivi-swatch suivi-swatch--exploitee" />Surface exploitée cumulée</li>
        <li><span className="suivi-swatch suivi-swatch--residus" />Surface de résidus</li>
      </ul>
    </figure>
  );
}

export function SuiviSurfaces() {
  const [data, setData] = useState<Summary | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);
  const [year, setYear] = useState<number | null>(() => Number(new URLSearchParams(window.location.search).get("annee")) || null);
  const [opacity, setOpacity] = useState(80);
  const [showClasses, setShowClasses] = useState(true);
  useEffect(() => { document.title = "NASA in Mining — Benguerir : suivi des surfaces de résidus et d’exploitation"; }, []);
  useEffect(() => {
    const c = new AbortController();
    setError(null);
    fetch(API + "resume.json", { signal: c.signal, cache: "no-cache" })
      .then(async (r) => { if (!r.ok) throw new Error(`HTTP ${r.status}`); const b: unknown = await r.json(); if (!isSummary(b)) throw new Error("format du résumé non reconnu"); return b; })
      .then((b) => { setData(b); setYear((y) => (y && b.annees.includes(y) ? y : b.annees[b.annees.length - 1])); })
      .catch((e) => { if (!c.signal.aborted) setError(String(e.message ?? e)); });
    return () => c.abort();
  }, [attempt]);
  useEffect(() => { if (year) window.history.replaceState(null, "", `${window.location.pathname}?annee=${year}`); }, [year]);

  const row = useMemo(() => data?.surfaces.find((r) => r.annee === year) ?? null, [data, year]);
  const first = data?.surfaces[0];

  return (
    <>
      <header className="masthead">
        <a className="skip" href="#main">Aller au contenu</a>
        <div className="masthead__top"><SiteNav current="suivi" /></div>
        <h1 className="masthead__title">Suivi des surfaces de résidus et d’exploitation</h1>
        <p className="masthead__tagline">
          Mine de phosphate de Benguerir, étés 2018 à 2025. Chaque année, une forêt aléatoire classe les pixels Sentinel‑2 à 10 m
          en résidus, surfaces remaniées, installations ou terrain hors exploitation.
        </p>
        <p className="presentation">
          Cartes provisoires : le modèle apprend sur des étiquettes tracées par l’agent de programmation, qu’aucune personne n’a encore vérifiées.
          Aucune donnée terrain ni de l’exploitant n’est utilisée.
        </p>
      </header>
      <main id="main" className="suivi">
        {error ? (
          <div role="alert"><p>Le résultat du suivi n’a pas pu être chargé ({error}). Vérifiez que le calcul est publié et que le serveur local tourne.</p>
            <button type="button" className="btn" onClick={() => setAttempt((a) => a + 1)}>Réessayer</button></div>
        ) : !data || !row || !year ? <p role="status">Chargement des cartes et des surfaces…</p> : (
          <>
            <DateTimeline
              label="Année affichée"
              unit="year"
              lanes={[{ id: "ete", label: "Été" }]}
              items={data.annees.map((a) => ({ id: String(a), start: `${a}-06-15`, end: `${a}-08-15`, lane: "ete", label: `Été ${a}`, short: String(a) }))}
              value={String(year)}
              onChange={(id) => setYear(Number(id))}
              stepMs={1800}
              detail="Composite Sentinel‑2 de juin à août"
            />
            <div className="suivi-layout">
              <section className="suivi-map" aria-label={`Carte de l’été ${year}`}>
                <div className="suivi-map__controls">
                  <label><input type="checkbox" checked={showClasses} onChange={(e) => setShowClasses(e.target.checked)} /> Classes calculées</label>
                  <label className="suivi-map__opacity">Opacité des classes
                    <input type="range" min={0} max={100} step={5} value={opacity} disabled={!showClasses}
                      aria-valuetext={`${opacity} %`} onChange={(e) => setOpacity(Number(e.target.value))} /></label>
                </div>
                <div className="suivi-map__frame" data-year={year}>
                  <img src={`${OPT}ete-${year}.png`} alt={`Composite Sentinel‑2 en couleurs naturelles, été ${year}`} width={1632} height={2032} />
                  {showClasses ? <img src={`${API}classes-${year}.png`} alt={`Classes calculées pour l’été ${year}`} width={1632} height={2032}
                    style={{ opacity: opacity / 100 }} className="suivi-map__classes" /> : null}
                  <img src={`${API}hors-domaine.png`} alt="" aria-hidden="true" width={1632} height={2032} className="suivi-map__mask" />
                </div>
                <ul className="suivi-legend" aria-label="Légende">
                  {LEGEND.map((l) => <li key={l.k}><span style={{ background: l.color }} />{l.label}</li>)}
                  <li><span className="suivi-legend__none" />Hors exploitation (non coloré)</li>
                  <li><span className="suivi-legend__mask" />Hors domaine de comptage</li>
                </ul>
                <p className="small muted">Nord en haut ; grille de 10 m ; domaine de comptage : polygones miniers de Maus et al. (2022) élargis de 1,5 km.</p>
              </section>

              <aside className="suivi-measures" aria-labelledby="suivi-m">
                <h2 id="suivi-m">Été {year}</h2>
                <dl>
                  <div className="suivi-kpi suivi-kpi--residus"><dt>Surface de résidus</dt>
                    <dd>{ha0.format(row.residus_ha)} <span>ha</span></dd><dd className="suivi-kpi__sub">{km2(row.residus_ha)}{first && year !== first.annee ? ` · ${row.residus_ha >= first.residus_ha ? "+" : "−"}${ha0.format(Math.abs(row.residus_ha - first.residus_ha))} ha depuis ${first.annee}` : ""}</dd></div>
                  <div className="suivi-kpi suivi-kpi--exploitee"><dt>Surface exploitée cumulée depuis {first?.annee}</dt>
                    <dd>{ha0.format(row.exploitee_cumulee_ha)} <span>ha</span></dd><dd className="suivi-kpi__sub">{km2(row.exploitee_cumulee_ha)}</dd></div>
                  <div className="suivi-kpi"><dt>Nouvelle surface exploitée dans l’année</dt>
                    <dd>{row.nouvelle_exploitee_ha === null ? "—" : <>{ha0.format(row.nouvelle_exploitee_ha)} <span>ha</span></>}</dd>
                    <dd className="suivi-kpi__sub">{row.nouvelle_exploitee_ha === null ? "première année : pas d’accroissement mesurable" : `soit ${ha0.format(row.nouvelle_exploitee_ha * 10_000)} m² ouverts depuis l’été précédent`}</dd></div>
                  <div className="suivi-kpi"><dt>Surface remaniée claire et lisse</dt>
                    <dd>{ha0.format(row.remaniee_lisse_ha)} <span>ha</span></dd><dd className="suivi-kpi__sub">fosses, fronts et aires nivelées confondus</dd></div>
                </dl>
                <p className={row.domaine_observe_ha < 0.95 * data.domaine_ha ? "notice small" : "small muted"}>
                  Surfaces comptées sur {ha0.format(row.domaine_observe_ha)} ha observés du domaine minier ({pct.format(row.domaine_observe_ha / data.domaine_ha)}).
                  {row.domaine_observe_ha < 0.95 * data.domaine_ha ? " Une partie du domaine est masquée (nuages ou ombres) : les surfaces de cette année sont sous‑estimées." : ""}
                </p>
              </aside>
            </div>

            <Evolution rows={data.surfaces} year={year} />

            <div className="table-wrap">
              <table className="suivi-table">
                <caption>Surfaces par année (hectares ; 1 ha = 10 000 m²)</caption>
                <thead><tr><th scope="col">Été</th><th scope="col">Résidus</th><th scope="col">Remaniée lisse</th><th scope="col">Installations</th>
                  <th scope="col">Exploitée cumulée</th><th scope="col">Nouvelle exploitée</th></tr></thead>
                <tbody>{data.surfaces.map((r) => (
                  <tr key={r.annee} className={r.annee === year ? "is-current" : undefined}>
                    <th scope="row"><button type="button" className="suivi-link" onClick={() => setYear(r.annee)}>{r.annee}</button>
                      {r.domaine_observe_ha < 0.95 * data.domaine_ha ? <span className="suivi-note"> · {pct.format(r.domaine_observe_ha / data.domaine_ha)} observé</span> : null}</th>
                    <td>{ha0.format(r.residus_ha)}</td><td>{ha0.format(r.remaniee_lisse_ha)}</td><td>{ha0.format(r.classe_4_ha)}</td>
                    <td>{ha0.format(r.exploitee_cumulee_ha)}</td><td>{r.nouvelle_exploitee_ha === null ? "—" : ha0.format(r.nouvelle_exploitee_ha)}</td>
                  </tr>
                ))}</tbody>
              </table>
            </div>

            <section className="suivi-method" aria-labelledby="suivi-v">
              <h2 id="suivi-v">Fiabilité du modèle</h2>
              <p>
                Validation croisée en 5 plis où chaque rectangle d’étiquettes reste entier : <strong>{pct.format(data.validation.exactitude_globale)}</strong> des
                {" "}{ha0.format(data.validation.pixels)} pixels étiquetés sont retrouvés sur des secteurs que le modèle n’a pas vus. {data.validation.portee}
              </p>
              <table className="suivi-table suivi-table--small">
                <caption>Scores par classe (validation croisée)</caption>
                <thead><tr><th scope="col">Classe</th><th scope="col">Rectangles</th><th scope="col">Précision</th><th scope="col">Rappel</th><th scope="col">F1</th></tr></thead>
                <tbody>{Object.entries(data.validation.par_classe).map(([k, c]) => (
                  <tr key={k}><th scope="row">{c.nom}</th><td>{c.rectangles}</td>
                    <td>{c.precision === null ? "—" : pct.format(c.precision)}</td><td>{c.rappel === null ? "—" : pct.format(c.rappel)}</td><td>{c.f1 === null ? "—" : n2.format(c.f1)}</td></tr>
                ))}</tbody>
              </table>
              <h3>Pourquoi l’optique plutôt que le radar</h3>
              <p>Les bandes Sentinel‑2 à 10 m distinguent la nature des surfaces (stériles, phosphate mis à nu, sol naturel, bâti), alors que la rétrodiffusion radar à 30 m
                mêle rugosité et humidité. Les étiquettes se tracent de toute façon sur l’image optique, et les étés de Benguerir sont sans nuages.</p>
              <h3>Limites</h3>
              <ul>
                <li>Les étiquettes ({data.etiquettes_version}) sont celles de l’agent ; une relecture par l’équipe, puis un nouveau calcul, sont nécessaires avant tout usage.</li>
                <li>À 10 m, une fosse ouverte et un remblai nivelé se ressemblent : ils sont réunis dans la classe « surface remaniée claire et lisse ».</li>
                <li>Une surface ouverte puis remblayée entre deux étés n’est vue que par son état final.</li>
                <li>Aucun échantillon de référence indépendant : les surfaces ne sont pas corrigées des erreurs de classification.</li>
              </ul>
              <p className="small muted">
                Exécution <code translate="no">{data.run_id}</code> · images du calcul optique <code translate="no">{data.calcul_optique}</code> ·{" "}
                <a href={`${API}surfaces.csv`}>surfaces (CSV)</a> · <a href={`${API}classes-${year}.tif`}>classes {year} (GeoTIFF)</a> ·{" "}
                <a href={`${API}empreinte-cumulee.tif`}>empreinte cumulée (GeoTIFF)</a> · <a href={`${API}resume.json`}>résumé</a> · <a href={`${API}manifest.json`}>manifeste</a>
              </p>
            </section>
          </>
        )}
      </main>
    </>
  );
}
