"""Select and cache the Sentinel-2 scenes of the summers 2015–2017 and of the 2018 catalogue bridge (amendment 1.0.3),
and of the 2019 bridge that checks the harmonisation of amendment 1.0.5.

Source: Microsoft Planetary Computer, collection sentinel-2-l2a (anonymous). The short-lived SAS token is requested at
read time, kept in memory and never written or printed; the scene list and the cache keys hold the unsigned URLs.
Crops are written next to those of the optical atlas (.cache/benguerir-optique), in the same format and on the same extent.

Run from the repository root:  .venv/Scripts/python.exe scripts/fetch_suivi_etes_anciens.py [--offline]
"""
import argparse
import hashlib
import json
import time
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import rasterio
import requests
from rasterio.windows import from_bounds

ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / "cases/benguerir-suivi-surfaces"
CACHE = ROOT / ".cache/benguerir-optique"
SCENES_ATLAS = ROOT / "cases/benguerir-optique/scenes.json"
OUT = CASE / "scenes-anciennes.json"
STAC = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
SAS = "https://planetarycomputer.microsoft.com/api/sas/v1/token/sentinel-2-l2a"
UA = "nasa-in-mining/1.0 (student research, public data)"
ASSETS = {"blue": "B02", "green": "B03", "red": "B04", "nir": "B08", "swir16": "B11", "swir22": "B12", "scl": "SCL"}
YEARS = (2015, 2016, 2017)
ANCHORS = ("06-15", "07-15", "08-15")
SEPTEMBER = "09-15"
RADIUS, WIDE, MAX_CLOUD, ORBIT = 6, 16, 20.0, 137


def load(p):
    return json.loads(p.read_text(encoding="utf-8"))


def save(p, obj):
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def get(method, url, **kw):
    for attempt in range(6):
        try:
            r = requests.request(method, url, headers={"User-Agent": UA}, timeout=90, **kw)
            if r.status_code in (429, 500, 502, 503, 504):
                raise requests.HTTPError(str(r.status_code))
            r.raise_for_status()
            return r
        except (requests.ConnectionError, requests.HTTPError, requests.Timeout):
            if attempt == 5:
                raise
            time.sleep(2 + 3 * attempt)


def items(start, end):
    body = {"collections": ["sentinel-2-l2a"], "bbox": [-7.83, 32.25, -7.82, 32.26], "datetime": f"{start}T00:00:00Z/{end}T23:59:59Z",
            "limit": 200, "query": {"s2:mgrs_tile": {"eq": "29SPR"}}}
    page = get("POST", STAC, json=body).json()
    if any(link.get("rel") == "next" for link in page.get("links", [])):
        raise RuntimeError("réponse du catalogue paginée : sélection incomplète")
    return page["features"]


def row(year, anchor, role, it):
    p = it["properties"]
    return {"year": year, "anchor": anchor, "role": role, "catalogue": "planetary-computer", "id": it["id"], "date": p["datetime"][:10],
            "platform": p["platform"], "relative_orbit": p["sat:relative_orbit"], "cloud_pct": p["eo:cloud_cover"],
            "baseline": p["s2:processing_baseline"], "offset_applied": False,
            "urls": {k: it["assets"][a]["href"].split("?")[0] for k, a in ASSETS.items()}}


def select_year(year):
    pool = [it for it in items(f"{year}-06-01", f"{year}-09-30")
            if it["properties"]["platform"] == "Sentinel-2A" and it["properties"]["sat:relative_orbit"] == ORBIT]
    chosen, rows = set(), []
    def pick(anchor, radius, max_cloud):
        a = date.fromisoformat(f"{year}-{anchor}")
        cands = [(it["properties"]["eo:cloud_cover"], abs((date.fromisoformat(it["properties"]["datetime"][:10]) - a).days), it["id"], it)
                 for it in pool if it["id"] not in chosen and abs((date.fromisoformat(it["properties"]["datetime"][:10]) - a).days) <= radius
                 and it["properties"]["eo:cloud_cover"] <= max_cloud]
        return min(cands, key=lambda c: c[:3])[3] if cands else None
    for anchor in ANCHORS:
        it = pick(anchor, RADIUS, MAX_CLOUD) or pick(anchor, WIDE, MAX_CLOUD)
        used = anchor
        if it is None:
            it, used = pick(SEPTEMBER, RADIUS, MAX_CLOUD), SEPTEMBER
        if it is None:
            raise SystemExit(f"aucune scène admissible pour {year}-{anchor}")
        chosen.add(it["id"])
        rows.append(row(year, f"{year}-{used}", "composite", it))
    return rows


def select_bridge(year=2018):
    """The Planetary Computer versions of the three dates of the published composite of `year` (2018: amendment 1.0.3; 2019: 1.0.5)."""
    dates = [s["date"] for s in load(SCENES_ATLAS) if s["year"] == year and s["role"] == "composite"]
    pool = {it["properties"]["datetime"][:10]: it for it in items(f"{year}-06-01", f"{year}-08-31") if it["properties"]["platform"] == "Sentinel-2A"}
    return [row(year, d, f"raccord-{year}", pool[d]) for d in dates]


def collect(r, extent, offline, token):
    path = CACHE / f"{r['id']}.npz"
    key = {"scene": r["id"], "urls": r["urls"], "extent": list(extent)}
    record = path.with_suffix(".json")
    if record.exists() and path.exists():
        meta = load(record)
        if meta["key"] == key and meta["sha256"] == sha(path):
            return meta["sha256"]
    if offline:
        raise SystemExit("recadrage manquant ou modifié : " + r["id"])
    arrays = {}
    env = {"GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR", "GDAL_HTTP_USERAGENT": UA, "CPL_VSIL_CURL_ALLOWED_EXTENSIONS": ".tif",
           "GDAL_HTTP_MAX_RETRY": "5", "GDAL_HTTP_RETRY_DELAY": "3"}
    with rasterio.Env(**env):
        for name, url in r["urls"].items():
            res = 10 if name in ("red", "green", "blue", "nir") else 20
            with rasterio.open(url + "?" + token()) as ds:
                window = from_bounds(*extent, ds.transform)
                offsets = np.array([window.col_off, window.row_off, window.width, window.height])
                if ds.crs.to_epsg() != 32629 or ds.res != (res, res) or not np.allclose(offsets, offsets.round(), rtol=0, atol=1e-6):
                    raise SystemExit("grille native incompatible pour " + name)
                data = ds.read(1, window=window.round_offsets().round_lengths(), masked=True, boundless=True)
                arrays[name] = data.filled(0)
    tmp = path.with_suffix(".partial.npz")
    np.savez_compressed(tmp, **arrays)
    tmp.replace(path)
    digest = sha(path)
    save(record, {"key": key, "sha256": digest})
    return digest


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--offline", action="store_true")
    args = ap.parse_args()
    if OUT.exists():
        rows = load(OUT)
        if not any(r["role"] == "raccord-2019" for r in rows):      # amendment 1.0.5: independent check of the harmonisation
            if args.offline:
                raise SystemExit("raccord 2019 absent")
            rows += select_bridge(2019)
            save(OUT, rows)
    else:
        if args.offline:
            raise SystemExit("sélection absente")
        rows = [r for y in YEARS for r in select_year(y)] + select_bridge()
        save(OUT, rows)
    # same extent as the crops of the optical atlas used for 2018–2025
    extent = load(CACHE / f"{load(SCENES_ATLAS)[0]['id']}.json")["key"]["extent"]
    cache = {}
    def token():
        if "t" not in cache or time.time() - cache["at"] > 1800:
            cache["t"], cache["at"] = get("GET", SAS).json()["token"], time.time()
        return cache["t"]
    for r in rows:
        print(r["year"], r["role"], r["date"], r["id"], collect(r, extent, args.offline, token)[:12], flush=True)


if __name__ == "__main__":
    main()
