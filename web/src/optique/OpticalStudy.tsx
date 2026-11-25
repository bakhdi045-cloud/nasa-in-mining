import { useEffect, useState } from "react";
import { SiteNav } from "../components/SiteNav";
import { AsterRelief } from "./AsterRelief";
import { DateTimeline } from "../components/DateTimeline";
import "./optique.css";

const base = "/historique/optique/";
const format = new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 2 });
const fmt = (value: number | string) => value === "" ? "Indisponible" : format.format(Number(value));
const dateFormat = new Intl.DateTimeFormat("fr-FR", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });
/** Consecutive summers on one row, each longer gap (2018–2025, 2021–2025) on its own row so that spans do not overlap. */
const lane = (pair: string) => { const [a, b] = pair.split("-").map(Number); return b - a > 1 ? `ecart-${b - a}` : "suite"; };
const bands: Record<string, string> = { blue: "Bleu", green: "Vert", red: "Rouge", nir: "Proche infrarouge", swir16: "Infrarouge 1,6 µm", swir22: "Infrarouge 2,2 µm", scl: "Masque de qualité" };

type Surface = { pair: string; zone: string; threshold: string; common_ha: string; changed_ha: string; changed_pct: string;
  region_cells: string; common_cells: string; checkable_changed_cells: string; repeated_cells: string };
type Scene = { id: string; year: number; date: string; role: string; cloud_pct: number; urls: Record<string, string> };
type Study = { years: number[]; scenes: Scene[]; surfaces: Surface[]; threshold: number;
  grid: { shape: [number, number]; resolution: number }; run_id: string };

async function loadStudy(signal: AbortSignal): Promise<Study> {
  async function published(file: string) {
    const response = await fetch(base + file, { signal, cache: "no-cache" });
    if (!response.ok) throw new Error(file);
    return response;
  }
  const [summary, manifest, csv] = await Promise.all([
    published("resume.json").then(r => r.json()), published("manifest.json").then(r => r.json()),
    published("surfaces.csv").then(r => r.text()),
  ]);
  // Published surface rows consist only of identifiers and decimal numbers.
  const [header, ...lines] = csv.trimEnd().split(/\r?\n/);
  const columns = header.split(",");
  const surfaces = lines.map(line => {
    const cells = line.split(",");
    if (cells.length !== columns.length) throw new Error("surfaces.csv");
    return Object.fromEntries(columns.map((key, i) => [key, cells[i]])) as Surface;
  });
  if (!summary.years?.length || !summary.dates?.length || !summary.grid?.resolution || !manifest.run_id || !surfaces.length) throw new Error("Publication incomplète");
  for (const pair of new Set(surfaces.map(row => row.pair))) {
    for (const zone of ["study", "control_screened"]) {
      if (!surfaces.some(row => row.pair === pair && row.zone === zone && Number(row.threshold) === summary.threshold)) throw new Error("Période incomplète");
    }
  }
  return { years: summary.years, scenes: summary.dates, threshold: summary.threshold, grid: summary.grid, run_id: manifest.run_id, surfaces };
}

function FileLink({ file, children }: { file: string; children: React.ReactNode }) {
  return <a href={base + file} download>{children}</a>;
}

function MapPanel({ pair, grid }: { pair: string; grid: Study["grid"] }) {
  const [view, setView] = useState("rgb");
  const [position, setPosition] = useState(50);
  const [zoom, setZoom] = useState(1);
  const [contours, setContours] = useState(true);
  const [before, after] = pair.split("-");
  const rgb = view === "rgb";
  const file = rgb ? `ete-${after}.png` : `${view === "change" ? "changement" : "support"}-${pair}.png`;
  const caption = rgb ? `Été ${before} à gauche · été ${after} à droite` : `${view === "change" ? "Changement spectral" : "Surface comparable"} · ${before}–${after}`;
  return <section className="opt-panel" aria-label="Cartographie">
    <div className="opt-controls">
      <label>Vue <select value={view} onChange={e => setView(e.target.value)}>
        <option value="rgb">Avant / après</option><option value="change">Changement spectral</option><option value="support">Surface comparable</option>
      </select></label>
      <label>Zoom <select value={zoom} onChange={e => setZoom(Number(e.target.value))}>
        {[1, 2, 4].map(z => <option value={z} key={z}>{z * 100} %</option>)}
      </select></label>
      <label><input type="checkbox" checked={contours} onChange={e => setContours(e.target.checked)} /> Contours</label>
    </div>
    <h2>{caption}</h2>
    <div className="opt-viewport" tabIndex={0} role="region" aria-label="Carte, utiliser les flèches pour défiler après agrandissement">
      <div className="opt-plane" style={{ width: zoom * 100 + "%", height: zoom * 100 + "%" }}>
        <div className="opt-layers" style={{ aspectRatio: grid.shape[1] / grid.shape[0], width: `min(100%, ${100 * zoom * grid.shape[1] / grid.shape[0]}cqh)` }}>
          <img id="end" src={base + file} alt={caption} className={rgb ? "opt-color" : ""} />
          {rgb && <><img id="start" className="opt-color" src={base + "ete-" + before + ".png"} alt={"Composite de " + before}
            style={{ clipPath: `inset(0 ${100 - position}% 0 0)` }} />
            <i className="opt-divider" style={{ left: position + "%" }} /></>}
          {contours && <img id="overlay" src={base + "contours.png"} alt="Contours de l’emprise et du témoin" />}
        </div>
      </div>
    </div>
    {rgb && <label className="opt-slider">Position du séparateur avant / après
      <input type="range" min="0" max="100" value={position} onChange={e => setPosition(Number(e.target.value))} /></label>}
    <div className="opt-legend">
      {view === "change" && <span><i style={{ background: "#ba4b14" }} />Seuil franchi</span>}
      {!rgb && <span><i style={{ background: "#e7eae7" }} />{view === "support" ? "Surface comparable" : "Sous le seuil"}</span>}
      <span><i style={{ background: "#707b82" }} />{rgb ? "Observations couleur insuffisantes" : "Non comparable"}</span>
      {contours && <><span><i style={{ background: "#efc34f" }} />Emprise</span><span><i style={{ background: "#88d1e2" }} />Témoin</span></>}
    </div>
    <p className="small muted">Nord en haut. Couleurs naturelles à 10 m, mesures et masque de qualité à 20 m.</p>
  </section>;
}

function Acquisitions({ scenes }: { scenes: Scene[] }) {
  return <table><caption>Acquisitions et bandes sources Sentinel‑2A</caption><thead><tr>
    <th>Date</th><th>Utilisation</th><th>Nuages sur la tuile</th><th>Produit source</th>
  </tr></thead><tbody>{scenes.map(s => <tr key={s.id}>
    <th scope="row"><time dateTime={s.date}>{dateFormat.format(new Date(s.date))}</time></th>
    <td>{s.role === "verification" ? "Contrôle distinct" : "Composite d’été"}</td><td>{fmt(s.cloud_pct)} %</td>
    <td><details><summary>{s.id}</summary><div className="opt-links">{Object.entries(s.urls).map(([band, url]) =>
      <a key={band} href={url}>{bands[band] ?? band}</a>)}</div></details></td>
  </tr>)}</tbody></table>;
}

function Explorer({ study }: { study: Study }) {
  const pairs = [...new Set(study.surfaces.map(r => r.pair))];
  const [pair, setPair] = useState(pairs[0]);
  const [allScenes, setAllScenes] = useState(false);
  const [before, after] = pair.split("-");
  const rows = study.surfaces.filter(r => r.pair === pair);
  const primary = rows.filter(r => Number(r.threshold) === study.threshold);
  const mine = primary.find(r => r.zone === "study")!;
  const control = primary.find(r => r.zone === "control_screened")!;
  const area = study.grid.resolution ** 2 / 10000;
  const selected = study.scenes.filter(s => s.year === Number(before) || s.year === Number(after));
  const zoneName = (r: Surface) => r.zone === "study" ? "Emprise" : "Témoin";
  return <>
    <div className="opt-period"><nav aria-label="Sections de l’étude optique"><a href="#mesures">Mesures</a><a href="#relief">Relief ASTER</a><a href="#acquisitions">Acquisitions</a><a href="#fichiers">Fichiers</a></nav></div>
    <DateTimeline
      label="Période"
      unit="year"
      lanes={[...new Set(pairs.map(lane))].sort((a, b) => (a === "suite" ? -1 : b === "suite" ? 1 : b.localeCompare(a, "fr", { numeric: true })))
        .map(id => ({ id, label: id === "suite" ? "Étés consécutifs" : `Écart de ${id.slice(6)} ans` }))}
      items={pairs.map(p => {
        const [a, b] = p.split("-");
        return { id: p, start: `${a}-07-01`, end: `${b}-07-01`, lane: lane(p), label: `Été ${a} → été ${b}`, short: `${a}→${b}` };
      })}
      value={pair}
      onChange={setPair}
      detail={`${Number(after) - Number(before)} an${Number(after) - Number(before) > 1 ? "s" : ""} d’écart · composites Sentinel‑2 d’été`}
    />
    <div className="opt-layout"><MapPanel pair={pair} grid={study.grid} />
      <aside className="opt-panel" id="mesures"><h2>Surfaces mesurées</h2>
        <p className="opt-number">{fmt(mine.changed_pct)} %</p>
        <p>de l’emprise comparable franchit le seuil de {fmt(study.threshold)} entre {before} et {after}, contre {fmt(control.changed_pct)} % dans le témoin.</p>
        <table><caption>Au seuil de {fmt(study.threshold)}</caption>
          <thead><tr><th>Zone</th><th>Comparable (ha)</th><th>Changement (ha)</th></tr></thead>
          <tbody>{primary.map(r => <tr key={r.zone}><th scope="row">{zoneName(r)}</th><td>{fmt(r.common_ha)}</td><td>{fmt(r.changed_ha)}</td></tr>)}</tbody>
        </table>
        <h3>Contrôle sur deux autres images</h3>
        <p>Dans l’emprise, le changement est retrouvé sur <strong>{fmt(Number(mine.repeated_cells) * area)} ha</strong> parmi {fmt(Number(mine.checkable_changed_cells) * area)} ha signalés et vérifiables.</p>
        <p className="small muted">Les deux acquisitions de contrôle doivent retrouver un changement au même seuil et dans une direction spectrale concordante. Elles proviennent du même capteur.</p>
        <p>La réflectance peut varier avec la végétation, l’humidité ou les travaux. La superficie excavée reste indéterminée.</p>
      </aside></div>
    <details className="opt-panel"><summary>Sensibilité aux seuils et méthode</summary>
      <table><caption>Surfaces pour {before}–{after}</caption><thead><tr><th>Seuil</th><th>Zone</th><th>Surface comparable (ha)</th><th>Changement (ha)</th><th>Part changée (%)</th></tr></thead>
        <tbody>{rows.map(r => <tr key={r.zone+r.threshold}><td>{fmt(r.threshold)}</td><th scope="row">{zoneName(r)}</th><td>{fmt(r.common_ha)}</td><td>{fmt(r.changed_ha)}</td><td>{fmt(r.changed_pct)}</td></tr>)}</tbody></table>
      <p>Chaque composite utilise la médiane d’au moins deux acquisitions claires sur trois. Le masque Sentinel‑2 retient les classes 4, 5 et 6. La distance est la racine de la moyenne des écarts au carré sur quatre bandes de réflectance. Les zones témoins sont filtrées selon les emprises minières cartographiées. <FileLink file="protocole.json">Protocole complet</FileLink></p>
    </details>
    <AsterRelief />
    <section id="acquisitions" className="opt-panel"><h2>Images et dates d’acquisition</h2>
      <label><input type="checkbox" checked={allScenes} onChange={e => setAllScenes(e.target.checked)} /> Afficher les {study.scenes.length} acquisitions de l’étude</label>
      <Acquisitions scenes={allScenes ? study.scenes : selected} /></section>
    <section id="fichiers" className="opt-panel"><h2>Fichiers de l’étude</h2>
      <h3>Cartes de {before}–{after}</h3><div className="opt-links">
        <FileLink file={`distance-${pair}.tif`}>Distance spectrale (GeoTIFF)</FileLink>
        <FileLink file={`changement-${pair}.png`}>Changement (PNG)</FileLink><FileLink file={`support-${pair}.png`}>Surface comparable (PNG)</FileLink>
        <FileLink file="contours.png">Contours (PNG)</FileLink></div>
      {[before, after].map(year => <div className="opt-links" key={year}><strong>Été {year}</strong>
        <FileLink file={`ete-${year}.png`}>Composite couleur {year}</FileLink><FileLink file={`observations-${year}.tif`}>Nombre d’observations claires {year} (GeoTIFF)</FileLink></div>)}
      <h3>Données de l’ensemble des étés</h3><div className="opt-links">
        <FileLink file="surfaces.csv">Toutes les surfaces (CSV)</FileLink><FileLink file="scenes.json">Catalogue des acquisitions</FileLink>
        <FileLink file="resume.json">Synthèse du calcul</FileLink><FileLink file="protocole.json">Protocole</FileLink>
        <FileLink file="manifest.json">Manifeste et empreintes</FileLink><a href={base+"index.html"}>Comparateur autonome</a></div>
      <p className="small muted">Exécution <code>{study.run_id}</code> · Données Copernicus Sentinel modifiées.</p>
    </section>
  </>;
}

export function OpticalStudy() {
  const [study, setStudy] = useState<Study | null>(null);
  const [error, setError] = useState(false);
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    document.title = "Images optiques de Benguerir · NASA in Mining";
    const controller = new AbortController();
    setError(false);
    loadStudy(controller.signal).then(data => {
      if (!controller.signal.aborted) setStudy(data);
    }).catch(() => { if (!controller.signal.aborted) setError(true); });
    return () => controller.abort();
  }, [attempt]);
  return <><header className="masthead"><a className="skip" href="#main">Aller au contenu</a><SiteNav current="optique" />
    <h1 className="masthead__title">Images optiques de Benguerir</h1>
    {study && <p className="masthead__tagline" id="years">{study.years.length} étés de {study.years[0]} à {study.years[study.years.length-1]} · Sentinel‑2A · Mine de phosphate de Benguerir</p>}
  </header><main id="main" className="opt-study">
    {study ? <Explorer study={study} /> : error ? <p role="alert">Les données optiques sont indisponibles. <button onClick={() => setAttempt(a => a+1)}>Réessayer</button></p> : <p role="status">Chargement des images et des mesures…</p>}
  </main></>;
}
