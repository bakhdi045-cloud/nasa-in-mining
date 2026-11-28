import { useEffect, useState, type KeyboardEvent } from "react";
import { fondUrl, Layer, MapFrame, Swatch } from "./mapParts";
import type { Summary } from "./SuiviSurfaces";

/** "Secteurs à reconnaître": five sectors for a hypothetical waste-dump reconnaissance campaign (protocol 1.0.0). */
const API = "/api/secteurs/";
const EVO = "/api/suivi/evolution/";
const W = 1632, H = 2032;
const n1 = new Intl.NumberFormat("fr-FR", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
const n0 = new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 0 });
const pct = new Intl.NumberFormat("fr-FR", { style: "percent", maximumFractionDigits: 0 });
const ha1 = (v: number) => `${n1.format(v)} ha`;

export interface Secteur {
  id: string; ligne: number; colonne: number; emprise_px: [number, number, number, number];
  centre_lonlat: [number, number]; centre_utm: [number, number];
  surface_totale_ha: number; surface_domaine_ha: number;
  observable_ha: Record<string, number>; ete_suffisamment_observe: Record<string, boolean>; verses_ha: Record<string, number>;
  premiere_observation_verses: number | null; deja_visible_premier_ete: boolean;
  verses_anciennes_persistantes_ha: number; persistance_moyenne: number | null; extension_recente_ha: number;
  passages_recents: { de: number; a: number; vers_verses_ha: number; depuis_lisse_ha: number; observe_deux_dates_ha: number }[];
  alternance_ha: number; indice_alternance: number;
  cause_alternance: { classe: number; nom: string; part: number; interpretations: string } | null;
  part_alternances_classes_peu_fiables: number | null;
  eligible: boolean; raison_exclusion: string | null; situations: string[]; scores: Record<string, number>;
  situation_principale: string | null; situation_libelle: string | null; selection_A: number | null; selection_B: number | null;
  historique_indicatif_verses_ha: Record<string, number>;
  justification?: string; question?: string; desaccords?: string[]; notes?: string[]; vues?: number[]; dates_vues?: Record<string, string[]>;
}
interface Metrics { secteurs: string[]; situations_couvertes: number; paires_contigues: number; distance_plus_proche_voisin_km: number | null;
  verses_dernier_ete_ha: number; score_P_ha: number; score_E_ha: number; score_T_ha: number; raison_incomplete?: string | null }
interface Spread { mediane: number; q1: number; q3: number; min: number; max: number }
interface Outcome { id: string; situation?: string | null; verses_2024_ha: number; verses_2025_ha: number; part_verses_2024_encore_verses_2025: number | null;
  part_persistantes_encore_verses_2025: number | null; part_extension_encore_verses_2025: number | null; part_alternance_qui_change_encore_2024_2025: number | null }
export interface SecteursResult {
  calcul: string; protocole: string; source: { run_id: string; reference: string }; periode: number[]; historique_indicatif: number[];
  situations: Record<string, string>; selection_A: { rang: number; id: string; situation: string }[]; selection_A_raison_incomplete: string | null;
  selection_B: { rang: number; id: string }[];
  comparaison: { A: Metrics; B: Metrics; C: { tirages: number; graine: number; admissibles: number; situations_couvertes: Spread; paires_contigues: Spread;
    verses_dernier_ete_ha: Spread; score_P_ha: Spread; score_E_ha: Spread; score_T_ha: Spread; part_trois_situations: number } };
  sensibilite: { maille: string; admissibles: number; A: Metrics; B: Metrics; C: { situations_couvertes: Spread; part_trois_situations: number } }[];
  test_retrospectif: { coupure: number; A: Outcome[]; A_raison: string | null; B: Outcome[]; metriques_A: Metrics; metriques_B: Metrics;
    C: { situations_couvertes: Spread; part_trois_situations: number }; commun_avec_selection_complete: string[]; selection_independante_de_2025: boolean; limite: string };
  relecture_aveugle: { statut: string };
  secteurs: Secteur[];
}
export function isSecteursResult(x: unknown): x is SecteursResult {
  const r = x as SecteursResult;
  return !!r && typeof r.calcul === "string" && Array.isArray(r.secteurs) && Array.isArray(r.selection_A) && !!r.comparaison?.A;
}

const COLORS: Record<string, string> = { P: "var(--c-residus)", E: "var(--c-exploitee)", T: "var(--c-install)" };
const SHORT: Record<string, string> = { P: "Dépôt ancien persistant", E: "Extension récente", T: "Transition difficile" };

function Crop({ s, year, summary, classes }: { s: Secteur; year: number; summary: Summary; classes: boolean }) {
  // same framing for both dates: the sector and one cell of context on each side, clipped to the raster
  const [c0, r0, c1, r1] = s.emprise_px;
  const m = Math.max(c1 - c0, r1 - r0);
  const C0 = Math.max(c0 - m, 0), R0 = Math.max(r0 - m, 0), C1 = Math.min(c1 + m, W), R1 = Math.min(r1 + m, H);
  const w = C1 - C0, h = R1 - R0;
  const img = { position: "absolute" as const, width: `${(W / w) * 100}%`, height: `${(H / h) * 100}%`, left: `${(-C0 / w) * 100}%`, top: `${(-R0 / h) * 100}%`, maxWidth: "none" };
  return (
    <div className="sect-crop" style={{ aspectRatio: `${w} / ${h}` }}>
      <img src={fondUrl(summary, year)} alt={`Composite Sentinel‑2 en couleurs naturelles, été ${year}, secteur ${s.id}`} style={img} />
      {classes ? <img src={`${EVO}affichage-classes-${year}.png`} alt="" aria-hidden style={{ ...img, opacity: 0.55 }} /> : null}
      <i className="sect-crop__frame" style={{ left: `${((c0 - C0) / w) * 100}%`, top: `${((r0 - R0) / h) * 100}%`, width: `${((c1 - c0) / w) * 100}%`, height: `${((r1 - r0) / h) * 100}%` }} />
    </div>
  );
}

function Card({ s, summary, last, first, result }: { s: Secteur; summary: Summary; last: number; first: number; result: SecteursResult }) {
  const [classes, setClasses] = useState(false);
  const years = Object.keys(s.ete_suffisamment_observe);
  const poor = years.filter((y) => !s.ete_suffisamment_observe[y]);
  const tr = s.passages_recents[s.passages_recents.length - 1];
  const link = `${window.location.origin}${window.location.pathname}?vue=secteurs&secteur=${encodeURIComponent(s.id)}`;
  const k = s.situation_principale;
  return (
    <article className="sect-card" aria-labelledby="sect-card-title">
      <p className="sect-card__kicker">{s.selection_A ? `Secteur ${s.selection_A} sur ${result.selection_A.length} retenus (méthode A)` : s.eligible ? "Secteur admissible, non retenu" : "Secteur non admissible"}
        {s.selection_B ? ` · rang ${s.selection_B} de la méthode B` : ""}</p>
      <h2 id="sect-card-title">{s.id}</h2>
      <p className="sect-card__situation">{k ? <><Swatch color={COLORS[k]} /> {s.situation_libelle}</> : "Aucune des trois situations"}</p>
      {s.justification ? <p>{s.justification}</p> : <p>{s.raison_exclusion}</p>}
      <dl className="tool-measures sect-card__measures">
        <div><dt>Verses {first} → {last}</dt><dd>{ha1(s.verses_ha[String(first)])} → {ha1(s.verses_ha[String(last)])}</dd></div>
        <div><dt>Première observation des verses</dt><dd>{s.deja_visible_premier_ete ? `déjà visible en ${first}` : s.premiere_observation_verses ?? "jamais ≥ 1 ha"}</dd></div>
        <div><dt>Verses anciennes persistantes</dt><dd>{ha1(s.verses_anciennes_persistantes_ha)}{s.persistance_moyenne !== null ? ` · persistance du classement ${pct.format(s.persistance_moyenne)}` : ""}</dd></div>
        <div><dt>Extension récente ({last - 2}–{last - 1}, encore en {last})</dt><dd>{ha1(s.extension_recente_ha)}</dd></div>
        {tr ? <div><dt>Passages vers les verses {tr.de} → {tr.a}</dt><dd>{ha1(tr.vers_verses_ha)} <span className="sect-small">sur {ha1(tr.observe_deux_dates_ha)} observés aux deux dates</span></dd></div> : null}
        <div><dt>Alternance verses ↔ autre classe</dt><dd>{ha1(s.alternance_ha)} <span className="sect-small">({pct.format(s.indice_alternance)} de la surface observable{s.cause_alternance ? `, surtout avec « ${s.cause_alternance.nom} »` : ""})</span></dd></div>
        <div><dt>Qualité d’observation</dt><dd>{years.length - poor.length} étés sur {years.length} observés à 80 % ou plus{poor.length ? ` (insuffisant : ${poor.join(", ")})` : ""}
          <span className="sect-small"> · {ha1(s.surface_domaine_ha)} dans le domaine sur {ha1(s.surface_totale_ha)}</span></dd></div>
        <div><dt>Historique indicatif (autre catalogue)</dt><dd className="sect-small">{Object.entries(s.historique_indicatif_verses_ha).map(([y, v]) => `${y} : ${n1.format(v)} ha`).join(" · ")} — raccord 2018 signalé, hors de l’analyse</dd></div>
      </dl>
      {s.vues ? <>
        <div className="sect-views__head"><h3>Deux vues au même cadrage</h3>
          <label className="tool-range"><input type="checkbox" checked={classes} onChange={(e) => setClasses(e.target.checked)} /> Superposer les classes</label></div>
        <div className="sect-views">
          {s.vues.map((y) => (
            <figure key={y}>
              <Crop s={s} year={y} summary={summary} classes={classes} />
              <figcaption><b>Été {y}</b> · scènes du {(s.dates_vues?.[String(y)] ?? []).map((d) => d.slice(8, 10) + "/" + d.slice(5, 7)).join(", ")}/{y}</figcaption>
            </figure>
          ))}
        </div>
        <p className="sect-small">Cadre cyan : la maille de 500 m ; une maille de contexte autour. Couleurs naturelles Sentinel‑2 à 10 m.</p>
      </> : null}
      {s.desaccords?.length ? <div className="notice sect-card__disagree"><b>Indices qui se contredisent</b><ul>{s.desaccords.map((d) => <li key={d}>{d}</li>)}</ul></div> : null}
      {k === "T" && s.cause_alternance ? <p className="sect-small">Interprétations possibles : {s.cause_alternance.interpretations}. Le classement satellitaire est instable ; cela ne dit rien de la stabilité physique du terrain.</p> : null}
      {s.notes?.length ? <ul className="sect-small sect-card__notes">{s.notes.map((n) => <li key={n}>{n}</li>)}</ul> : null}
      {s.question ? <div className="sect-card__question"><h3>Question à vérifier sur le terrain</h3><p>{s.question}</p></div> : null}
      <p className="sect-small">Lien direct vers cette fiche : <a href={link}>{link}</a></p>
    </article>
  );
}

export function Secteurs({ summary, selectedId, onSelect }: { summary: Summary; selectedId: string | null; onSelect: (id: string) => void }) {
  const [res, setRes] = useState<SecteursResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [showB, setShowB] = useState(false);
  const [showAll, setShowAll] = useState(false);
  useEffect(() => {
    const c = new AbortController();
    fetch(API + "secteurs.json", { signal: c.signal, cache: "no-cache" })
      .then((r) => { if (!r.ok) throw new Error(`secteurs.json : HTTP ${r.status}`); return r.json(); })
      .then((j) => { if (!isSecteursResult(j)) throw new Error("format des secteurs non reconnu"); setRes(j); })
      .catch((e) => { if (!c.signal.aborted) setError(String(e.message ?? e)); });
    return () => c.abort();
  }, []);
  if (error) return <div role="alert"><p>Les secteurs n’ont pas pu être chargés ({error}).</p></div>;
  if (!res) return <p role="status">Chargement des secteurs…</p>;

  const byId = new Map(res.secteurs.map((s) => [s.id, s]));
  const chosen = res.selection_A.map((x) => byId.get(x.id)!);
  const current = (selectedId && byId.get(selectedId)) || chosen[0];
  const first = res.periode[0], last = res.periode[res.periode.length - 1];
  const cmp = res.comparaison;
  const spread = (s: Spread, d = 0) => `${d ? n1.format(s.mediane) : n0.format(s.mediane)} (${d ? n1.format(s.q1) : n0.format(s.q1)}–${d ? n1.format(s.q3) : n0.format(s.q3)})`;
  const onKey = (id: string) => (e: KeyboardEvent<SVGGElement>) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onSelect(id); } };
  const lead = chosen[0];
  const rect = (s: Secteur) => { const [c0, r0, c1, r1] = s.emprise_px; return { x: c0, y: r0, width: c1 - c0, height: r1 - r0 }; };
  const retro = res.test_retrospectif;

  return (
    <div className="sect">
      <section className="sect-intro" aria-labelledby="sect-intro-title">
        <h2 id="sect-intro-title" className="sr-only">Pourquoi ces secteurs</h2>
        <p><b>Scénario étudiant :</b> un budget permet d’examiner cinq secteurs de 500 m lors d’une campagne de reconnaissance des verses. La méthode A cherche à documenter
          à la fois des dépôts anciens persistants, des extensions récentes et des transitions difficiles à interpréter, sans choisir deux secteurs contigus
          (classes {first}–{last}, un même catalogue d’images).</p>
        {lead ? <p className="sect-intro__lead"><b>Commencer par {lead.id}</b> ({lead.situation_libelle?.toLowerCase()}) : {lead.justification}</p> : null}
        {res.selection_A_raison_incomplete ? <p className="notice small">Sélection incomplète : {res.selection_A_raison_incomplete}.</p> : null}
        <p className="sect-small">Les classes décrivent ce que voit le satellite ; elles ne disent rien de la composition des matériaux, de la stabilité géotechnique ni de l’aptitude à la réhabilitation.</p>
      </section>
      <div className="sect-layout">
        <section className="tool-map" aria-label="Carte des secteurs retenus">
          <div className="tool-map__controls">
            <label className="tool-range"><input type="checkbox" checked={showB} onChange={(e) => setShowB(e.target.checked)} /> Montrer la méthode B (plus grande surface de verses)</label>
            <label className="tool-range"><input type="checkbox" checked={showAll} onChange={(e) => setShowAll(e.target.checked)} /> Montrer tous les secteurs admissibles</label>
          </div>
          <MapFrame label="Carte des secteurs à reconnaître" zoom={1}>
            <Layer src={fondUrl(summary, last)} alt={`Composite Sentinel‑2 en couleurs naturelles, été ${last}`} />
            <Layer src={`${EVO}affichage-classes-${last}.png`} style={{ opacity: 0.45 }} />
            <Layer src="/api/suivi/hors-domaine.png" className="tool-map__mask" />
            <svg className="sect-svg" viewBox={`0 0 ${W} ${H}`} aria-label="Secteurs : cliquer ou appuyer sur Entrée pour ouvrir la fiche">
              {showAll ? res.secteurs.filter((s) => s.eligible).map((s) => <rect key={s.id} {...rect(s)} className="sect-svg__all" onClick={() => onSelect(s.id)} />) : null}
              {showB ? res.selection_B.map((b) => { const s = byId.get(b.id)!; return <rect key={`b-${b.id}`} {...rect(s)} className="sect-svg__b" />; }) : null}
              {chosen.map((s, i) => (
                <g key={s.id} role="button" tabIndex={0} aria-label={`Secteur ${i + 1}, ${s.id}, ${s.situation_libelle}`} aria-pressed={current.id === s.id}
                  className={`sect-svg__a${current.id === s.id ? " is-current" : ""}`} onClick={() => onSelect(s.id)} onKeyDown={onKey(s.id)}>
                  <rect {...rect(s)} style={{ stroke: COLORS[s.situation_principale ?? "P"] }} />
                  <text x={rect(s).x + rect(s).width / 2} y={rect(s).y - 8} textAnchor="middle">{i + 1}</text>
                </g>
              ))}
              {current && !current.selection_A ? <rect {...rect(current)} className="sect-svg__current" /> : null}
            </svg>
          </MapFrame>
          <ul className="tool-legend sect-legend">
            {Object.keys(SHORT).map((k) => <li key={k}><Swatch color={COLORS[k]} />{SHORT[k]} (méthode A)</li>)}
            {showB ? <li><Swatch color="transparent" />Pointillés blancs : méthode B</li> : null}
          </ul>
          <ol className="sect-list" aria-label="Secteurs retenus par la méthode A">
            {chosen.map((s, i) => (
              <li key={s.id}><button type="button" aria-pressed={current.id === s.id} onClick={() => onSelect(s.id)}>
                <b>{i + 1}. {s.id}</b><span>{SHORT[s.situation_principale ?? ""] ?? ""} · {ha1(s.verses_ha[String(last)])} de verses en {last}</span></button></li>
            ))}
          </ol>
        </section>
        <aside className="tool-side sect-side" aria-label="Fiche du secteur">
          <Card key={current.id} s={current} summary={summary} last={last} first={first} result={res} />
        </aside>
      </div>

      <section className="tool-method" aria-labelledby="cmp-title">
        <h2 id="cmp-title">Comparer les méthodes</h2>
        <div className="table-wrap">
          <table className="tool-table tool-table--small sect-cmp">
            <caption>Même ensemble de {cmp.C.admissibles} secteurs admissibles, même budget de cinq secteurs (été {last})</caption>
            <thead><tr><th scope="col">Méthode</th><th scope="col">Situations couvertes (sur 3)</th><th scope="col">Paires contiguës</th><th scope="col">Verses {last} (ha)</th>
              <th scope="col">Persistant (ha)</th><th scope="col">Extension (ha)</th><th scope="col">Transition (ha)</th></tr></thead>
            <tbody>
              <tr><th scope="row">A — méthode proposée</th><td>{cmp.A.situations_couvertes}</td><td>{cmp.A.paires_contigues}</td><td>{n0.format(cmp.A.verses_dernier_ete_ha)}</td>
                <td>{n0.format(cmp.A.score_P_ha)}</td><td>{n1.format(cmp.A.score_E_ha)}</td><td>{n0.format(cmp.A.score_T_ha)}</td></tr>
              <tr><th scope="row">B — plus grande surface de verses</th><td>{cmp.B.situations_couvertes}</td><td>{cmp.B.paires_contigues}</td><td>{n0.format(cmp.B.verses_dernier_ete_ha)}</td>
                <td>{n0.format(cmp.B.score_P_ha)}</td><td>{n1.format(cmp.B.score_E_ha)}</td><td>{n0.format(cmp.B.score_T_ha)}</td></tr>
              <tr><th scope="row">C — hasard, médiane (quartiles)</th><td>{spread(cmp.C.situations_couvertes)}</td><td>{spread(cmp.C.paires_contigues)}</td><td>{spread(cmp.C.verses_dernier_ete_ha)}</td>
                <td>{spread(cmp.C.score_P_ha)}</td><td>{spread(cmp.C.score_E_ha, 1)}</td><td>{spread(cmp.C.score_T_ha)}</td></tr>
            </tbody>
          </table>
        </div>
        <p>Compromis : A couvre {cmp.A.situations_couvertes} situations contre {cmp.B.situations_couvertes} pour B, mais représente {n0.format(cmp.A.verses_dernier_ete_ha)} ha de verses
          contre {n0.format(cmp.B.verses_dernier_ete_ha)} ha ({cmp.A.verses_dernier_ete_ha >= cmp.B.verses_dernier_ete_ha ? "+" : "−"}{n0.format(Math.abs(cmp.A.verses_dernier_ete_ha - cmp.B.verses_dernier_ete_ha))} ha). Au hasard, {pct.format(cmp.C.part_trois_situations)} des {n0.format(cmp.C.tirages)} tirages
          (graine {cmp.C.graine}) couvrent les trois situations. Contiguïté : deux secteurs partageant un côté ou un coin.</p>
        <h3>Sensibilité</h3>
        <table className="tool-table tool-table--small">
          <caption>Mêmes règles, autre maille ou autre version du modèle</caption>
          <thead><tr><th scope="col">Variante</th><th scope="col">Admissibles</th><th scope="col">A : situations · contiguës · verses</th><th scope="col">B : situations · contiguës · verses</th><th scope="col">Hasard : 3 situations</th></tr></thead>
          <tbody>{res.sensibilite.map((v) => (
            <tr key={v.maille}><th scope="row">{v.maille}</th><td>{v.admissibles}</td><td>{v.A.situations_couvertes} · {v.A.paires_contigues} · {n0.format(v.A.verses_dernier_ete_ha)} ha</td>
              <td>{v.B.situations_couvertes} · {v.B.paires_contigues} · {n0.format(v.B.verses_dernier_ete_ha)} ha</td><td>{pct.format(v.C.part_trois_situations)}</td></tr>
          ))}</tbody>
        </table>
        <h3>Test rétrospectif : sélection arrêtée en {retro.coupure}, devenir en {retro.coupure + 1}</h3>
        <p>Les indicateurs sont recalculés avec les seuls étés {first}–{retro.coupure} ; aucune donnée de {retro.coupure + 1} n’entre dans la sélection
          ({retro.selection_independante_de_2025 ? "vérifié : la sélection ne change pas si la carte de 2025 est remplacée par du bruit" : "vérification échouée"}).
          A couvre alors {retro.metriques_A.situations_couvertes} situations avec {retro.A.length} secteurs{retro.A_raison ? ` (${retro.A_raison})` : ""}, B {retro.metriques_B.situations_couvertes} avec {retro.metriques_B.paires_contigues} paires contiguës.</p>
        <table className="tool-table tool-table--small">
          <caption>Ce que deviennent en {retro.coupure + 1} les secteurs choisis en {retro.coupure} (méthode A)</caption>
          <thead><tr><th scope="col">Secteur</th><th scope="col">Situation</th><th scope="col">Verses {retro.coupure} → {retro.coupure + 1}</th><th scope="col">Encore verses</th><th scope="col">Extension encore verses</th><th scope="col">Alternance qui change encore</th></tr></thead>
          <tbody>{retro.A.map((o) => (
            <tr key={o.id}><th scope="row"><button type="button" className="linkish" onClick={() => onSelect(o.id)}>{o.id}</button></th><td>{SHORT[o.situation ?? ""] ?? "—"}</td>
              <td>{n1.format(o.verses_2024_ha)} → {n1.format(o.verses_2025_ha)} ha</td>
              <td>{o.part_verses_2024_encore_verses_2025 === null ? "—" : pct.format(o.part_verses_2024_encore_verses_2025)}</td>
              <td>{o.part_extension_encore_verses_2025 === null ? "—" : pct.format(o.part_extension_encore_verses_2025)}</td>
              <td>{o.part_alternance_qui_change_encore_2024_2025 === null ? "—" : pct.format(o.part_alternance_qui_change_encore_2024_2025)}</td></tr>
          ))}</tbody>
        </table>
        <p className="sect-small">{retro.limite} Relecture humaine à l’aveugle : {res.relecture_aveugle.statut} (feuille fournie ci-dessous).</p>
        <h3>Exports</h3>
        <ul className="tool-files">
          <li><a href={`${API}secteurs.csv`}>Secteurs et indicateurs (CSV)</a></li>
          <li><a href={`${API}secteurs.geojson`}>Secteurs pour un SIG (GeoJSON, longitude/latitude WGS84 ; surfaces calculées en EPSG:32629)</a></li>
          <li><a href={`${API}secteurs.json`}>Résultat complet (JSON)</a> · <a href={`${API}manifest.json`}>manifeste</a> · <a href={`${API}relecture-aveugle.csv`}>feuille de relecture à l’aveugle</a></li>
        </ul>
        <p className="sect-small">Calcul <code translate="no">{res.calcul}</code> · protocole {res.protocole} · classes du calcul <code translate="no">{res.source.run_id}</code></p>
      </section>
    </div>
  );
}
