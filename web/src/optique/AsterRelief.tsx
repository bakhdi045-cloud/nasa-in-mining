import { useEffect, useState } from "react";

const base = "/historique/relief-paire/";
const number = new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 2 });
const date = new Intl.DateTimeFormat("fr-FR", { dateStyle: "long", timeZone: "UTC" });
type Relief = {
  dates: string[]; classes_ha: Record<string, number>; observable_ha: number; run_id: string;
  block_counts: number[]; pairs: { lod_m: number; test_fraction_above: number };
};

export function AsterRelief() {
  const [result, setResult] = useState<Relief | null>(null);
  const [error, setError] = useState(false);
  const [zoom, setZoom] = useState(1);
  useEffect(() => {
    const ctrl = new AbortController();
    fetch(base + "resume.json", { signal: ctrl.signal }).then(async r => {
      if (!r.ok) throw new Error();
      const data = await r.json();
      if (!ctrl.signal.aborted) setResult(data);
    }).catch(() => { if (!ctrl.signal.aborted) setError(true); });
    // The optical publication is loaded asynchronously before this section mounts.
    if (window.location.hash === "#relief") document.getElementById("relief")?.scrollIntoView();
    return () => ctrl.abort();
  }, []);
  return <section className="opt-panel" id="relief"><h2>Relief ASTER et matériaux déplacés</h2>
    {result ? <>
      <p>Comparaison topographique du <time dateTime={result.dates[0]}>{date.format(new Date(result.dates[0]))}</time> au <time dateTime={result.dates[1]}>{date.format(new Date(result.dates[1]))}</time> · grille de 30 m.</p>
      <div className="opt-layout"><div>
        <label>Agrandissement du relief <select value={zoom} onChange={e => setZoom(Number(e.target.value))}>
          {[1,2,4].map(z => <option key={z} value={z}>{z * 100} %</option>)}</select></label>
        <div className="opt-viewport" tabIndex={0} role="region" aria-label="Carte des différences d’altitude ASTER">
          <div className="opt-plane" style={{ width: zoom*100+"%", height: zoom*100+"%" }}>
            <img src={base+"carte.png"} alt="Différences de hauteur dans l’emprise de recherche, nord en haut" style={{ maxWidth:"100%", height:"100%", objectFit:"contain" }}/>
          </div>
        </div>
      </div><div><h3>Différences apparentes</h3>
        <p>Sur {number.format(result.observable_ha)} ha comparables, le seuil local de détection est de <strong>{number.format(result.pairs.lod_m)} m</strong>.</p>
        <table><caption>Surface par classe</caption><thead><tr><th>Classe</th><th>Hectares</th></tr></thead>
          <tbody>{[["4","Baisse apparente","#b14f18"],["5","Hausse apparente","#12788d"],["2","Sous le seuil","#e6e9e4"],["1","Sans mesure","#64707a"]].map(([k,label,color])=><tr key={k}><th scope="row"><span className="opt-legend"><i style={{background:color}}/>{label}</span></th><td>{number.format(result.classes_ha[k])}</td></tr>)}</tbody>
        </table>
        <p>Sur {result.block_counts[2]} blocs témoins réservés, {number.format(100*result.pairs.test_fraction_above)} % des cellules franchissent aussi ce seuil.</p>
        <p><strong>Volume et tonnage indéterminés.</strong> Une seule paire est exploitable. La comparaison initiale sur quatre dates donne une couverture commune nulle. Les écarts peuvent inclure des erreurs de reconstruction du relief.</p>
      </div></div>
      <div className="opt-links"><a href={base+"difference.tif"} download>Différence d’altitude (GeoTIFF)</a>
        <a href={base+"classes.tif"} download>Classes et couverture (GeoTIFF)</a><a href={base+"resume.json"}>Contrôles de la paire</a>
        <a href="/historique/relief/resume.json">Essai initial sur quatre dates</a><a href="/historique/relief-inventaire.json">Qualité des onze produits</a></div>
    </> : <p role="status">{error ? "Résultat ASTER indisponible." : "Chargement du relief…"}</p>}
  </section>;
}
