"""Apply the frozen matched-area protocol once to the spring 2023 reserve."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from uuid import uuid4

import numpy as np
import rasterio
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch

import fetch_printemps as inputs
import run_opera_robustness as robust
from nasa_in_mining.mining import export

ROOT = inputs.ROOT
SITE = inputs.HISTORY / "output/printemps"
MATCH = robust.CASE / "output"
POLS = ("VV", "VH")
LEVELS = (1.5, 2.0, 2.5)
PAIRS = [(p, t) for p in POLS for t in LEVELS]


def cube_on_grid(days, shape, affine):
    files = inputs.load(inputs.CASE / "sources.json")
    jobs = inputs.plan()
    if len(files) != len(jobs):
        raise ValueError("Nombre de sources incompatible")
    paths = {}
    for row, job in zip(files, jobs, strict=True):
        if any(row[k] != job[k] for k in job):
            raise ValueError("Source hors sélection")
        path = inputs.fetch.OUTPUT / job["path"]
        if robust.sha(path) != row["sha256"]:
            raise ValueError("Empreinte source incorrecte")
        paths[row["date"], row["granule_id"].split("_")[3], row["layer"]] = path
    cube = np.full((len(days), 2, *shape), np.nan, np.float32)
    owner = np.zeros(shape, np.uint8)
    for number, burst in enumerate(inputs.load(inputs.HISTORY / "protocol.json")["bursts"], 1):
        burst_values = np.empty_like(cube)
        good = owner == 0
        for i, day in enumerate(days):
            quality = robust.H.read_patch(paths[day, burst, "mask"], shape, affine, 32629, 30, 255)
            good &= quality == 0
            for j, pol in enumerate(POLS):
                values = robust.H.read_patch(paths[day, burst, pol], shape, affine, 32629, 30, np.nan)
                burst_values[i, j] = values
                good &= np.isfinite(values) & (values > 0)
        cube[:, :, good] = burst_values[:, :, good]
        owner[good] = number
    return cube, owner


def block_counts(blocks, strata, observed, flags, mask, strata_count):
    # Block x stratum x [reference count, observed count, six persistent counts].
    ids, inv = np.unique(blocks[mask], return_inverse=True)
    key = inv * strata_count + strata[mask]
    fields = [None, observed[mask], *(flag[mask] & observed[mask] for flag in flags)]
    counts = [np.bincount(key, weights=field, minlength=len(ids)*strata_count)
              for field in fields]
    return np.stack(counts, axis=-1).reshape(len(ids), strata_count, len(fields))


def rates(study, control):
    keep = (study[:, 1] > 0) & (control[:, 1] > 0)
    if not keep.any():
        raise ValueError("Aucune strate comparable")
    # Use the original matched footprint's stratum counts as fixed standard
    # population. A bootstrap draw resamples that same reference by block.
    weights = study[keep, 0] / study[keep, 0].sum()
    def standardized(values):
        return 100 * (weights @ (values[keep, 2:] / values[keep, 1, None]))
    return standardized(study), standardized(control), int(((study[:, 0] > 0) & ~keep).sum())


def intervals(size, rng, affine, strata, observed, flags, study, sector, strata_count):
    row, col = np.indices(observed.shape)
    x, y = affine * (col + 0.5, row + 0.5)
    blocks = (y // size).astype("int64") * 100000 + (x // size).astype("int64")
    groups = [block_counts(blocks, strata, observed, flags, mask, strata_count)
              for mask in [study, *(sector == k for k in range(8))]]
    pe, pc, _ = rates(groups[0].sum(0), sum(g.sum(0) for g in groups[1:]))
    draws = []
    dropped = 0
    for _ in range(2000):
        samples = [g[rng.integers(len(g), size=len(g))].sum(0) for g in groups]
        a, b, missing = rates(samples[0], sum(samples[1:]))
        draws.append(a - b)
        dropped += missing
    return pe, pc, np.percentile(draws, [2.5, 97.5], axis=0), dict(
        study_blocks=len(groups[0]), sector_blocks=[len(g) for g in groups[1:]], dropped_strata_events=dropped)


def write_report(out, rows, coverage, days):
    fr = lambda n: f"{n:.2f}".replace(".", ",")
    body = []
    for r in rows:
        body.append("<tr><td>" + "</td><td>".join([r["pol"], fr(r["threshold_db"]),
                    fr(r["study_pct"]), fr(r["control_pct"]), fr(r["difference_pp"]),
                    f'{fr(r["lo_1km"])} à {fr(r["hi_1km"])}',
                    f'{fr(r["lo_2km"])} à {fr(r["hi_2km"])}']) + "</td></tr>")
    desc = []
    for r in rows:
        if r["threshold_db"] == 2:
            result = ("une proportion plus faible dans l’emprise" if max(r["hi_1km"],r["hi_2km"]) < 0 else
                      "une proportion plus élevée dans l’emprise" if min(r["lo_1km"],r["lo_2km"]) > 0 else
                      "un contraste dont l’intervalle inclut zéro pour au moins une taille de blocs")
            desc.append(f'En {r["pol"]}, l’écart de {fr(r["difference_pp"])} points indique {result}.')
    html = f"""<!doctype html><html lang="fr"><meta charset="utf-8"><title>Benguerir · Printemps 2023</title>
<style>body{{max-width:66rem;margin:2rem auto;color:#253839;font:17px/1.55 system-ui}}table{{border-collapse:collapse;width:100%}}td,th{{text-align:left;padding:.55rem;border-bottom:1px solid #bccfce}}img{{max-width:100%}}a{{color:#16586e}}</style>
<main><a href="../atlas-interactif.html">Retour à l’atlas</a><h1>Printemps 2023 · Évaluation sur huit passages réservés</h1>
<p>Les mêmes terrains et seuils que dans les six étés sont utilisés pour examiner la transférabilité saisonnière à Benguerir.</p>
<h2>Résultats au seuil principal de 2 dB</h2><p>{' '.join(desc)} Le signal mesure des variations de rétrodiffusion. Leur cause reste indéterminée.</p>
<table><thead><tr><th>Canal</th><th>Seuil (dB)</th><th>Emprise (%)</th><th>Témoins (%)</th><th>Écart (points)</th><th>IC 95 % · 1 km</th><th>IC 95 % · 2 km</th></tr></thead><tbody>{''.join(body)}</tbody></table>
<h2>Persistance à la fin du printemps</h2><img src="cartes.png" alt="Hausse, baisse et autres évolutions sur les terrains appariés ; contour de l’emprise en noir.">
<p>Référence du début de saison : {', '.join(days[:3])}. Chacune des trois dates terminales ({', '.join(days[-3:])}) doit franchir le seuil dans le même sens. Les huit dates servent au contrôle du support.</p>
<p>Cellules de 30 m retenues : {coverage['study_used']} sur {coverage['study_reference']} dans l’emprise, {coverage['control_used']} sur {coverage['control_reference']} chez les témoins. La pondération utilise la distribution initiale des strates pente × occupation du sol.</p>
<p>Le contraste printanier porte sur une seule saison. Les écarts des six étés sont disponibles dans la <a href="../portfolio/index.html">synthèse historique</a>.</p>
<p><a href="resultats.csv">Résultats CSV</a> · <a href="strates.csv">Couverture et poids par strate</a> · <a href="VV.tif">Carte VV</a> · <a href="VH.tif">Carte VH</a> · <a href="support.tif">Support des huit dates</a> · <a href="summary.json">Dates et méthode</a> · <a href="manifest.json">Empreintes</a></p></main></html>"""
    (out / "index.html").write_text(html, encoding="utf-8", newline="\n")


def calculate(out):
    sources = inputs.CASE / "sources.json"
    protocol = inputs.load(inputs.PROTOCOL)
    days = protocol["réserve"]["dates_catalogue"]
    if set(days) & set(inputs.load(inputs.HISTORY / "output/summary.json")["dates"]):
        raise ValueError("Chevauchement avec le développement")
    baseline = inputs.load(MATCH / "manifest.json")
    for item in baseline["outputs"]:
        if robust.sha(MATCH / item["path"]) != item["sha256"]:
            raise ValueError(item["path"])
    raster_dir = MATCH / "rasters"
    def raster(name):
        with rasterio.open(raster_dir / name) as ds:
            return ds.read(1), ds.transform
    ctrl, affine = raster("controls.tif")
    lc, lc_aff = raster("landcover2020.tif")
    slope, slope_aff = raster("slope_deg.tif")
    if affine != lc_aff or affine != slope_aff:
        raise ValueError("Grilles incompatibles")
    study = ctrl == 2
    control = (ctrl >= 20) & (ctrl < 28)
    sector = np.where(control, ctrl-20, -1).astype(int)
    strata_ids = inputs.load(MATCH / "summary.json")["matched_strata"]
    bins = inputs.load(robust.CASE / "protocol.json")["priority_1_matched_controls"]["strata"]["slope_bins_deg"]
    code = 10*np.nan_to_num(lc).astype(int) + np.digitize(slope, bins[1:-1])
    strata = np.searchsorted(strata_ids, code)
    if not np.isin(code[study | control], strata_ids).all():
        raise ValueError("Strate inconnue dans le domaine apparié")
    cube, owner = cube_on_grid(days, ctrl.shape, affine)
    observed = owner > 0
    strata_rows = []
    for st in strata_ids:
        s, c = study & (code == st), control & (code == st)
        ns, nc = int((s & observed).sum()), int((c & observed).sum())
        strata_rows.append(dict(stratum=st, study_reference=int(s.sum()), control_reference=int(c.sum()),
                                study_valid=ns, control_valid=nc, retained=bool(ns and nc)))
    kept = np.isin(code, [r["stratum"] for r in strata_rows if r["retained"]])
    weight_total = sum(r["study_reference"] for r in strata_rows if r["retained"])
    for row in strata_rows:
        row["weight"] = row["study_reference"]/weight_total if row["retained"] else 0
    export.write_csv(out / "strates.csv", strata_rows)
    domain = study | control
    coverage = dict(study_reference=int(study.sum()), control_reference=int(control.sum()),
                    study_used=int((study & kept & observed).sum()), control_used=int((control & kept & observed).sum()))
    export.write_geotiff(out / "support.tif", np.where(domain, owner, 255).astype("uint8"), affine, 32629, nodata=255,
                         tags={"codes":"0 non observable, 1 premier burst, 2 second burst, 255 hors domaine"})
    flags = []
    fig, axes = plt.subplots(1, 2, figsize=(10, 6))
    for j, pol in enumerate(POLS):
        for level in LEVELS:
            state, _ = robust.persistence(cube[:,j], 3, level, observed)
            flags.append(state != 0)
            if level == 2:
                image = np.where(domain & kept & observed, state, np.nan).astype("float32")
                export.write_geotiff(out / f"{pol}.tif", image, affine, 32629,
                                     tags={"classes":"-1 baisse, 0 autre évolution, +1 hausse", "threshold_db":"2"})
                axes[j].imshow(image, cmap=ListedColormap(["#2472a3","#e1e6e6","#a23824"]), vmin=-1,vmax=1,interpolation="nearest")
                axes[j].contour(study, levels=[0.5],colors="#293b39",linewidths=.45)
                axes[j].set_title(pol)
                axes[j].axis("off")
    fig.legend(handles=[Patch(color=c,label=s) for c,s in zip(("#2472a3","#e1e6e6","#a23824"),("Baisse","Autre évolution","Hausse"))],loc="lower center",ncol=3)
    fig.suptitle("Benguerir · Persistance à 2 dB au printemps 2023")
    fig.savefig(out/"cartes.png", dpi=125)
    plt.close(fig)
    rng = np.random.default_rng(20261124)
    rows = [dict(pol=p, threshold_db=t) for p,t in PAIRS]
    blocks = {}
    for size in (1000, 2000):
        pe, pc, ci, stats = intervals(size, rng, affine, strata, observed, flags, study & kept,
                                      np.where(kept, sector, -1), len(strata_ids))
        blocks[str(size)] = stats
        for i, r in enumerate(rows):
            r.update(study_pct=pe[i], control_pct=pc[i], difference_pp=pe[i]-pc[i])
            r[f"lo_{size//1000}km"], r[f"hi_{size//1000}km"] = ci[:,i]
    export.write_csv(out / "resultats.csv", rows)
    export.write_json(out / "summary.json", dict(dates=days, coverage=coverage, blocks=blocks, historical_run=baseline["run_id"],
                      reference_dates=days[:3], terminal_dates=days[-3:], bootstrap_seed=20261124, bootstrap_replicates=2000))
    write_report(out, rows, coverage, days)
    evidence = [inputs.PROTOCOL, inputs.HISTORY/"protocol.json", sources, inputs.HISTORY/"output/portfolio/reserve.json",
                MATCH/"manifest.json", robust.CASE/"protocol.json", Path(__file__).resolve(), Path(inputs.__file__),
                Path(inputs.fetch.__file__), Path(robust.__file__), Path(robust.H.__file__), Path(export.__file__)]
    hashes = {p.name: robust.sha(p) for p in sorted(out.iterdir())}
    files = {p.relative_to(ROOT).as_posix(): robust.sha(p) for p in evidence}
    run_id = "MAM23-" + hashlib.sha256(json.dumps([files,hashes],sort_keys=True).encode()).hexdigest()[:16]
    export.write_json(out/"manifest.json", dict(run_id=run_id, inputs=files, outputs=hashes))
    print(run_id, coverage, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=SITE)
    target = parser.parse_args().output.resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    # A regular sibling inherits the atlas access rights on Windows. A directory
    # moved out of TemporaryDirectory would retain its owner-only access list.
    stage = target.with_name(f".{target.name}-{uuid4().hex}.pending")
    stage.mkdir()
    try:
        calculate(stage)
        if target.exists():
            if {p.name:robust.sha(p) for p in stage.iterdir()} != {p.name:robust.sha(p) for p in target.iterdir()}:
                raise ValueError("La sortie existante diffère. Utiliser --output pour comparer les versions.")
        else:
            stage.rename(target)
    finally:
        if stage.exists():
            for artifact in stage.iterdir():
                artifact.unlink()
            stage.rmdir()


if __name__ == "__main__":
    main()
