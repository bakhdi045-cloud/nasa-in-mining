import { useEffect, useState } from "react";
import type { Layer } from "../contract";
import { API, LoadError } from "../api";
import { I18nContext, makeI18n, useI18n } from "../i18nContext";
import { ZONE_STYLE } from "../components/zoneStyle";
import { StudyMap } from "./StudyMap";
import { SiteNav } from "../components/SiteNav";
import { DateTimeline } from "../components/DateTimeline";

const dateLongFmt = new Intl.DateTimeFormat("fr-FR", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });
const dateLong = { format: (d: Date) => dateLongFmt.format(d).replace(/^1 /, "1er ") };

const labels: Record<string, string> = {
  "pilot.title": "Benguerir · Pilote radar 2025",
  "pilot.link": "Pilote public 2025",
  "pilot.scope": "Étude exploratoire sur archives publiques, sans validation terrain.",
  "pilot.source": "Sentinel-1C (ESA/Copernicus), traité par NASA/JPL OPERA.",
  "pilot.reference": "Dates de référence",
  "pilot.terminal": "Dates du test de persistance",
  "pilot.map": "Carte des variations",
  "pilot.layer": "Couche",
  "pilot.persistence": "Persistance",
  "pilot.delta": "Variation à une date",
  "pilot.support": "Qualité · pixels observés à toutes les dates",
  "pilot.ndvi": "Variation optique du NDVI",
  "pilot.pol": "Polarisation",
  "pilot.date": "Date UTC",
  "pilot.acquisitions": "acquisitions",
  "pilot.grid": "Grille de 30 m",
  "pilot.down": "Baisse persistante",
  "pilot.up": "Hausse persistante",
  "pilot.other": "Autre évolution observée",
  "pilot.mining": "Emprises minières publiées (2019)",
  "pilot.control_screened": "Témoin filtré",
  "pilot.study": "Zone d’étude",
  "pilot.control": "Témoin initial",
  "pilot.sensitivity": "Sensibilité aux témoins et au seuil",
  "pilot.sensitivity_note": "Part des pixels communs franchissant le même seuil signé aux trois dernières dates. Le témoin filtré exclut les emprises minières publiées avec une marge.",
  "pilot.screened_area": "Surface retirée du témoin",
  "pilot.series": "Série temporelle et pluie",
  "pilot.series_note": "Médiane des variations radar par zone en dB. Pluie IMERG sur les trois jours UTC complets précédant chaque acquisition, à l’échelle régionale.",
  "pilot.rain": "Pluie (mm)",
  "pilot.optical": "Comparaison optique",
  "pilot.optical_note": "Sentinel-2 mesure ici deux états de végétation. Les différences saisonnières peuvent contribuer aux variations. Le calendrier des opérations reste inconnu.",
  "pilot.optical_missing": "Comparaison optique indisponible aux dates retenues.",
  "pilot.optical_n": "Pixels communs",
  "pilot.ndvi_median": "Variation médiane de NDVI",
  "pilot.nisar_note": "La série NISAR du dépôt couvre une autre période. La concordance des changements entre radars reste à mesurer sur des dates communes.",
  "pilot.files": "Données et méthode",
  "pilot.unavailable": "Le résultat du pilote est indisponible.",
};

export function pilotLabel(key: string) {
  return labels[key] ?? key;
}

const baseI18n = makeI18n("fr");
const i18n = {
  ...baseI18n,
  t: (key: string, params?: Parameters<typeof baseI18n.t>[1]) => labels[key] ?? baseI18n.t(key, params),
};

const regionNames = ["study", "control", "control_screened"] as const;
type Region = typeof regionNames[number];
type DisplayKind = "persistence" | "delta" | "support" | "ndvi";
interface PilotLayer {
  id: string;
  url: string;
  kind: DisplayKind;
  pol: string | null;
  date: string | null;
  corners: number[][];
  stops?: string[];
  vmin?: number;
  vmax?: number;
}
interface PilotData {
  schema_version: number;
  run_id: string;
  dates: string[];
  reference_dates: string[];
  terminal_dates: string[];
  threshold_db: number;
  buffer_m: number;
  centroid: [number, number];
  exclusion: { excluded_km2: number };
  radar: { track: string; polarizations: string[] };
  layers: PilotLayer[];
  threshold_sensitivity: { pol: string; threshold_db: number; region: Region; observed_fraction: number; persistent_fraction: number | null }[];
  series: { pol: string; date: string; phase: string; rain_mm: number | null; median_db: Record<Region, number | null> }[];
  optical: {
    status: string;
    scenes: { scene: string; date_utc: string; radar_date: string }[];
    summary?: { region: Region; category: string; pixels: number; median_ndvi_change: number | null }[];
  };
}

const pilotFile = (path: string) => `${API}/public-pilot/${path.split("/").map(encodeURIComponent).join("/")}`;
const zoneStyles = {
  study_perimeter: ZONE_STYLE.study_perimeter,
  control_ring: ZONE_STYLE.control_ring,
  mining_2019: { color: "#ff7ad9", width: 1.5, key: "pilot.mining" },
  control_screened: { color: "#74e9ca", width: 1.3, dash: [2, 3], key: "pilot.control_screened" },
};

function PilotResults({ data }: { data: PilotData }) {
  const { t, f } = useI18n();
  const [pol, setPol] = useState(data.radar.polarizations[0]);
  const [kind, setKind] = useState<DisplayKind>("persistence");
  const [day, setDay] = useState(data.dates.at(-1)!);
  const layer = data.layers.find(l => l.kind === kind && (l.pol === null || l.pol === pol) && (kind !== "delta" || l.date === day));
  const result: Layer | undefined = layer ? {
    id: layer.id, url: layer.url, corners: layer.corners, title_key: `pilot.${kind}`, kind: "derived",
    display_note_key: "pilot.grid",
    date_start: kind === "persistence" ? data.terminal_dates[0] : (layer.date ?? undefined),
    date_end: kind === "persistence" ? data.terminal_dates.at(-1) : (layer.date ?? undefined),
    legend: kind === "persistence" ? {
      kind: "categorical", classes: { "-1": [45, 117, 207, 255], "0": [204, 209, 211, 195], "1": [223, 96, 37, 255] },
      class_keys: { "-1": "pilot.down", "0": "pilot.other", "1": "pilot.up" },
    } : { kind: "continuous", stops: layer.stops, vmin: layer.vmin, vmax: layer.vmax, unit: kind === "delta" ? "dB" : undefined },
  } : undefined;
  const stats = data.threshold_sensitivity.filter(r => r.pol === pol);
  const thresholds = [...new Set(stats.map(r => r.threshold_db))].sort((a, b) => a - b);
  const coverage = (region: Region) => stats.find(r => r.region === region)?.observed_fraction ?? null;
  const series = data.series.filter(row => row.pol === pol);
  const dayRow = series.find(row => row.date === day);
  return (
    <main id="main" className="pilot">
      <section>
        <p>{t("pilot.source")} <b>{data.radar.track}</b> · <span dir="ltr">{data.dates[0]} → {data.dates.at(-1)}</span> · {data.dates.length} {t("pilot.acquisitions")}</p>
        <p className="small muted">{t("pilot.reference")} <span dir="ltr">{data.reference_dates.join(" · ")}</span></p>
        <p className="small muted">{t("pilot.terminal")} <span dir="ltr">{data.terminal_dates.join(" · ")}</span></p>
        <div className="pilot-controls">
          <label>{t("pilot.layer")}
            <select value={kind} onChange={e => setKind(e.target.value as DisplayKind)}>
              {(["persistence", "delta", "support", ...(data.optical.status === "computed" ? ["ndvi"] : [])]).map(k => <option key={k} value={k}>{t(`pilot.${k}`)}</option>)}
            </select>
          </label>
          <label>{t("pilot.pol")}<select value={pol} onChange={e => setPol(e.target.value)}>{data.radar.polarizations.map(p => <option key={p}>{p}</option>)}</select></label>
        </div>
        {kind === "delta" && <DateTimeline
          label={t("pilot.date")}
          lanes={[{ id: "s1", label: data.radar.track }]}
          items={data.dates.map(d => ({
            id: d, start: d, lane: "s1", label: dateLong.format(new Date(d)),
            tone: data.reference_dates.includes(d) ? "reference" as const : data.terminal_dates.includes(d) ? "terminal" as const : undefined,
          }))}
          value={day}
          onChange={setDay}
          detail={data.reference_dates.includes(day) ? "Date de référence (cercle ocre)" : data.terminal_dates.includes(day) ? "Date du test de persistance (cercle bleu‑vert)" : "Date intermédiaire"}
        />}
        <StudyMap centroid={data.centroid} zonesUrl="zones.geojson" focus={null} result={result} file={pilotFile}
          resultLabel={t(`pilot.${kind}`)} zoneStyles={zoneStyles} showResultFallback />
        {kind === "delta" && dayRow ? <section className="pilot-day" aria-labelledby="pilot-day-title" data-date={day}>
          <h3 id="pilot-day-title">Mesures du {dateLong.format(new Date(day))} · {pol}</h3>
          <dl>
            {regionNames.map(r => <div key={r}><dt>{t(`pilot.${r}`)}</dt><dd>{f.num(dayRow.median_db[r], 2)} dB</dd></div>)}
            <div><dt>{t("pilot.rain")}</dt><dd>{f.num(dayRow.rain_mm, 2)}</dd></div>
          </dl>
          <p className="small muted">Rétrodiffusion médiane de chaque zone à cette date (même série que le tableau ci-dessous).</p>
        </section> : null}
      </section>
      <section>
        <h2>{t("pilot.sensitivity")} · {pol}</h2>
        <p>{t("pilot.sensitivity_note")} {f.num(data.buffer_m, 0)} m. {t("pilot.screened_area")} <b>{f.num(data.exclusion.excluded_km2, 2)} km²</b>.</p>
        <div className="pilot-table"><table>
          <thead><tr><th scope="col">dB</th>{regionNames.map(r => <th key={r} scope="col">{t(`pilot.${r}`)}</th>)}</tr></thead>
          <tbody>{thresholds.map(v => <tr key={v} className={v === data.threshold_db ? "pilot-primary" : undefined}>
            <th scope="row">{f.num(v, 1)}</th>
            {regionNames.map(r => <td key={r}>{f.pct(stats.find(s => s.threshold_db === v && s.region === r)?.persistent_fraction ?? null, 2)}</td>)}
          </tr>)}
          <tr><th scope="row">{t("pilot.support")}</th>{regionNames.map(r => <td key={r}>{f.pct(coverage(r), 2)}</td>)}</tr></tbody>
        </table></div>
      </section>
      <section>
        <h2>{t("pilot.series")} · {pol}</h2>
        <p>{t("pilot.series_note")}</p>
        <div className="pilot-table"><table>
          <thead><tr><th scope="col">{t("pilot.date")}</th>{regionNames.map(r => <th key={r} scope="col">{t(`pilot.${r}`)}</th>)}<th scope="col">{t("pilot.rain")}</th></tr></thead>
          <tbody>{series.map(row => <tr key={row.date} className={kind === "delta" && row.date === day ? "pilot-current" : undefined}><th scope="row" dir="ltr">{row.date}</th>
            {regionNames.map(r => <td key={r}>{f.num(row.median_db[r], 2)}</td>)}<td>{f.num(row.rain_mm, 2)}</td></tr>)}</tbody>
        </table></div>
      </section>
      <section>
        <h2>{t("pilot.optical")}</h2>
        {data.optical.status === "computed" ? <>
          <p>{t("pilot.optical_note")}</p>
          <ul>{data.optical.scenes.map(s => <li key={s.scene}><b dir="ltr">{s.date_utc.slice(0, 10)}</b> · <code dir="ltr">{s.scene}</code></li>)}</ul>
          <div className="pilot-table"><table>
            <thead><tr><th scope="col">VV</th><th scope="col">{t("pilot.optical_n")}</th><th scope="col">{t("pilot.ndvi_median")}</th></tr></thead>
            <tbody>{data.optical.summary?.filter(r => r.region === "study").map(r => <tr key={r.category}><th scope="row">{t(r.category === "persistent_vv" ? "pilot.persistence" : "pilot.other")}</th>
              <td>{f.num(r.pixels, 0)}</td><td>{f.num(r.median_ndvi_change, 4)}</td></tr>)}</tbody>
          </table></div>
          <p className="small muted">Contains modified Copernicus Sentinel data 2025.</p>
        </> : <p>{t("pilot.optical_missing")}</p>}
        <p>{t("pilot.nisar_note")}</p>
      </section>
      <section>
        <h2>{t("pilot.files")}</h2>
        <ul>{["protocol.json", "manifest.json", "time_series.csv", "statistics.csv", "zones.geojson", "rasters/VV_persistence.tif", "rasters/VH_persistence.tif"].map(path =>
          <li key={path}><a href={pilotFile(path)}>{path}</a></li>)}</ul>
        <p className="small muted">Maus et al. (2022) · <a href="https://doi.org/10.1594/PANGAEA.942325">PANGAEA</a> · CC BY-SA 4.0</p>
        <p className="small muted">Run <code dir="ltr">{data.run_id}</code></p>
      </section>
    </main>
  );
}

export function PublicPilot() {
  const [data, setData] = useState<PilotData>();
  const [error, setError] = useState<string>();
  useEffect(() => {
    document.title = `NASA in Mining · ${i18n.t("pilot.title")}`;
  }, []);
  useEffect(() => {
    const controller = new AbortController();
    fetch(pilotFile("summary.json"), { signal: controller.signal }).then(async response => {
      if (!response.ok) throw new LoadError("pilot_unavailable", `HTTP ${response.status}`);
      const result: PilotData = await response.json();
      if (result.schema_version !== 1 || !result.dates?.length || !result.radar?.polarizations?.length || !result.layers?.length) {
        throw new LoadError("pilot_contract", "Format du résultat du pilote non pris en charge");
      }
      if (!controller.signal.aborted) setData(result);
    }).catch(e => { if (!controller.signal.aborted) setError(String(e.message ?? e)); });
    return () => controller.abort();
  }, []);
  return (
    <I18nContext.Provider value={i18n}>
      <header className="masthead">
        <a className="skip" href="#main">{i18n.t("app.skip")}</a>
        <div className="masthead__top"><SiteNav current="pilote" /></div>
        <h1 className="masthead__title">{i18n.t("pilot.title")}</h1>
        <p className="masthead__tagline">{i18n.t("pilot.scope")}</p>
      </header>
      {data ? <PilotResults data={data} /> : <main className="pilot" id="main">
        {error ? <p role="alert">{i18n.t("pilot.unavailable")} <code>{error}</code></p> : <p role="status">{i18n.t("app.loading")}</p>}
      </main>}
    </I18nContext.Provider>
  );
}
