import { useEffect, useMemo, useState } from "react";
import { SiteNav } from "../components/SiteNav";
import radar from "./radar-surfaces.json";
import {
  bounds, DEFAULTS, intervals, PARAMS, readHypotheses, scenario, SOURCES, toCsv, total, writeHypotheses,
  type Hypotheses, type Interval, type ParamSpec, type SurfaceRow, type YearResult,
} from "./model";

const OPT = "/historique/optique/";
const nf = (d: number) => new Intl.NumberFormat("fr-FR", { minimumFractionDigits: d, maximumFractionDigits: d });
const n0 = nf(0), n1 = nf(1), n2 = nf(2);
const big = (v: number) => (v >= 10 ? n0 : v >= 1 ? n1 : n2).format(v);

interface Published { list: Interval[]; runId: string; threshold: number }

async function load(signal: AbortSignal): Promise<Published> {
  const get = async (f: string) => { const r = await fetch(OPT + f, { signal }); if (!r.ok) throw new Error(`${f} : HTTP ${r.status}`); return r; };
  const [csv, resume, manifest] = await Promise.all([get("surfaces.csv").then((r) => r.text()), get("resume.json").then((r) => r.json()), get("manifest.json").then((r) => r.json())]);
  const [head, ...lines] = csv.trim().split(/\r?\n/);
  const cols = head.split(",");
  const rows = lines.map((l) => Object.fromEntries(l.split(",").map((v, i) => [cols[i], v])) as unknown as SurfaceRow);
  const cellHa = resume.grid.resolution ** 2 / 10_000;
  const list = intervals(rows, resume.threshold, cellHa);
  if (!list.length) throw new Error("aucun intervalle d’un été au suivant dans surfaces.csv");
  return { list, runId: manifest.run_id, threshold: resume.threshold };
}

function Param({ p, value, onChange }: { p: ParamSpec; value: number; onChange: (v: number) => void }) {
  const id = `vol-${p.key}`;
  const changed = value !== p.value;
  return (
    <div className={`vol-param${p.provisional ? " vol-param--provisional" : ""}`}>
      <div className="vol-param__head">
        <label htmlFor={id}>{p.label}</label>
        {p.provisional ? <span className="vol-flag">Valeur provisoire</span> : null}
      </div>
      <div className="vol-param__inputs">
        <input id={id} type="range" min={p.min} max={p.max} step={p.step} value={value}
          aria-valuetext={`${n2.format(value)} ${p.unit}`} onChange={(e) => onChange(Number(e.target.value))} />
        <input type="number" aria-label={`${p.label} (${p.unit})`} min={p.min} max={p.max} step={p.step} value={value} inputMode="decimal"
          onChange={(e) => { const v = Number(e.target.value); if (Number.isFinite(v)) onChange(Math.min(p.max, Math.max(p.min, v))); }} />
        <span className="vol-unit">{p.unit}</span>
      </div>
      <p className="vol-param__range">
        Plage {n2.format(p.min)} à {n2.format(p.max)} {p.unit} · défaut {n2.format(p.value)} {p.unit}
        {changed ? <> · <button type="button" className="vol-link" onClick={() => onChange(p.value)}>revenir au défaut</button></> : null}
      </p>
      <details>
        <summary>D’où vient cette valeur ?</summary>
        <p>{p.basis}</p>
        <ul>{p.sources.map((s) => <li key={s.url}><a href={s.url}>{s.label}</a></li>)}</ul>
      </details>
    </div>
  );
}

function Chart({ rows }: { rows: YearResult[] }) {
  const W = 640, H = 240, L = 46, B = 28, T = 12;
  const max = Math.max(1, ...rows.map((r) => r.totalMm3)) * 1.1;
  const step = Math.pow(10, Math.floor(Math.log10(max)));
  const tick = max / step > 5 ? step * 2 : max / step > 2 ? step : step / 2;
  const ticks = Array.from({ length: Math.floor(max / tick) + 1 }, (_, i) => i * tick);
  const bw = (W - L) / rows.length;
  const y = (v: number) => T + (H - T - B) * (1 - v / max);
  return (
    <figure className="vol-chart">
      <figcaption>Volume excavé par intervalle, recouvrement compris (millions de m³)</figcaption>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Volume excavé par intervalle ; valeurs détaillées dans le tableau ci‑dessous">
        {ticks.map((t) => (
          <g key={t}>
            <line x1={L} x2={W} y1={y(t)} y2={y(t)} className="vol-chart__grid" />
            <text x={L - 6} y={y(t) + 4} textAnchor="end" className="vol-chart__tick">{t === 0 ? "0" : big(t)}</text>
          </g>
        ))}
        {rows.map((r, i) => {
          const x = L + i * bw + bw * 0.22, w = bw * 0.56, top = y(r.totalMm3), h = y(0) - top;
          return (
            <g key={r.pair} className="vol-chart__bar" tabIndex={-1}>
              <title>{`Été ${r.pair.replace("-", " → été ")} : ${big(r.totalMm3)} Mm³ excavés sur ${n0.format(r.excavatedHa)} ha`}</title>
              <rect x={L + i * bw} y={T} width={bw} height={H - T - B} className="vol-chart__hit" />
              {h > 0 ? <path d={`M${x},${y(0)} V${top + Math.min(4, h)} Q${x},${top} ${x + Math.min(4, h)},${top} H${x + w - Math.min(4, h)} Q${x + w},${top} ${x + w},${top + Math.min(4, h)} V${y(0)} Z`} /> : null}
              <text x={x + w / 2} y={top - 4} textAnchor="middle" className="vol-chart__value">{r.totalMm3 > 0 ? big(r.totalMm3) : "0"}</text>
              <text x={x + w / 2} y={H - 9} textAnchor="middle" className="vol-chart__tick">{`${String(r.pair.slice(2, 4))}→${r.pair.slice(7, 9)}`}</text>
            </g>
          );
        })}
        <line x1={L} x2={W} y1={y(0)} y2={y(0)} className="vol-chart__axis" />
      </svg>
    </figure>
  );
}

export function VolumesScenario() {
  const [data, setData] = useState<Published | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);
  const [h, setH] = useState<Hypotheses>(() => readHypotheses(window.location.search));
  useEffect(() => { document.title = "NASA in Mining — Benguerir : scénario de volumes exploités"; }, []);
  useEffect(() => {
    const c = new AbortController();
    setError(null);
    load(c.signal).then(setData).catch((e) => { if (!c.signal.aborted) setError(String(e.message ?? e)); });
    return () => c.abort();
  }, [attempt]);
  useEffect(() => { window.history.replaceState(null, "", window.location.pathname + writeHypotheses(h)); }, [h]);

  const rows = useMemo(() => (data ? scenario(data.list, h) : []), [data, h]);
  const range = useMemo(() => (data ? bounds(data.list, h) : null), [data, h]);
  const sum = total(rows);
  const set = (k: keyof Hypotheses, v: Hypotheses[keyof Hypotheses]) => setH((old) => ({ ...old, [k]: v }));
  const csvHref = data ? `data:text/csv;charset=utf-8,${encodeURIComponent(toCsv(rows, h, data.runId))}` : undefined;
  const modified = JSON.stringify(h) !== JSON.stringify(DEFAULTS);
  const first = data?.list[0].from, last = data?.list.at(-1)?.to;

  return (
    <>
      <header className="masthead">
        <a className="skip" href="#main">Aller au contenu</a>
        <div className="masthead__top"><SiteNav current="volumes" /></div>
        <h1 className="masthead__title">Scénario des volumes exploités chaque année</h1>
        <p className="masthead__tagline">
          Les images optiques et radar renseignent la surface qui change d’un été au suivant. Profondeur, part excavée, épaisseur de phosphate
          et masses volumiques sont des hypothèses de terrain : modifiez‑les pour voir leur effet.
        </p>
        <p className="presentation">Scénario calculé, pas une mesure : aucun volume ni tonnage n’a été mesuré à Benguerir. Les chiffres valent ce que valent les hypothèses.</p>
      </header>
      <main id="main" className="vol">
        {error ? (
          <div role="alert"><p>Les surfaces optiques n’ont pas pu être chargées ({error}). Vérifiez que le serveur local tourne.</p>
            <button type="button" className="btn" onClick={() => setAttempt((a) => a + 1)}>Réessayer</button></div>
        ) : !data || !range ? <p role="status">Chargement des surfaces observées…</p> : (
          <div className="vol-layout">
            <form className="vol-form" aria-labelledby="vol-hyp" onSubmit={(e) => e.preventDefault()}>
              <h2 id="vol-hyp">Hypothèses de terrain</h2>
              <fieldset className="vol-source">
                <legend>Surface observée retenue</legend>
                {SOURCES.map((s) => (
                  <label key={s.value} className="vol-radio">
                    <input type="radio" name="surface" value={s.value} checked={h.source === s.value} onChange={() => set("source", s.value)} />
                    <span><b>{s.label}</b><br /><span className="small muted">{s.basis}</span></span>
                  </label>
                ))}
              </fieldset>
              {PARAMS.map((p) => <Param key={p.key} p={p} value={h[p.key]} onChange={(v) => set(p.key, v)} />)}
              <p className="vol-form__actions">
                <button type="button" className="btn btn--quiet" disabled={!modified} onClick={() => setH(DEFAULTS)}>Revenir aux hypothèses par défaut</button>
              </p>
              <p className="small muted">Le lien de la page garde vos hypothèses : copiez‑le pour partager ce scénario.</p>
            </form>

            <section className="vol-results" aria-labelledby="vol-res" aria-live="polite">
              <h2 id="vol-res">Résultat du scénario, été {first} → été {last}</h2>
              <dl className="vol-kpis">
                <div><dt>Volume excavé cumulé</dt><dd>{big(sum.totalMm3)} <span>Mm³</span></dd>
                  <dd className="vol-kpis__range">plage des hypothèses : {big(total(range.low).totalMm3)} à {big(total(range.high).totalMm3)} Mm³</dd></div>
                <div><dt>Phosphate (selon le coefficient)</dt><dd>{big(sum.oreMt)} <span>Mt</span></dd>
                  <dd className="vol-kpis__range">{big(total(range.low).oreMt)} à {big(total(range.high).oreMt)} Mt</dd></div>
                <div><dt>Stériles</dt><dd>{big(sum.wasteMt)} <span>Mt</span></dd>
                  <dd className="vol-kpis__range">{big(total(range.low).wasteMt)} à {big(total(range.high).wasteMt)} Mt</dd></div>
                <div><dt>Surface excavée supposée</dt><dd>{n0.format(sum.excavatedHa)} <span>ha</span></dd>
                  <dd className="vol-kpis__range">sur {n0.format(sum.retainedHa)} ha de changement retenu</dd></div>
              </dl>
              <Chart rows={rows} />
              <div className="table-wrap">
                <table className="vol-table">
                  <caption>Détail par intervalle (seuil optique {n2.format(data.threshold)})</caption>
                  <thead><tr>
                    <th scope="col">Intervalle</th><th scope="col">Surface retenue (ha)</th><th scope="col">Excavée (ha)</th>
                    <th scope="col">Volume (Mm³)</th><th scope="col">Plage (Mm³)</th><th scope="col">Phosphate (Mt)</th><th scope="col">Stériles (Mt)</th>
                  </tr></thead>
                  <tbody>{rows.map((r, i) => {
                    const iv = data.list[i];
                    return (
                      <tr key={r.pair}>
                        <th scope="row">Été {iv.from} → {iv.to}{iv.unstableControl ? <span className="vol-note"> · témoin instable ({n1.format(iv.controlPct)} % changé)</span> : null}</th>
                        <td>{n0.format(r.retainedHa)}</td><td>{n0.format(r.excavatedHa)}</td><td>{big(r.totalMm3)}</td>
                        <td>{big(range.low[i].totalMm3)} – {big(range.high[i].totalMm3)}</td>
                        <td>{big(r.oreMt)}</td><td>{big(r.wasteMt)}</td>
                      </tr>
                    );
                  })}</tbody>
                  <tfoot><tr><th scope="row">Total</th><td>{n0.format(sum.retainedHa)}</td><td>{n0.format(sum.excavatedHa)}</td><td>{big(sum.totalMm3)}</td>
                    <td>{big(total(range.low).totalMm3)} – {big(total(range.high).totalMm3)}</td><td>{big(sum.oreMt)}</td><td>{big(sum.wasteMt)}</td></tr></tfoot>
                </table>
              </div>
              <p><a className="btn btn--quiet" href={csvHref} download="scenario-volumes-benguerir.csv">Télécharger ce scénario (CSV, hypothèses incluses)</a></p>

              <h3>Scénario sur les images radar Sentinel‑1A</h3>
              <p>Pour chaque été, on calcule la médiane des trois médianes mensuelles de puissance radar.
                Une cellule de {radar.pixel_m} m est retenue si VV et VH augmentent ensemble ou diminuent ensemble d’au moins {radar.main_threshold} dB
                entre deux étés. On soustrait la surface attendue au taux du témoin et on ramène un excès négatif à zéro.</p>
              <table><caption>Changements radar et volume conditionnel, sur le support commun aux {radar.dates.length} passages</caption>
                <thead><tr><th>Étés</th><th>Changement dans l’emprise (ha)</th><th>Témoin changé (%)</th><th>Excès (ha)</th><th>Scénario (Mm³)</th></tr></thead>
                <tbody>{radar.rows.filter(row => row.threshold === radar.main_threshold).map(row =>
                  <tr key={row.start}><th scope="row">{row.start} → {row.end}</th>
                    <td>{n2.format(row.study.changed * radar.pixel_m ** 2 / 10000)}</td>
                    <td>{n2.format(100 * row.control_screened.changed / row.control_screened.valid)}</td>
                    <td>{n2.format(row.excess_ha)}</td>
                    <td>{n2.format(row.excess_ha * 10000 * h.excavatedShare / 100 * h.depth / 1e6)}</td>
                  </tr>)}</tbody>
              </table>
              <p>Calcul avec {n0.format(h.excavatedShare)} % de l’excès attribué à l’excavation et {n0.format(h.depth)} m de profondeur supposée.
                Un excès nul peut coexister avec des travaux. Rugosité, humidité et remblais peuvent aussi modifier le signal.
                La couverture radar de cet atlas commence en 2020. Les deux premiers intervalles depuis 2018 figurent dans le tableau optique.</p>

              <h3>Calcul</h3>
              <ol className="vol-method">
                <li>Surface retenue = surface optique changée dans l’emprise, éventuellement diminuée du taux du témoin (source choisie à gauche).</li>
                <li>Surface excavée = surface retenue × part de nouvelle excavation.</li>
                <li>Volume excavé = surface excavée × profondeur ; dont phosphate = surface excavée × épaisseur phosphatée, le reste en stériles.</li>
                <li>Phosphate = volume de phosphate × coefficient ; stériles = volume de stériles × masse volumique.</li>
                <li>La plage met toutes les hypothèses à leur borne basse, puis à leur borne haute.</li>
              </ol>
              <h3>Ce que ce scénario ne dit pas</h3>
              <ul className="vol-method">
                <li>Le changement optique ne distingue pas une fosse d’une verse ou d’un remblai : la part excavée est une hypothèse, pas une classification.</li>
                <li>Les intervalles où le témoin change beaucoup (années humides) perdent presque tout leur excès : leur volume est sous‑estimé.</li>
                <li>Une même zone peut être excavée puis remblayée dans l’année : le volume réellement déplacé peut être plus grand.</li>
                <li>Une topographie datée et précise (lidar, photogrammétrie) ou les chiffres de production publics permettraient de caler ces hypothèses ; ce calage n’est pas fait.</li>
              </ul>
              <p className="small muted">Surfaces : calcul optique <code translate="no">{data.runId}</code>, composites Sentinel‑2 d’été. <a href="/optique">Voir les images et les surfaces</a>.</p>
            </section>
          </div>
        )}
      </main>
    </>
  );
}
