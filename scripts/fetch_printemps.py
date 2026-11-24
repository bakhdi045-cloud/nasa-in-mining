"""Retrieve exactly the eight reserved spring passages from the frozen ASF catalogue."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
import hashlib
import json

import fetch_opera_history as fetch

ROOT = fetch.ROOT
HISTORY = ROOT / "cases/benguerir-opera-history"
CASE = ROOT / "cases/benguerir-printemps-2023"
PROTOCOL = HISTORY / "protocole-portfolio.json"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def plan():
    selection = load(HISTORY / "output/portfolio/reserve.json")
    dates = load(PROTOCOL)["réserve"]["dates_catalogue"]
    if [r["date_utc"] for r in selection] != dates or len(set(dates)) != 8:
        raise ValueError("La sélection diffère de la réserve figée")
    names = {}
    for row in selection:
        for granule, ref in zip(row["granule_ids"].split("|"), row["cmr_ids"].split("|"), strict=True):
            if not fetch.NAME.fullmatch(granule) or granule in names:
                raise ValueError(granule)
            names[granule] = (ref, row["date_utc"])
    jobs = []
    for snap in load(fetch.INVENTORY / "tables/summary.json")["inputs"]:
        raw = gzip.decompress((fetch.INVENTORY / snap["path"]).read_bytes())
        if hashlib.sha256(raw).hexdigest() != snap["sha256_uncompressed"]:
            raise ValueError("Empreinte du catalogue incorrecte")
        for item in json.loads(raw)["items"]:
            umm = item["umm"]
            name = umm["GranuleUR"]
            if name not in names:
                continue
            ref, day = names[name]
            if item["meta"]["concept-id"] != ref or umm["TemporalExtent"]["RangeDateTime"]["BeginningDateTime"][:10] != day:
                raise ValueError("Métadonnées de la réserve incohérentes")
            listed = {u["URL"] for u in umm["RelatedUrls"]}
            assets = {a["Name"]: a for a in umm["DataGranule"]["ArchiveAndDistributionInformation"]}
            for layer in fetch.LAYERS:
                filename = f"{name}_{layer}.tif"
                key = f"/OPERA_L2_RTC-S1/{name}/{filename}"
                url = "https://cumulus.asf.earthdatacloud.nasa.gov/OPERA" + key
                if url not in listed and "s3://asf-cumulus-prod-opera-products" + key not in listed:
                    raise ValueError("Asset absent du catalogue")
                asset = assets[filename]
                if asset["Checksum"]["Algorithm"] != "MD5":
                    raise ValueError("Empreinte attendue absente")
                jobs.append(dict(date=day, layer=layer, granule_id=name, cmr_id=ref, urls=[url],
                                 path=f"2023/{day}/{filename}", size_bytes=asset["SizeInBytes"],
                                 expected_md5=asset["Checksum"]["Value"].lower()))
    if len(names) != 16 or len({j["path"] for j in jobs}) != len(jobs) or len(jobs) != 48:
        raise ValueError("48 fichiers attendus")
    return sorted(jobs, key=lambda j: j["path"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", action="store_true")
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    jobs = plan()
    print(f"{len(jobs)} fichiers, {sum(j['size_bytes'] for j in jobs)} octets", flush=True)
    if args.plan:
        return
    with ThreadPoolExecutor(max_workers=6) as pool:
        files = list(pool.map(lambda j: fetch.download(j, args.offline), jobs))
    failed = [r for r in files if not r["status"].endswith("_verified")]
    if failed:
        raise RuntimeError([(r["date"], r["status"], r.get("failures", [])) for r in failed[:3]])
    fetch.verify_grids(files)
    for row in files:
        row.pop("status")
        row.pop("source", None)
    CASE.mkdir(exist_ok=True)
    (CASE / "sources.json").write_text(json.dumps(files, indent=1), encoding="utf-8", newline="\n")
    print("48 fichiers vérifiés par taille, MD5 et grille. SHA-256 consignés.")


if __name__ == "__main__":
    main()
