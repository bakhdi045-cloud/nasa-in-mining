"""Fetch the dated ASTER DEMs into the ignored cache. Never log redirected URLs."""
import hashlib
import argparse
import json
from pathlib import Path
from urllib.parse import urlsplit

import requests
import rasterio
from nasa_in_mining.access.remote import session

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".cache" / "aster-benguerir"
SCENES = {"2018": "G3673728499-LPCLOUD", "2025": "G4414290634-LPCLOUD",
          "2018_check": "G3673187235-LPCLOUD", "2025_check": "G3914360163-LPCLOUD"}


def fetch(year, concept):
    metadata_url = f"https://cmr.earthdata.nasa.gov/search/concepts/{concept}.umm_json"
    response = requests.get(metadata_url, timeout=30)
    response.raise_for_status()
    meta = response.json()
    link = next(u["URL"] for u in meta["RelatedUrls"] if u["Type"] == "GET DATA" and
                urlsplit(u["URL"]).hostname == "data.lpdaac.earthdatacloud.nasa.gov" and u["URL"].endswith(".tif"))
    path = CACHE / link.rsplit("/", 1)[1]
    archive = next(a for a in meta["DataGranule"]["ArchiveAndDistributionInformation"] if a["Name"] == path.name)
    checksum = archive["Checksum"]
    def verified(file):
        return file.exists() and hashlib.new(checksum["Algorithm"].lower().replace("-", ""), file.read_bytes()).hexdigest().lower() == checksum["Value"].lower()
    if not verified(path):
        tmp = path.with_suffix(".partial")
        try:
            with session().get(link, stream=True, timeout=(20, 100)) as data:
                if data.status_code != 200 or "html" in data.headers.get("Content-Type", ""):
                    raise RuntimeError(f"Accès au GeoTIFF refusé ou incomplet (HTTP {data.status_code}, hôte {urlsplit(data.url).hostname})")
                with tmp.open("wb") as out:
                    for chunk in data.iter_content(1024 * 1024):
                        out.write(chunk)
            if not verified(tmp):
                raise ValueError("Empreinte différente du manifeste NASA")
            tmp.replace(path)
        except requests.RequestException as exc:
            # A requests error may embed a temporarily signed redirect URL.
            raise RuntimeError(f"Échec du transfert NASA ({type(exc).__name__})") from None
        finally:
            tmp.unlink(missing_ok=True)
    (CACHE / f"{year}.json").write_text(json.dumps(meta), encoding="utf-8")
    with rasterio.open(path) as ds:
        print(year, concept, path.name, ds.crs, ds.res, ds.shape, ds.count, ds.nodata, flush=True)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--all-endpoints", action="store_true", help="Inventorier les produits 2018 et 2025")
    args = parser.parse_args()
    CACHE.mkdir(parents=True, exist_ok=True)
    selected = dict(SCENES)
    if args.all_endpoints:
        catalogue = ROOT / "docs/agent-history/20261125T102746Z-geologie-volumes/catalogue.json"
        for row in json.loads(catalogue.read_text(encoding="utf-8-sig"))["records"]:
            if row["acquired"].startswith(("2018", "2025")) and row["id"] not in selected.values():
                selected[row["id"]] = row["id"]
    for year, concept in selected.items():
        fetch(year, concept)
