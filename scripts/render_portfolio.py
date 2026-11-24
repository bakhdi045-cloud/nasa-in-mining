"""Assemble the short portfolio report from verified, versioned study products."""
import csv
import hashlib
import json
import shutil
from pathlib import Path

from portfolio_context import ATLAS, CACHE, CASE, OUT, ROOT, read_json, save_json

ROBUST = ROOT / "cases/benguerir-opera-robustness/output"
RAIN = ROBUST.parent / "pluie"
INVENTORY = ROOT / "docs/agent-history/20261118T233153Z-opera-history/tables/acquisitions.csv"
NISAR = ROOT / "cases/benguerir-surface-study/output/exports/acquisitions.csv"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def fr(value, precision=2):
    return f"{float(value):.{precision}f}".replace(".", ",").replace("-", "−") if value not in ("", None) else "indisponible"


def main():
    source_paths = [CASE / "protocole-portfolio.json", INVENTORY, NISAR, ATLAS / "zones.geojson",
                    ROBUST.parent / "protocol.json", Path(__file__).resolve(), ROOT / "scripts/portfolio_context.py"]
    for folder in (ATLAS, ROBUST, RAIN):
        manifest = read_json(folder / "manifest.json")
        for entry in manifest["outputs"]:
            if digest(folder / entry["path"]) != entry["sha256"]:
                raise ValueError("Empreinte incorrecte : " + entry["path"])
        source_paths.append(folder / "manifest.json")
    for source, name in (("maps/temoins_apparies.png", "temoins.png"), ("figure_six_etes.png", "six-etes.png"),
                         ("robustness.csv", "robustesse.csv"), ("radar_series.csv", "series-radar.csv")):
        shutil.copyfile(ROBUST / source, OUT / name)
    shutil.copyfile(RAIN / "figure_pluie_radar.png", OUT / "pluie-radar.png")
    shutil.copyfile(RAIN / "covariation.csv", OUT / "covariations.csv")
    shutil.copyfile(CASE / "protocole-portfolio.json", OUT / "protocole.json")
    protocol = read_json(OUT / "protocole.json")
    holdout = protocol["réserve"]["dates_catalogue"]
    candidates = {r["date_utc"]:r for r in read_csv(INVENTORY) if r["date_utc"] in holdout
                  and r["relative_orbit"] == "T154" and r["platform"] == "Sentinel-1A"
                  and r["eligible_for_season_screen"] == "True"
                  and r["burst_ids"] == "T154-329517-IW3|T154-329518-IW3"}
    dates = read_json(ATLAS / "summary.json")["dates"]
    if set(holdout) != candidates.keys() or set(dates).intersection(holdout):
        raise ValueError("Vérifier l'éligibilité et la séparation de la réserve")
    save_json(OUT / "reserve.json", [candidates[d] for d in holdout])
    from datetime import date
    gaps = [abs((date.fromisoformat(day)-date.fromisoformat(row["time_utc"][:10])).days)
            for row in read_csv(NISAR) for day in dates]
    gap = min(gaps)
    if gap <= 3:
        raise ValueError("Des dates NISAR proches exigent une nouvelle évaluation")
    rain = read_csv(OUT / "pluie.csv")
    second_rain = {r["date"]:r for r in read_csv(RAIN / "pluie_acquisitions.csv")}
    for row in rain:
        for daily_key, reference_key in (("pluie_3j_mm", "rain_72h_mm"), ("pluie_7j_mm", "rain_7d_mm")):
            if abs(float(row[daily_key]) - float(second_rain[row["date"]][reference_key])) > 0.005:
                raise ValueError("Désaccord entre séries de pluie à la date " + row["date"])
    optics = read_csv(OUT / "optique.csv")
    robust = read_csv(OUT / "robustesse.csv")
    results = { (int(r["year"]),r["polarization"]):r for r in robust
               if r["comparison"] == "témoins appariés" and float(r["threshold_db"]) == 2 }
    if sorted(r["date"] for r in rain) != dates or len(results) != 12 or len(optics) != 12:
        raise ValueError("Couverture des résultats incomplète")
    table = []
    for year in range(2020, 2026):
        values = []
        for pol in ("VV","VH"):
            r = results[year,pol]
            values.append(f'{fr(r["difference_pp"])} [{fr(r["ci95_low_pp_1km"])} à {fr(r["ci95_high_pp_1km"])}]')
        a,b = [next(r for r in optics if int(r["annee"])==year and r["groupe_vv"]==group)
               for group in ("persistantes","autres")]
        available = [float(r["pluie_7j_mm"]) for r in rain if r["date"].startswith(str(year)) and r["pluie_7j_mm"]]
        rain_cell = fr(max(available)) if available else "indisponible"
        table.append(f'<tr><th><a href="../atlas-interactif.html#ete={year}">{year}</a></th>'
                     f'<td>{values[0]}</td><td>{values[1]}</td><td>{fr(a["mediane_abs_delta_ndvi"],3)} / {fr(b["mediane_abs_delta_ndvi"],3)}</td>'
                     f'<td>{a["observables"]} / {a["cellules"]}</td><td>{rain_cell}</td></tr>')
    template = CASE / "rapport-portfolio.html"
    source_paths.append(template)
    document = template.read_text(encoding="utf-8").replace("{{lignes}}","\n".join(table)).replace("{{ecart_nisar}}",str(gap))
    (OUT / "index.html").write_text(document, encoding="utf-8", newline="\n")
    optical_sources = []
    for path in sorted(CACHE.glob("catalogue-*.json")):
        item = read_json(path)
        if item:
            optical_sources.append({"anchor":path.stem[10:], "id":item["id"], "datetime":item["properties"]["datetime"],
                                    "assets": {k:item["assets"][k]["href"] for k in ("scl","red","nir")},
                                    "baseline":item["properties"]["s2:processing_baseline"],
                                    "offset_applied":item["properties"]["earthsearch:boa_offset_applied"]})
    save_json(OUT / "scenes.json", optical_sources)
    source_paths += sorted(p for p in CACHE.iterdir() if p.suffix in (".npz",".json"))
    outputs = {p.name:digest(p) for p in sorted(OUT.iterdir()) if p.is_file() and p.name != "manifest.json"}
    run_id = "PORT-" + hashlib.sha256(json.dumps(outputs, sort_keys=True).encode()).hexdigest()[:16]
    save_json(OUT / "manifest.json", {"run_id":run_id, "atlas_run": read_json(ATLAS/"manifest.json")["run_id"],
              "matched_run":read_json(ROBUST/"manifest.json")["run_id"],
              "rain_run":read_json(RAIN/"manifest.json")["run_id"],
              "inputs":{p.relative_to(ROOT).as_posix():digest(p) for p in source_paths}, "outputs":outputs})
    print(run_id, len(outputs), "sorties, trois manifestes scientifiques contrôlés")


if __name__ == "__main__":
    main()
