import { useEffect, useState } from "react";
import { SiteNav } from "../components/SiteNav";

/** One published result as served by /api/resultats (findings computed server-side from the published files). */
export interface ResultEntry {
  id: string;
  rang: "principal" | "complement" | "base";
  titre: string;
  periode: { debut: number; fin: number; libelle: string };
  donnees: string;
  question: string;
  constat: string | null;
  contexte?: string | null;
  statut: { donnees: string; calcul: string; comparaison: string; validation: string };
  run_id: string | null;
  page: string;
  image: string | null;
  image_alt?: string;
  preuves: { label: string; url: string; kind: string }[];
}

const STATUS_LABELS: [keyof ResultEntry["statut"], string][] = [
  ["donnees", "Données"], ["calcul", "Calcul"], ["comparaison", "Comparaison"], ["validation", "Validation"],
];

function isResultList(x: unknown): x is ResultEntry[] {
  return Array.isArray(x) && x.every((e) => e && typeof e.id === "string" && typeof e.titre === "string"
    && e.periode && typeof e.periode.debut === "number" && e.statut && Array.isArray(e.preuves));
}

/** The archive as a time axis: each result is drawn over the years it covers, and links to its entry below. */
function Timeline({ items }: { items: ResultEntry[] }) {
  const first = Math.min(...items.map((e) => e.periode.debut));
  const last = Math.max(...items.map((e) => e.periode.fin));
  const years = Array.from({ length: last - first + 1 }, (_, i) => first + i);
  const col = (y: number) => y - first + 2;
  return (
    <figure className="timeline" aria-labelledby="timeline-caption">
      <figcaption id="timeline-caption">Années couvertes par chaque résultat</figcaption>
      <div className="timeline__grid" style={{ gridTemplateColumns: `minmax(16rem, 21rem) repeat(${years.length}, minmax(0, 1fr))` }}>
        <span className="timeline__corner" style={{ gridRow: 1, gridColumn: 1 }} aria-hidden="true" />
        {years.map((y) => <span key={y} className="timeline__year" style={{ gridRow: 1, gridColumn: col(y) }} aria-hidden="true">{y}</span>)}
        {items.map((e, row) => (
          <a key={e.id} href={`#r-${e.id}`} className={`timeline__bar timeline__bar--${e.rang}`}
             style={{ gridRow: row + 2, gridColumn: `${col(e.periode.debut)} / ${col(e.periode.fin) + 1}` }}>
            <span className="sr-only">{e.titre}, {e.periode.libelle}</span>
          </a>
        ))}
        {items.map((e, row) => (
          <span key={`l-${e.id}`} className="timeline__label" style={{ gridRow: row + 2 }} aria-hidden="true">{e.titre}</span>
        ))}
        {years.map((y) => <span key={`r-${y}`} className="timeline__rule" style={{ gridColumn: col(y), gridRow: `2 / ${items.length + 2}` }} aria-hidden="true" />)}
      </div>
    </figure>
  );
}

function Evidence({ entry }: { entry: ResultEntry }) {
  if (!entry.preuves.length) return null;
  return (
    <div className="result__evidence">
      <h3 id={`p-${entry.id}`}>Fichiers publiés</h3>
      <ul aria-labelledby={`p-${entry.id}`}>
        {entry.preuves.map((p) => (
          <li key={p.url}><a href={p.url}>{p.label}</a> <span className="result__kind">{p.kind.toUpperCase()}</span></li>
        ))}
      </ul>
    </div>
  );
}

function Status({ entry }: { entry: ResultEntry }) {
  return (
    <dl className="result__status">
      {STATUS_LABELS.map(([k, label]) => (
        <div key={k} className={k === "validation" ? "result__status-limit" : undefined}>
          <dt>{label}</dt><dd>{entry.statut[k]}</dd>
        </div>
      ))}
    </dl>
  );
}

function Result({ entry }: { entry: ResultEntry }) {
  const principal = entry.rang === "principal";
  return (
    <article id={`r-${entry.id}`} className={`result${principal ? " result--principal" : ""}`} aria-labelledby={`t-${entry.id}`}>
      <p className="result__period">{entry.periode.libelle}</p>
      <div className="result__body">
        {principal ? <p className="result__flag">Résultat principal</p> : null}
        <h2 id={`t-${entry.id}`}>{entry.titre}</h2>
        <p className="result__question">{entry.question}</p>
        {entry.constat ? <p className="result__finding">{entry.constat}</p> : <p className="result__finding muted">Ouvrir la page pour lire le résultat.</p>}
        {entry.contexte ? <p className="muted small">{entry.contexte}</p> : null}
        <p className="result__data">{entry.donnees}</p>
        <Status entry={entry} />
        <p className="result__actions">
          <a className="btn" href={entry.id === "comparateur-optique" ? "/optique" : entry.page}>Ouvrir « {entry.titre} »</a>
          {entry.run_id ? <span className="result__run">Exécution <code translate="no">{entry.run_id}</code></span> : null}
        </p>
        <Evidence entry={entry} />
      </div>
      {entry.image ? (
        <a className="result__figure" href={entry.image}>
          <img src={entry.image} alt={entry.image_alt ?? ""} loading={principal ? "eager" : "lazy"} width={640} height={420} />
        </a>
      ) : null}
    </article>
  );
}

export function ResultsHub() {
  const [items, setItems] = useState<ResultEntry[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);
  useEffect(() => { document.title = "NASA in Mining — Benguerir : vue d’ensemble des résultats"; }, []);
  useEffect(() => {
    const controller = new AbortController();
    setError(null);
    fetch("/api/resultats", { signal: controller.signal, headers: { Accept: "application/json" } })
      .then(async (r) => {
        if (!r.ok) throw new Error(`le serveur a répondu HTTP ${r.status}`);
        const body: unknown = await r.json();
        if (!isResultList(body)) throw new Error("format de l’inventaire non reconnu");
        setItems(body);
      })
      .catch((e) => { if (!controller.signal.aborted) setError(String(e.message ?? e)); });
    return () => controller.abort();
  }, [attempt]);
  return (
    <>
      <header className="masthead masthead--hub">
        <a className="skip" href="#main">Aller au contenu</a>
        <div className="masthead__top"><SiteNav current="resultats" /></div>
        <h1 className="masthead__title">Ce que les archives radar et optiques montrent à Benguerir</h1>
        <p className="masthead__tagline">
          {items?.length ? `${items.length} résultats publiés, de ${Math.min(...items.map(e => e.periode.debut))} à ${Math.max(...items.map(e => e.periode.fin))}.` : "Résultats publiés."} Chaque étude présente ses mesures et leurs limites.
        </p>
        {items?.length ? <Timeline items={items} /> : null}
      </header>
      <main id="main" className="hub">
        {error ? (
          <div role="alert" className="hub__error">
            <h2>L’inventaire des résultats n’a pas pu être chargé</h2>
            <p>Cause : {error}. Vérifier que le serveur local tourne, puis réessayer.</p>
            <button type="button" className="btn" onClick={() => setAttempt((a) => a + 1)}>Réessayer</button>
          </div>
        ) : !items ? (
          <p role="status">Chargement de l’inventaire…</p>
        ) : items.length === 0 ? (
          <p>Aucun résultat publié n’a été trouvé dans le dossier des cas. Lancer un calcul puis publier son exécution.</p>
        ) : (
          <>
            {items.map((e) => <Result key={e.id} entry={e} />)}
            <aside className="hub__limits" aria-labelledby="limits-title">
              <h2 id="limits-title">Ce que ces résultats ne disent pas</h2>
              <ul>
                <li>L’emprise étudiée est une emprise de recherche cartographiée, pas un contour officiel de la mine.</li>
                <li>Aucun résultat n’a été validé sur le terrain ni confirmé par l’exploitant : ce sont des évaluations sur archives publiques.</li>
                <li>Un changement radar n’a pas de cause attribuée : travaux, humidité, rugosité, végétation et arrosage restent possibles.</li>
              </ul>
            </aside>
          </>
        )}
      </main>
    </>
  );
}
