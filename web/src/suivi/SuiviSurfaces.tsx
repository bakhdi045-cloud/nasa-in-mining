import { useEffect, useMemo, useRef, useState, type KeyboardEvent, type ReactNode } from "react";
import { DateTimeline } from "../components/DateTimeline";
import { SiteNav } from "../components/SiteNav";
import { BarChart, LineChart, linearTrend, movingAverage } from "./charts";

const API = "/api/suivi/";
const EVO = API + "evolution/";
const OPT = "/historique/optique/";
const ha0 = new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 0 });
const n2 = new Intl.NumberFormat("fr-FR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const pct = new Intl.NumberFormat("fr-FR", { style: "percent", maximumFractionDigits: 0 });
const km2 = (ha: number) => `${n2.format(ha / 100)} km²`;
const pctSigned = (v: number) => `${v >= 0 ? "+" : "−"}${new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 1 }).format(Math.abs(100 * v))} %`;
const signed = (v: number) => `${v >= 0 ? "+" : "−"}${ha0.format(Math.abs(v))}`;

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
  /** natural-colour backgrounds published with the classification (summers not covered by the optical atlas) */
  fonds?: Record<string, string>;
  scenes_par_annee?: Record<string, { id: string; date: string; catalogue: string }[]>;
  raccord_2018?: Raccord;
}
interface Raccord {
  scenes: string[];
  accord_pixels: number;
  residus_ha: { earth_search: number; planetary_computer: number; ecart_relatif: number };
  exploitee_annee_ha: { earth_search: number; planetary_computer: number; ecart_relatif: number };
  passage_ha?: { ordre: number[]; lignes_earth_search_colonnes_planetary_computer: number[][] };
  critere: string;
  satisfait: boolean;
}
const MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."];
const jour = (iso: string) => `${Number(iso.slice(8, 10))} ${MOIS[Number(iso.slice(5, 7)) - 1]}`;
/** background image of a summer: the optical atlas, or the composite published with the classification */
export function fondUrl(s: Summary, y: number) {
  const f = s.fonds?.[String(y)];
  return f ? API + f : `${OPT}ete-${y}.png`;
}
/** summers whose images come from another catalogue than the one of the labelled years */
export function autreCatalogue(s: Summary, y: number) {
  return (s.scenes_par_annee?.[String(y)] ?? []).some((x) => x.catalogue !== "earth-search");
}
export interface Transition { de: number; a: number; observe_deux_etes_ha: number; t1_ha: number; t2_ha: number; t3_ha: number; t4_ha: number; t5_ha: number; ouverture_annee_ha: number }
export interface Evolution {
  annees: number[];
  couleurs_annees: string[];
  changements: Record<string, { nom: string; couleur: string }>;
  deja_exploite_ha: number;
  transitions: Transition[];
}

export function isSummary(x: unknown): x is Summary {
  const s = x as Summary;
  return !!s && typeof s.run_id === "string" && Array.isArray(s.surfaces) && s.surfaces.length > 0
    && s.surfaces.every((r) => typeof r.annee === "number" && typeof r.residus_ha === "number" && typeof r.exploitee_cumulee_ha === "number")
    && typeof s.validation?.exactitude_globale === "number";
}
export function isEvolution(x: unknown): x is Evolution {
  const e = x as Evolution;
  return !!e && Array.isArray(e.annees) && Array.isArray(e.transitions) && e.transitions.every((t) => typeof t.a === "number" && typeof t.t1_ha === "number")
    && typeof e.changements === "object" && Array.isArray(e.couleurs_annees);
}

/* ------------------------------------------------------------------ state in the URL */
export type Vue = "generale" | "cartes" | "courbes" | "donnees";
export type Couche = "classes" | "changements" | "ouverture" | "residus" | "comparer";
const VUES: { id: Vue; label: string }[] = [
  { id: "generale", label: "Vue générale" }, { id: "cartes", label: "Cartes d’évolution" },
  { id: "courbes", label: "Courbes de suivi" }, { id: "donnees", label: "Données et méthode" },
];
const COUCHES: { id: Couche; label: string; aide: string }[] = [
  { id: "classes", label: "État du site", aide: "Résidus, surfaces remaniées et installations de l’été choisi" },
  { id: "changements", label: "Changements de l’année", aide: "Ce qui a changé depuis l’été précédent" },
  { id: "ouverture", label: "Année d’ouverture", aide: "Premier été où chaque secteur apparaît exploité" },
  { id: "residus", label: "Année des résidus", aide: "Premier été où chaque secteur est couvert de résidus" },
  { id: "comparer", label: "Comparer deux étés", aide: "Rideau entre deux états du site" },
];
interface UrlState { vue: Vue; couche: Couche; annee: number | null; avec: number | null }
function readState(): UrlState {
  const q = new URLSearchParams(window.location.search);
  const vue = VUES.some((v) => v.id === q.get("vue")) ? (q.get("vue") as Vue) : "generale";
  const couche = COUCHES.some((c) => c.id === q.get("couche")) ? (q.get("couche") as Couche) : "classes";
  return { vue, couche, annee: Number(q.get("annee")) || null, avec: Number(q.get("avec")) || null };
}
function writeState(s: UrlState) {
  const q = new URLSearchParams();
  if (s.vue !== "generale") q.set("vue", s.vue);
  if (s.vue === "cartes") { q.set("couche", s.couche); if (s.annee) q.set("annee", String(s.annee)); if (s.couche === "comparer" && s.avec) q.set("avec", String(s.avec)); }
  const str = q.toString();
  window.history.replaceState(null, "", `${window.location.pathname}${str ? `?${str}` : ""}`);
}

/* ------------------------------------------------------------------ tabs */
function Tabs({ value, onChange }: { value: Vue; onChange: (v: Vue) => void }) {
  const refs = useRef<(HTMLButtonElement | null)[]>([]);
  const onKey = (e: KeyboardEvent<HTMLDivElement>) => {
    const i = VUES.findIndex((v) => v.id === value);
    const next = e.key === "ArrowRight" ? (i + 1) % VUES.length : e.key === "ArrowLeft" ? (i - 1 + VUES.length) % VUES.length
      : e.key === "Home" ? 0 : e.key === "End" ? VUES.length - 1 : -1;
    if (next < 0) return;
    e.preventDefault();
    onChange(VUES[next].id);
    refs.current[next]?.focus();
  };
  return (
    <div className="tool-tabs" role="tablist" aria-label="Sections de l’outil de suivi" onKeyDown={onKey}>
      {VUES.map((v, i) => (
        <button key={v.id} ref={(el) => { refs.current[i] = el; }} type="button" role="tab" id={`tab-${v.id}`} aria-controls={`panel-${v.id}`}
          aria-selected={v.id === value} tabIndex={v.id === value ? 0 : -1} onClick={() => onChange(v.id)}>{v.label}</button>
      ))}
    </div>
  );
}

/* ------------------------------------------------------------------ map */
const DISPLAY_CLASSES = [
  { k: 3, label: "Résidus (stériles en cordons et verses)", color: "var(--c-residus)" },
  { k: 2, label: "Surface remaniée claire et lisse (fosse, front, aire nivelée)", color: "var(--c-lisse)" },
  { k: 4, label: "Installations et stocks", color: "var(--c-install)" },
];

function MapFrame({ children, label, zoom }: { children: ReactNode; label: string; zoom: number }) {
  return (
    <div className="tool-map__viewport" tabIndex={0} role="region" aria-label={`${label} ; flèches pour défiler après agrandissement`}>
      <div className="tool-map__plane" style={{ height: `${zoom * 100}%` }}>{children}</div>
    </div>
  );
}
const Layer = ({ src, alt = "", className, style }: { src: string; alt?: string; className?: string; style?: React.CSSProperties }) =>
  <img src={src} alt={alt} aria-hidden={alt ? undefined : true} width={1632} height={2032} className={className} style={style} />;

function Swatch({ color, line = false }: { color: string; line?: boolean }) {
  return <span className={line ? "tool-swatch tool-swatch--line" : "tool-swatch"} style={{ background: color }} />;
}

/* ------------------------------------------------------------------ page */
export function SuiviSurfaces() {
  const [data, setData] = useState<Summary | null>(null);
  const [evo, setEvo] = useState<Evolution | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);
  const [st, setSt] = useState<UrlState>(readState);
  const [zoom, setZoom] = useState(1);
  const [opacity, setOpacity] = useState(85);
  const [types, setTypes] = useState<Set<string>>(new Set(["1", "2", "3"]));
  const [rideau, setRideau] = useState(50);
  useEffect(() => { document.title = "NASA in Mining — Benguerir : suivi des travaux miniers"; }, []);
  useEffect(() => {
    const c = new AbortController();
    setError(null);
    const get = async (u: string) => { const r = await fetch(u, { signal: c.signal, cache: "no-cache" }); if (!r.ok) throw new Error(`${u} : HTTP ${r.status}`); return r.json() as Promise<unknown>; };
    Promise.all([get(API + "resume.json"), get(EVO + "evolution.json")]).then(([s, e]) => {
      if (!isSummary(s)) throw new Error("format du résumé non reconnu");
      if (!isEvolution(e)) throw new Error("format des cartes d’évolution non reconnu");
      setData(s); setEvo(e);
    }).catch((e) => { if (!c.signal.aborted) setError(String(e.message ?? e)); });
    return () => c.abort();
  }, [attempt]);

  const years = data?.annees ?? [];
  const last = years[years.length - 1], first = years[0];
  const year = st.annee && years.includes(st.annee) ? st.annee : last;
  const changeYear = year === first ? years[1] : year;
  const avec = st.avec && years.includes(st.avec) && st.avec !== year ? st.avec : first === year ? last : first;
  const set = (patch: Partial<UrlState>) => setSt((s) => ({ ...s, ...patch }));
  // the link always carries the year actually shown, so that a copied address reopens the same map
  useEffect(() => { if (years.length) writeState({ ...st, annee: st.couche === "changements" ? changeYear : year, avec }); }, [st, years.length, year, changeYear, avec]);
  const row = useMemo(() => data?.surfaces.find((r) => r.annee === year) ?? null, [data, year]);

  const stats = useMemo(() => {
    if (!data) return null;
    const s = data.surfaces, a = s[0], z = s[s.length - 1];
    const opened = s.slice(1).map((r) => r.nouvelle_exploitee_ha ?? 0);
    const trendRes = linearTrend(data.annees, s.map((r) => r.residus_ha));
    const trendCum = linearTrend(data.annees, s.map((r) => r.exploitee_cumulee_ha));
    return {
      a, z, rate: (z.exploitee_cumulee_ha - a.exploitee_cumulee_ha) / (s.length - 1),
      minOpen: Math.min(...opened), maxOpen: Math.max(...opened),
      maxOpenYear: s[1 + opened.indexOf(Math.max(...opened))].annee,
      trendRes, trendCum, cover: z.residus_ha / z.exploitee_cumulee_ha,
    };
  }, [data]);

  if (error) return <Shell><div role="alert"><p>Le suivi n’a pas pu être chargé ({error}). Vérifiez que le calcul est publié et que le serveur local tourne.</p>
    <button type="button" className="btn" onClick={() => setAttempt((a) => a + 1)}>Réessayer</button></div></Shell>;
  if (!data || !evo || !stats || !row) return <Shell><p role="status">Chargement des cartes et des surfaces…</p></Shell>;

  const surf = data.surfaces;
  const tr = (y: number) => evo.transitions.find((t) => t.a === y);
  const yearsFrom = (from: number) => years.filter((y) => y >= from);
  const imagesDe = (y: number) => {
    const sc = data.scenes_par_annee?.[String(y)];
    if (!sc?.length) return "Composite Sentinel‑2 de juin à août";
    return `Composite Sentinel‑2 des ${sc.map((x) => jour(x.date)).join(", ")}${autreCatalogue(data, y) ? " (catalogue Planetary Computer)" : ""}`;
  };
  const anciens = years.filter((y) => autreCatalogue(data, y));
  const rac = data.raccord_2018;
  const homogeneRows = surf.filter((r) => !autreCatalogue(data, r.annee));
  const homogene = anciens.length && homogeneRows.length > 1 ? {
    from: homogeneRows[0].annee,
    rate: (homogeneRows[homogeneRows.length - 1].exploitee_cumulee_ha - homogeneRows[0].exploitee_cumulee_ha) / (homogeneRows.length - 1),
  } : null;
  // smooth reworked surface (class 2) in both versions of 2018, from the transition matrix of the bridge
  const lisse = rac?.passage_ha ? (() => {
    const m = rac.passage_ha.lignes_earth_search_colonnes_planetary_computer, i = rac.passage_ha.ordre.indexOf(2);
    return i < 0 ? null : { a: m[i].reduce((x, v) => x + v, 0), b: m.reduce((x, r) => x + r[i], 0) };
  })() : null;
  const rupture = rac && anciens.length ? ` Rupture de catalogue entre ${anciens[anciens.length - 1]} et ${anciens[anciens.length - 1] + 1} : à dates égales, l’empreinte de l’année ressort ${pctSigned(rac.exploitee_annee_ha.ecart_relatif)} avec l’ancien catalogue.` : "";
  const frise = (label: string, from: number, value: number, onChange: (y: number) => void, detail?: string) => (
    <DateTimeline label={label} unit="year" lanes={[{ id: "ete", label: "Été" }]} stepMs={1800} detail={detail}
      items={yearsFrom(from).map((a) => ({ id: String(a), start: `${a}-06-15`, end: `${a}-08-15`, lane: "ete", label: `Été ${a}`, short: String(a) }))}
      value={String(value)} onChange={(id) => onChange(Number(id))} />
  );

  /* ---------- overview */
  const overview = (
    <>
      <dl className="tool-kpis">
        <div className="tool-kpi tool-kpi--exploitee"><dt>Surface exploitée cumulée, été {last}</dt><dd>{km2(stats.z.exploitee_cumulee_ha)}</dd>
          <dd className="tool-kpi__sub">{signed(stats.z.exploitee_cumulee_ha - stats.a.exploitee_cumulee_ha)} ha depuis {first} ({km2(stats.a.exploitee_cumulee_ha)})</dd></div>
        <div className="tool-kpi tool-kpi--exploitee"><dt>Rythme moyen d’ouverture</dt><dd>{ha0.format(stats.rate)} <span>ha/an</span></dd>
          <dd className="tool-kpi__sub">de {ha0.format(stats.minOpen)} à {ha0.format(stats.maxOpen)} ha selon l’année ; maximum en {stats.maxOpenYear}</dd>
          {homogene ? <dd className="tool-kpi__sub">{ha0.format(homogene.rate)} ha/an sur {homogene.from}–{last}, série d’un seul catalogue</dd> : null}</div>
        <div className="tool-kpi tool-kpi--residus"><dt>Surface de résidus, été {last}</dt><dd>{km2(stats.z.residus_ha)}</dd>
          <dd className="tool-kpi__sub">tendance {first}–{last} : {signed(stats.trendRes.slope)} ha/an</dd></div>
        <div className="tool-kpi tool-kpi--residus"><dt>Part de l’empreinte couverte de résidus</dt><dd>{pct.format(stats.cover)}</dd>
          <dd className="tool-kpi__sub">résidus / surface exploitée cumulée en {last}</dd></div>
      </dl>
      <div className="tool-overview">
        <figure className="tool-overview__map">
          <figcaption className="sc__title">Avancement de l’exploitation, {first}–{last}</figcaption>
          <a href="?vue=cartes&couche=ouverture" onClick={(e) => { e.preventDefault(); set({ vue: "cartes", couche: "ouverture" }); }} className="tool-overview__link"
            aria-label="Ouvrir la carte des années d’ouverture dans les cartes d’évolution">
            <div className="tool-map__static">
              <Layer src={fondUrl(data, last)} alt={`Composite Sentinel‑2, été ${last}`} />
              <Layer src={`${EVO}annee-ouverture.png`} alt="Année d’ouverture de chaque secteur exploité" />
              <Layer src={`${API}hors-domaine.png`} className="tool-map__mask" />
            </div>
          </a>
          <YearLegend evo={evo} />
        </figure>
        <div>
          <LineChart title="Surface exploitée cumulée" unit="ha" years={years} series={[
            { id: "cum", label: "Exploitée cumulée", color: "var(--c-exploitee)", values: surf.map((r) => r.exploitee_cumulee_ha) },
            { id: "tend", label: "Tendance linéaire", color: "var(--c-exploitee)", dashed: true, values: years.map((y) => stats.trendCum.at(y)) },
          ]} minZero={false} note={`Pente de la tendance : ${signed(stats.trendCum.slope)} ha/an sur ${first}–${last} ; elle décrit le passé et ne constitue pas une prévision.${rupture}`} />
          <BarChart title="Surface nouvellement ouverte chaque année" unit="ha" years={years.slice(1)} color="var(--c-exploitee)"
            values={surf.slice(1).map((r) => r.nouvelle_exploitee_ha)} mean={stats.rate} note={rupture ? rupture.trim() + " Les ouvertures de " + anciens.slice(1).concat(anciens[anciens.length - 1] + 1).join(", ") + " sont à lire avec prudence." : undefined} />
        </div>
      </div>
      <section className="tool-howto" aria-labelledby="howto">
        <h2 id="howto">Comment utiliser cet outil</h2>
        <ul>
          <li><b>Cartes d’évolution</b> : état du site par été, changements de l’année, année d’ouverture des secteurs, comparaison de deux étés au rideau.</li>
          <li><b>Courbes de suivi</b> : surfaces exploitées, ouvertures annuelles, résidus, changements et taux de couverture, de {first} à {last}.</li>
          <li><b>Données et méthode</b> : tableaux, fiabilité du modèle, fichiers GeoTIFF et CSV à charger dans un SIG.</li>
        </ul>
        <p className="small muted">Surfaces dans le domaine minier de {km2(data.domaine_ha)} (polygones de Maus et al., 2022, élargis de 1,5 km). Images Sentinel‑2 d’été à 10 m.</p>
      </section>
    </>
  );

  /* ---------- maps */
  const t = tr(changeYear);
  const layerLabel = COUCHES.find((c) => c.id === st.couche)!.label;
  const mapImages = st.couche === "classes" ? <>
      <Layer src={fondUrl(data, year)} alt={`Composite Sentinel‑2 en couleurs naturelles, été ${year}`} />
      <Layer src={`${EVO}affichage-classes-${year}.png`} alt={`Classes calculées pour l’été ${year}`} style={{ opacity: opacity / 100 }} />
    </> : st.couche === "changements" ? <>
      <Layer src={fondUrl(data, changeYear)} alt={`Composite Sentinel‑2 en couleurs naturelles, été ${changeYear}`} />
      {[...types].sort().map((k) => <Layer key={k} src={`${EVO}changements-${changeYear}-${k}.png`} alt={`${evo.changements[k].nom}, été ${changeYear - 1} → ${changeYear}`} />)}
    </> : st.couche === "ouverture" || st.couche === "residus" ? <>
      <Layer src={fondUrl(data, last)} alt={`Composite Sentinel‑2 en couleurs naturelles, été ${last}`} />
      <Layer src={`${EVO}annee-${st.couche === "ouverture" ? "ouverture" : "residus"}.png`} alt={st.couche === "ouverture" ? "Année d’ouverture de chaque secteur exploité" : "Année d’apparition des résidus"} />
    </> : <>
      <Layer src={fondUrl(data, avec)} alt={`Composite, été ${avec}`} />
      <Layer src={`${EVO}affichage-classes-${avec}.png`} alt={`Classes de l’été ${avec} (à gauche du rideau)`} style={{ opacity: opacity / 100 }} />
      <div className="tool-map__right" style={{ clipPath: `inset(0 0 0 ${rideau}%)` }}>
        <Layer src={fondUrl(data, year)} alt={`Composite, été ${year}`} />
        <Layer src={`${EVO}affichage-classes-${year}.png`} alt={`Classes de l’été ${year} (à droite du rideau)`} style={{ opacity: opacity / 100 }} />
      </div>
      <i className="tool-map__divider" style={{ left: `${rideau}%` }} />
    </>;
  const other = surf.find((r) => r.annee === avec)!;
  const maps = (
    <>
      <fieldset className="tool-layers">
        <legend>Carte affichée</legend>
        {COUCHES.map((c) => (
          <label key={c.id} className={st.couche === c.id ? "is-on" : undefined}>
            <input type="radio" name="couche" value={c.id} checked={st.couche === c.id} onChange={() => set({ couche: c.id })} />
            <span><b>{c.label}</b><small>{c.aide}</small></span>
          </label>
        ))}
      </fieldset>
      {st.couche === "classes" ? frise("Été affiché", first, year, (y) => set({ annee: y }), imagesDe(year)) : null}
      {st.couche === "changements" ? frise("Changements jusqu’à l’été", years[1], changeYear, (y) => set({ annee: y }), `Depuis l’été ${changeYear - 1}`) : null}
      {st.couche === "comparer" ? frise("Été à droite du rideau", first, year, (y) => set({ annee: y }), `Comparé à l’été ${avec}, à gauche`) : null}
      <div className="tool-maps">
        <section className="tool-map" aria-label={`Carte : ${layerLabel}`}>
          <div className="tool-map__controls">
            <span className="tool-zoom" role="group" aria-label="Agrandissement">
              {[1, 2, 3].map((z) => <button key={z} type="button" aria-pressed={zoom === z} onClick={() => setZoom(z)}>{z * 100} %</button>)}
            </span>
            {st.couche === "classes" || st.couche === "comparer" ? (
              <label className="tool-range">Opacité des classes
                <input type="range" min={0} max={100} step={5} value={opacity} aria-valuetext={`${opacity} %`} onChange={(e) => setOpacity(Number(e.target.value))} /></label>
            ) : null}
            {st.couche === "comparer" ? (
              <>
                <label className="tool-select">Été à gauche
                  <select value={avec} onChange={(e) => set({ avec: Number(e.target.value) })}>
                    {years.filter((y) => y !== year).map((y) => <option key={y} value={y}>{y}</option>)}
                  </select></label>
                <label className="tool-range">Position du rideau
                  <input type="range" min={0} max={100} value={rideau} aria-valuetext={`${rideau} %`} onChange={(e) => setRideau(Number(e.target.value))} /></label>
              </>
            ) : null}
          </div>
          <MapFrame label={layerLabel} zoom={zoom}>
            {mapImages}
            <Layer src={`${API}hors-domaine.png`} className="tool-map__mask" />
          </MapFrame>
          <p className="small muted">Nord en haut ; pixel de 10 m ; zone grisée : hors du domaine de comptage.</p>
        </section>
        <aside className="tool-side" aria-label="Légende et mesures">
          {st.couche === "classes" ? <>
            <h2>Été {year}</h2>
            <ul className="tool-legend">{DISPLAY_CLASSES.map((c) => <li key={c.k}><Swatch color={c.color} />{c.label}</li>)}
              <li><Swatch color="transparent" />Hors exploitation (non coloré)</li></ul>
            <dl className="tool-measures">
              <div><dt>Résidus</dt><dd>{ha0.format(row.residus_ha)} ha</dd></div>
              <div><dt>Surface remaniée lisse</dt><dd>{ha0.format(row.remaniee_lisse_ha)} ha</dd></div>
              <div><dt>Installations et stocks</dt><dd>{ha0.format(row.classe_4_ha)} ha</dd></div>
              <div><dt>Exploitée cumulée depuis {first}</dt><dd>{ha0.format(row.exploitee_cumulee_ha)} ha</dd></div>
            </dl>
            {autreCatalogue(data, year) ? <p className="notice small">Été sans étiquettes, images d’un autre catalogue : le modèle appris sur 2018–2025 y est appliqué tel quel. Voir « Raccord des catalogues » dans Données et méthode.</p> : null}
            {row.domaine_observe_ha < 0.95 * data.domaine_ha ? <p className="notice small">{pct.format(row.domaine_observe_ha / data.domaine_ha)} du domaine observé (nuages ou ombres) : surfaces sous‑estimées.</p> : null}
          </> : null}
          {st.couche === "changements" && t ? <>
            <h2>Été {changeYear - 1} → {changeYear}</h2>
            <fieldset className="tool-types"><legend>Types de changement</legend>
              {Object.entries(evo.changements).map(([k, c]) => (
                <label key={k}><input type="checkbox" checked={types.has(k)} onChange={(e) => setTypes((s) => { const n = new Set(s); if (e.target.checked) n.add(k); else n.delete(k); return n; })} />
                  <Swatch color={c.couleur} /><span>{c.nom}</span><b>{ha0.format(t[`t${k}_ha` as keyof Transition] as number)} ha</b></label>
              ))}
            </fieldset>
            <p className="small muted">« Ouverture » compte aussi la réouverture de secteurs déjà exploités ; la surface ouverte pour la première fois est de {ha0.format(t.ouverture_annee_ha)} ha.
              « Retour » et « installations nouvelles » sont les types les plus exposés aux erreurs de classement.</p>
          </> : null}
          {st.couche === "ouverture" ? <>
            <h2>Année d’ouverture</h2>
            <YearLegend evo={evo} withAreas />
          </> : null}
          {st.couche === "residus" ? <>
            <h2>Année des résidus</h2>
            <YearLegend evo={evo} residus />
            <p className="small muted">Premier été où le secteur est classé « résidus ». Un remblai nivelé ensuite reste daté de sa première apparition.</p>
          </> : null}
          {st.couche === "comparer" ? <>
            <h2>{avec} ↔ {year}</h2>
            <ul className="tool-legend">{DISPLAY_CLASSES.map((c) => <li key={c.k}><Swatch color={c.color} />{c.label}</li>)}</ul>
            <dl className="tool-measures">
              <div><dt>Résidus</dt><dd>{ha0.format(other.residus_ha)} → {ha0.format(row.residus_ha)} ha</dd><dd className="small">{signed(row.residus_ha - other.residus_ha)} ha</dd></div>
              <div><dt>Exploitée cumulée</dt><dd>{ha0.format(other.exploitee_cumulee_ha)} → {ha0.format(row.exploitee_cumulee_ha)} ha</dd><dd className="small">{signed(row.exploitee_cumulee_ha - other.exploitee_cumulee_ha)} ha</dd></div>
            </dl>
            <p className="small muted">Glisser le rideau ou utiliser les flèches sur le curseur « Position du rideau ».</p>
          </> : null}
        </aside>
      </div>
    </>
  );

  /* ---------- curves */
  const residus = surf.map((r) => r.residus_ha);
  const curves = (
    <div className="tool-curves">
      <LineChart title="Surface exploitée cumulée et tendance" unit="ha" years={years} minZero={false} series={[
        { id: "cum", label: "Exploitée cumulée", color: "var(--c-exploitee)", values: surf.map((r) => r.exploitee_cumulee_ha) },
        { id: "tend", label: "Tendance linéaire", color: "var(--c-exploitee)", dashed: true, values: years.map((y) => stats.trendCum.at(y)) },
      ]} note={`Pente : ${signed(stats.trendCum.slope)} ha/an. L’empreinte cumulée ne peut que croître ; elle accumule aussi les fausses détections isolées.${rupture}`} />
      <BarChart title="Surface ouverte pour la première fois, par année" unit="ha" years={years.slice(1)} color="var(--c-exploitee)"
        values={surf.slice(1).map((r) => r.nouvelle_exploitee_ha)} mean={stats.rate} note={`Déjà exploité à l’été ${first} : ${ha0.format(evo.deja_exploite_ha)} ha.${rupture}`} />
      <LineChart title="Surfaces par type, chaque été" unit="ha" years={years} series={[
        { id: "res", label: "Résidus", color: "var(--c-residus)", values: residus },
        { id: "resma", label: "Résidus, moyenne 3 ans", color: "var(--c-residus)", dashed: true, values: movingAverage(residus) },
        { id: "lisse", label: "Surface lisse", color: "var(--c-lisse)", values: surf.map((r) => r.remaniee_lisse_ha) },
        { id: "inst", label: "Installations", color: "var(--c-install)", values: surf.map((r) => r.classe_4_ha) },
      ]} note="Les variations d’une année à l’autre mêlent évolution réelle et erreurs de classement (2020 ; 2022, observé à 89 %) : la moyenne sur 3 ans montre la tendance." />
      <LineChart title="Changements entre deux étés consécutifs" unit="ha" years={years.slice(1)} series={[
        { id: "t1", label: "Ouverture", color: "var(--c-exploitee)", values: evo.transitions.map((x) => x.t1_ha) },
        { id: "t2", label: "Mise en résidus", color: "var(--c-residus)", values: evo.transitions.map((x) => x.t2_ha) },
        { id: "t3", label: "Nivellement", color: "var(--c-lisse)", values: evo.transitions.map((x) => x.t3_ha) },
      ]} note="Ouverture : hors exploitation devenu surface minière. Mise en résidus : surface lisse devenue cordons. Nivellement : cordons devenus surface lisse." />
      <LineChart title="Part de l’empreinte exploitée couverte de résidus" unit="%" years={years} series={[
        { id: "cov", label: "Résidus / exploitée", color: "var(--c-residus)", values: surf.map((r) => 100 * r.residus_ha / r.exploitee_cumulee_ha) },
      ]} note="Indicateur du remblaiement : une part en hausse signifie que les surfaces exploitées sont remblayées en cordons plus vite qu’elles ne s’ouvrent." />
    </div>
  );

  /* ---------- data */
  const files: [string, string][] = [
    ["Surfaces par année (CSV)", API + "surfaces.csv"], ["Changements par année (CSV)", EVO + "evolution.csv"],
    ["Année d’ouverture (GeoTIFF)", EVO + "annee-ouverture.tif"], ["Année des résidus (GeoTIFF)", EVO + "annee-residus.tif"],
    ["Empreinte cumulée (GeoTIFF)", API + "empreinte-cumulee.tif"], ["Domaine de comptage (GeoJSON)", API + "domaine.geojson"],
    ["Résumé et validation (JSON)", API + "resume.json"], ["Manifeste de la classification", API + "manifest.json"], ["Manifeste des cartes d’évolution", EVO + "manifest.json"],
    ...(rac ? [["Raccord 2018 : classes d’après l’autre catalogue (GeoTIFF)", API + "raccord-2018-classes.tif"] as [string, string]] : []),
  ];
  const donnees = (
    <>
      <div className="table-wrap">
        <table className="tool-table">
          <caption>Surfaces par été (hectares ; 1 ha = 10 000 m²)</caption>
          <thead><tr><th scope="col">Été</th><th scope="col">Résidus</th><th scope="col">Remaniée lisse</th><th scope="col">Installations</th>
            <th scope="col">Exploitée cumulée</th><th scope="col">Ouverte dans l’année</th><th scope="col">Domaine observé</th></tr></thead>
          <tbody>{surf.map((r) => (
            <tr key={r.annee}><th scope="row">{r.annee}</th><td>{ha0.format(r.residus_ha)}</td><td>{ha0.format(r.remaniee_lisse_ha)}</td><td>{ha0.format(r.classe_4_ha)}</td>
              <td>{ha0.format(r.exploitee_cumulee_ha)}</td><td>{r.nouvelle_exploitee_ha === null ? "—" : ha0.format(r.nouvelle_exploitee_ha)}</td>
              <td className={r.domaine_observe_ha < 0.95 * data.domaine_ha ? "tool-warn" : undefined}>{pct.format(r.domaine_observe_ha / data.domaine_ha)}</td></tr>
          ))}</tbody>
        </table>
      </div>
      <div className="table-wrap">
        <table className="tool-table">
          <caption>Changements entre deux étés consécutifs (hectares, pixels observés les deux étés)</caption>
          <thead><tr><th scope="col">Intervalle</th>{Object.values(evo.changements).map((c) => <th key={c.nom} scope="col">{c.nom}</th>)}<th scope="col">Première ouverture</th></tr></thead>
          <tbody>{evo.transitions.map((x) => (
            <tr key={x.a}><th scope="row">{x.de} → {x.a}</th><td>{ha0.format(x.t1_ha)}</td><td>{ha0.format(x.t2_ha)}</td><td>{ha0.format(x.t3_ha)}</td>
              <td>{ha0.format(x.t4_ha)}</td><td>{ha0.format(x.t5_ha)}</td><td>{ha0.format(x.ouverture_annee_ha)}</td></tr>
          ))}</tbody>
        </table>
      </div>
      <section className="tool-method" aria-labelledby="fiab">
        <h2 id="fiab">Fiabilité du modèle</h2>
        <p>Validation croisée en 5 plis où chaque rectangle d’étiquettes reste entier : <strong>{pct.format(data.validation.exactitude_globale)}</strong> des {ha0.format(data.validation.pixels)} pixels
          étiquetés sont retrouvés sur des secteurs que le modèle n’a pas vus. {data.validation.portee}</p>
        <table className="tool-table tool-table--small">
          <caption>Scores par classe</caption>
          <thead><tr><th scope="col">Classe</th><th scope="col">Rectangles</th><th scope="col">Précision</th><th scope="col">Rappel</th><th scope="col">F1</th></tr></thead>
          <tbody>{Object.entries(data.validation.par_classe).map(([k, c]) => (
            <tr key={k}><th scope="row">{c.nom}</th><td>{c.rectangles}</td><td>{c.precision === null ? "—" : pct.format(c.precision)}</td>
              <td>{c.rappel === null ? "—" : pct.format(c.rappel)}</td><td>{c.f1 === null ? "—" : n2.format(c.f1)}</td></tr>
          ))}</tbody>
        </table>
        <h2>Méthode</h2>
        <p>Chaque été, une forêt aléatoire (300 arbres) classe chaque pixel Sentinel‑2 de 10 m d’après six bandes, cinq indices et la texture locale.
          Elle apprend sur des rectangles tracés par photo‑interprétation. Les cartes d’évolution sont dérivées des cartes annuelles, sans nouvel apprentissage.
          L’optique a été préférée au radar : à 10 m, elle distingue la nature des surfaces, alors que la rétrodiffusion radar à 30 m mêle rugosité et humidité.</p>
        {rac && anciens.length ? <>
          <h2 id="raccord">Raccord des catalogues (été 2018)</h2>
          <p>Les étés {anciens[0]}–{anciens[anciens.length - 1]} viennent du catalogue Planetary Computer : le catalogue des autres étés n’a pas d’images Sentinel‑2A
            de ces années. Pour mesurer l’effet de ce changement, l’été 2018 a été recalculé à partir des mêmes dates prises dans ce catalogue et classé avec le même modèle.</p>
          <table className="tool-table tool-table--small">
            <caption>Été 2018, mêmes dates, deux catalogues (hectares, pixels observés dans les deux versions)</caption>
            <thead><tr><th scope="col">Surface</th><th scope="col">Série publiée</th><th scope="col">Autre catalogue</th><th scope="col">Écart</th></tr></thead>
            <tbody>
              <tr><th scope="row">Résidus</th><td>{ha0.format(rac.residus_ha.earth_search)}</td><td>{ha0.format(rac.residus_ha.planetary_computer)}</td><td>{pctSigned(rac.residus_ha.ecart_relatif)}</td></tr>
              <tr><th scope="row">Empreinte de l’année (lisse + résidus)</th><td>{ha0.format(rac.exploitee_annee_ha.earth_search)}</td><td>{ha0.format(rac.exploitee_annee_ha.planetary_computer)}</td><td>{pctSigned(rac.exploitee_annee_ha.ecart_relatif)}</td></tr>
              {lisse ? <tr><th scope="row">Surface remaniée lisse</th><td>{ha0.format(lisse.a)}</td><td>{ha0.format(lisse.b)}</td><td className={Math.abs(lisse.b / lisse.a - 1) > 0.1 ? "tool-warn" : undefined}>{pctSigned(lisse.b / lisse.a - 1)}</td></tr> : null}
            </tbody>
          </table>
          <p>Pixels classés de la même façon : <strong>{pct.format(rac.accord_pixels)}</strong>. Critère fixé avant le calcul : {rac.critere} — {rac.satisfait ? "satisfait" : "non satisfait"}.
            Le raccord mesure l’effet du catalogue, pas l’exactitude des classes de ces étés.</p>
          {lisse && Math.abs(lisse.b / lisse.a - 1) > 0.1 ? <p className="notice small">Avec l’autre catalogue, le modèle sous‑estime fortement la surface remaniée lisse et une partie de l’empreinte :
            pour {anciens.join(", ")}, la surface lisse et l’empreinte sont probablement trop faibles. Une partie de l’ouverture comptée en 2018 vient donc du changement de catalogue,
            pas des travaux. Les résidus sont plus stables ({pctSigned(rac.residus_ha.ecart_relatif)}).</p> : null}
        </> : null}
        <h2>Limites à connaître avant de planifier</h2>
        <ul>
          <li>Les étiquettes ({data.etiquettes_version}) sont celles de l’agent de programmation ; elles doivent être relues par l’équipe avant tout usage.</li>
          <li>À 10 m, une fosse ouverte et un remblai nivelé se ressemblent : ils sont réunis dans « surface remaniée lisse ».</li>
          <li>Les surfaces ne sont pas corrigées des erreurs de classement : aucun échantillon de référence indépendant n’existe encore.</li>
          {anciens.length ? <li>Les étés {anciens.join(", ")} n’ont pas d’étiquettes : le modèle y est appliqué par transfert. Une erreur de classement en {first} reste dans l’empreinte cumulée de toutes les années suivantes.</li> : null}
          <li>Un secteur ouvert puis remblayé entre deux étés n’est vu que par son état final ; les volumes et tonnages restent hors de portée de ces cartes.</li>
        </ul>
        <h2>Fichiers</h2>
        <ul className="tool-files">{files.map(([l, u]) => <li key={u}><a href={u}>{l}</a></li>)}
          <li>Classes par été (GeoTIFF) : {years.map((y, i) => <span key={y}>{i ? " · " : ""}<a href={`${API}classes-${y}.tif`}>{y}</a></span>)}</li>
          <li>Changements par été (GeoTIFF) : {years.slice(1).map((y, i) => <span key={y}>{i ? " · " : ""}<a href={`${EVO}changements-${y}.tif`}>{y}</a></span>)}</li></ul>
        <p className="small muted">Classification <code translate="no">{data.run_id}</code> · images du calcul optique <code translate="no">{data.calcul_optique}</code></p>
      </section>
    </>
  );

  const panels: Record<Vue, ReactNode> = { generale: overview, cartes: maps, courbes: curves, donnees: donnees };
  return (
    <Shell first={first} tabs={<Tabs value={st.vue} onChange={(v) => set({ vue: v })} />}>
      <div role="tabpanel" id={`panel-${st.vue}`} aria-labelledby={`tab-${st.vue}`} className="tool-panel">{panels[st.vue]}</div>
    </Shell>
  );
}

function YearLegend({ evo, withAreas = false, residus = false }: { evo: Evolution; withAreas?: boolean; residus?: boolean }) {
  return (
    <ul className="tool-legend tool-legend--years" aria-label={residus ? "Année d’apparition des résidus" : "Année d’ouverture"}>
      {evo.annees.map((y, i) => (
        <li key={y}><Swatch color={evo.couleurs_annees[i]} />
          {i === 0 ? (residus ? `Résidus dès ${y}` : `Déjà exploité en ${y}`) : y}
          {withAreas ? <b>{ha0.format(i === 0 ? evo.deja_exploite_ha : evo.transitions[i - 1].ouverture_annee_ha)} ha</b> : null}
        </li>
      ))}
    </ul>
  );
}

function Shell({ children, tabs, first }: { children: ReactNode; tabs?: ReactNode; first?: number }) {
  return (
    <>
      <header className="masthead masthead--tool">
        <a className="skip" href="#main">Aller au contenu</a>
        <div className="masthead__top"><SiteNav current="suivi" /></div>
        <h1 className="masthead__title">Suivi des travaux miniers à Benguerir</h1>
        <p className="masthead__tagline">Surfaces exploitées et résidus, été par été{first ? ` depuis ${first}` : ""}, d’après les images Sentinel‑2 classées par apprentissage automatique.</p>
        <p className="presentation">Cartes provisoires : le modèle apprend sur des étiquettes tracées par l’agent de programmation, qu’aucune personne n’a encore vérifiées. Aucune donnée terrain ni de l’exploitant.</p>
        {tabs}
      </header>
      <main id="main" className="tool">{children}</main>
    </>
  );
}
