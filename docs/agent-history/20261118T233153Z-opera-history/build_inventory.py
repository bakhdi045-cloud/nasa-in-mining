"""Build Benguerir acquisition and season tables from saved CMR metadata only."""

import argparse
from collections import Counter, defaultdict
import csv
from datetime import date, datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

from pyproj import Transformer
from shapely.geometry import Polygon, box, shape
from shapely.ops import transform, unary_union

from fetch_metadata import BBOX, COLLECTION, UNSAFE_URL, YEARS

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ZONE_FILE = ROOT / "cases/benguerir-public-pilot/output/zones.geojson"
PILOT = ROOT / "cases/benguerir-public-pilot/output/summary.json"
REGIONS = ("study", "control", "control_screened")
LAYERS = ("VV", "VH", "mask")
ASF_HOSTS = {"cumulus.asf.earthdatacloud.nasa.gov", "datapool.asf.alaska.edu"}
PRODUCT = re.compile(r"OPERA_L2_RTC-S1_(T(\d+)-\d+-IW\d)_(\d{8}T\d{6}Z)_(\d{8}T\d{6}Z)_(S1[A-Z])_(\d+)_v(\d+\.\d+)")
PROJECT = Transformer.from_crs(4326, 32629, always_xy=True).transform
MIN_COVERAGE = 0.99
REFERENCE_DATE = "2026-03-12"
SEASON_MONTHS = {"DJF": (12, 1, 2), "MAM": (3, 4, 5), "JJA": (6, 7, 8), "SON": (9, 10, 11)}
SERIES_FIELDS = ("relative_orbit", "orbit_direction", "platform", "product_version", "sas_version",
                 "isce3_version", "s1reader_version", "pixel_spacing_m", "burst_ids")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def iso_stamp(stamp):
    return datetime.strptime(stamp, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc).isoformat().replace("+00:00", "Z")


def csv_write(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def zones():
    src = {f["id"]: shape(f["geometry"]) for f in read_json(ZONE_FILE)["features"] if f["id"] in REGIONS}
    aoi = unary_union(list(src.values()))
    if set(src) != set(REGIONS) or not box(*BBOX).covers(aoi):
        raise ValueError("Search bounds do not cover all analysis zones")
    return {name: transform(PROJECT, geom) for name, geom in src.items()}


def polygon(item):
    geo = item["SpatialExtent"]["HorizontalSpatialDomain"]["Geometry"]

    def ring(points):
        return [(p["Longitude"], p["Latitude"]) for p in points]

    polys = [Polygon(ring(p["Boundary"]["Points"]),
                     [ring(b["Points"]) for b in p.get("ExclusiveZone", {}).get("Boundaries", [])])
             for p in geo.get("GPolygons", [])]
    if not polys or any(not p.is_valid or p.is_empty for p in polys):
        raise ValueError("Missing or invalid CMR footprint")
    return transform(PROJECT, unary_union(polys))


def granule(item, year):
    meta, umm = item["meta"], item["umm"]
    name = umm["GranuleUR"]
    match = PRODUCT.fullmatch(name)
    if not match:
        raise ValueError(f"Unexpected OPERA product name: {name}")
    burst, path, acquired, generated, sensor, spacing, version = match.groups()
    attrs = {a["Name"]: a["Values"] for a in umm["AdditionalAttributes"]}
    identifiers = {i.get("IdentifierName"): i["Identifier"] for i in umm["DataGranule"]["Identifiers"]}
    platform, = [v["ShortName"] for v in umm["Platforms"]]
    orbit, = {o["OrbitNumber"] for o in umm["OrbitCalculatedSpatialDomains"]}
    time = iso_stamp(acquired)
    start = umm["TemporalExtent"]["RangeDateTime"]["BeginningDateTime"]
    if (meta["collection-concept-id"] != COLLECTION or int(time[:4]) != year
            or datetime.fromisoformat(start) != datetime.fromisoformat(time)
            or platform != "Sentinel-1" + sensor[-1] or attrs["PATH_NUMBER"] != [str(int(path))]
            or attrs["OPERA_BURST_ID"] != [burst.replace("-", "_")] or attrs["PRODUCT_VERSION"] != [version]):
        raise ValueError(f"Conflicting catalogue identifiers: {name}")
    files = {a["Name"]: a for a in umm["DataGranule"]["ArchiveAndDistributionInformation"]}
    urls = {}
    for link in umm["RelatedUrls"]:
        url = urlsplit(link["URL"])
        if (link["Type"] == "GET DATA" and url.scheme == "https"
                and url.netloc in ASF_HOSTS and not url.query and not url.fragment):
            urls[url.path.rsplit("/", 1)[-1]] = link["URL"]
    assets = {k: files.get(f"{name}_{k}.tif") for k in LAYERS}
    return {
        "date_utc": time[:10], "time_utc": time, "absolute_orbit": orbit, "relative_orbit": f"T{path}",
        "orbit_direction": attrs["ASCENDING_DESCENDING"][0], "platform": platform, "burst_id": burst,
        "product_version": version, "sas_version": identifiers.get("SASVersionId", ""),
        "isce3_version": identifiers.get("ISCE3Version", ""), "s1reader_version": identifiers.get("S1ReaderVersion", ""),
        "pixel_spacing_m": int(spacing), "generation_utc": iso_stamp(generated), "cmr_id": meta["concept-id"],
        "granule_id": name, "polarisations": "|".join(sorted(attrs["POLARIZATION"])),
        "assets_complete": all(a is not None and a["Name"] in urls for a in assets.values())
                           and {"VV", "VH"}.issubset(attrs["POLARIZATION"]),
        "advertised_bytes_vv_vh_mask": sum(a.get("SizeInBytes", 0) for a in assets.values() if a),
        **{f"{k.lower()}_url": urls.get(f"{name}_{k}.tif", "") for k in LAYERS},
        "geom": polygon(umm),
    }


def seasonal(day):
    for season, months in SEASON_MONTHS.items():
        if day.month in months:
            return day.year + (day.month == 12), season
    raise AssertionError(day)


def grouped_passes(records, regions):
    passes = defaultdict(list)
    # Keep independent series for each processing chain and platform.
    fields = ("date_utc", "absolute_orbit", *SERIES_FIELDS[:-1])
    for r in records:
        passes[tuple(r[k] for k in fields)].append(r)
    rows = []
    for key, group in sorted(passes.items()):
        distinct = defaultdict(list)
        for r in group:
            distinct[r["burst_id"]].append(r)
        chosen = [max(values, key=lambda r: (
            r["generation_utc"][:10] <= REFERENCE_DATE, r["assets_complete"], r["generation_utc"], r["cmr_id"]))
            for _, values in sorted(distinct.items())]
        start = min(r["time_utc"] for r in chosen)
        end = max(r["time_utc"] for r in chosen)
        if (datetime.fromisoformat(end) - datetime.fromisoformat(start)).total_seconds() > 120:
            raise ValueError("A pass spans more than two minutes")
        footprint = unary_union([r["geom"] for r in chosen])
        cover = {name: footprint.intersection(g).area / g.area for name, g in regions.items()}
        years, season = seasonal(date.fromisoformat(key[0]))
        assets_complete = all(r["assets_complete"] for r in chosen)
        before_cutoff = all(r["generation_utc"][:10] <= REFERENCE_DATE for r in chosen)
        versions_known = all(chosen[0][v] for v in ("sas_version", "isce3_version", "s1reader_version"))
        rows.append({
            **dict(zip(fields, key, strict=True)), "first_burst_utc": start, "last_burst_utc": end,
            "season_year": years, "season": season, "burst_count": len(chosen), "catalogue_granules_in_group": len(group),
            "burst_ids": "|".join(r["burst_id"] for r in chosen),
            **{f"coverage_{name}_pct": round(100 * v, 6) for name, v in cover.items()},
            "min99_three_zones": min(cover.values()) >= MIN_COVERAGE,
            "assets_vv_vh_mask_listed": assets_complete, "generation_by_cutoff": before_cutoff,
            "eligible_for_season_screen": min(cover.values()) >= MIN_COVERAGE and assets_complete and before_cutoff and versions_known,
            "advertised_bytes_vv_vh_mask": sum(r["advertised_bytes_vv_vh_mask"] for r in chosen),
            "granule_ids": "|".join(r["granule_id"] for r in chosen),
            "cmr_ids": "|".join(r["cmr_id"] for r in chosen),
        })
    return rows


def summarize_seasons(passes):
    season_groups = defaultdict(list)
    for row in passes:
        key = tuple(row[k] for k in (*SERIES_FIELDS, "season_year", "season"))
        season_groups[key].append(row)
    rows = []
    for key, group in sorted(season_groups.items()):
        passed = [r for r in group if r["eligible_for_season_screen"]]
        # Dates are counted once even if multiple passes occurred on one date.
        days = sorted({date.fromisoformat(r["date_utc"]) for r in passed})
        months = sorted({day.month for day in days})
        max_gap = max(((b - a).days for a, b in zip(days, days[1:])), default=None)
        span = (days[-1] - days[0]).days if days else None
        rows.append({**dict(zip((*SERIES_FIELDS, "season_year", "season"), key, strict=True)),
                     "pass_groups": len(group), "eligible_dates": len(days), "months_represented": "|".join(map(str, months)),
                     "first_eligible_date": days[0].isoformat() if days else "",
                     "last_eligible_date": days[-1].isoformat() if days else "",
                     "span_days": span, "max_gap_days": max_gap,
                     "candidate": len(days) >= 4 and len(months) == 3 and span >= 45 and max_gap <= 24,
                     "eligible_date_list": "|".join(day.isoformat() for day in days),
                     "advertised_bytes_vv_vh_mask": sum(r["advertised_bytes_vv_vh_mask"] for r in passed)})
    return rows


def build(output):
    output.mkdir(exist_ok=True, parents=True)
    records, inputs, per_year = [], [], {}
    for year in YEARS:
        path = HERE / "catalogue" / f"{year}.json.gz"
        payload = gzip.decompress(path.read_bytes())
        if UNSAFE_URL.search(payload):
            raise ValueError("Saved metadata contains a signed URL")
        snapshot = json.loads(payload)
        assert snapshot["query"]["collection_concept_id"] == COLLECTION
        assert tuple(map(float, snapshot["query"]["bounding_box"].split(","))) == BBOX
        assert snapshot["cmr_hits"] == snapshot["unique_concepts"] == len({r["meta"]["concept-id"] for r in snapshot["items"]})
        assert len(snapshot["items"]) == snapshot["cmr_hits"]
        inputs.append({"path": path.relative_to(HERE).as_posix(), "sha256_uncompressed": digest(payload),
                       "cmr_hits": snapshot["cmr_hits"], "pages": snapshot["pages"], "checked_utc": snapshot["checked_utc"]})
        parsed = [granule(item, year) for item in snapshot["items"]]
        records.extend(parsed)
        per_year[year] = {"year": year, "cmr_granules": len(parsed),
                          "calendar_dates": len({g["date_utc"] for g in parsed})}
    regions = zones()
    groups = grouped_passes(records, regions)
    seasons = summarize_seasons(groups)
    for year, row in per_year.items():
        selected = [p for p in groups if int(p["date_utc"][:4]) == year]
        eligible = [p for p in selected if p["eligible_for_season_screen"]]
        row.update(pass_groups=len(selected), eligible_pass_groups=len(eligible),
                   eligible_calendar_dates=len({p["date_utc"] for p in eligible}),
                   relative_orbits="|".join(sorted({p["relative_orbit"] for p in selected})),
                   platforms="|".join(sorted({p["platform"] for p in selected})),
                   product_versions="|".join(sorted({p["product_version"] for p in selected})),
                   sas_versions="|".join(sorted({p["sas_version"] for p in selected})))
    candidates = defaultdict(list)
    for s in seasons:
        if s["candidate"]:
            candidates[tuple(s[k] for k in (*SERIES_FIELDS, "season"))].append(s)
    comparing = sorted(
        [{"series": dict(zip((*SERIES_FIELDS, "season"), k, strict=True)),
          "seasons": [{"year": r["season_year"], "eligible_dates": r["eligible_dates"], "max_gap_days": r["max_gap_days"]}
                      for r in rows]} for k, rows in candidates.items() if len(rows) > 1],
        key=lambda x: (-len(x["seasons"]), tuple(x["series"].values())))
    full_summers = [r for r in comparing if r["series"]["season"] == "JJA"
                    and [s["year"] for s in r["seasons"]] == list(YEARS)]
    first = min(full_summers, key=lambda r: (max(s["max_gap_days"] for s in r["seasons"]),
                                            -sum(s["eligible_dates"] for s in r["seasons"])))
    primary_series = first["series"]
    primary_passes = [p for p in groups if p["eligible_for_season_screen"]
                      and all(p[field] == value for field, value in primary_series.items())
                      and p["season_year"] in YEARS]
    pilot = read_json(PILOT)
    eligible_pilot = {r["date_utc"] for r in groups if r["relative_orbit"] == pilot["radar"]["track"]
                      and r["platform"] == "Sentinel-1C" and r["eligible_for_season_screen"]
                      and r["burst_ids"] == "|".join(pilot["radar"]["bursts"])}
    if not set(pilot["dates"]).issubset(eligible_pilot):
        raise ValueError("The confirmed pilot dates are missing from the new inventory")
    grab = sorted(records, key=lambda r: (r["time_utc"], r["granule_id"], r["cmr_id"]))
    csv_write(output / "granules.csv", [{k: v for k, v in row.items() if k != "geom"} for row in grab])
    csv_write(output / "acquisitions.csv", groups)
    csv_write(output / "years.csv", list(per_year.values()))
    csv_write(output / "seasons.csv", seasons)
    csv_write(output / "priority_summers.csv", primary_passes)
    summary = {"collection": COLLECTION, "search_bbox_wgs84": BBOX, "epsg_for_area": 32629,
               "generation_cutoff_for_candidates": REFERENCE_DATE, "min_geometric_fraction_each_zone": MIN_COVERAGE,
               "season_rules": {"minimum_eligible_dates": 4, "full_three_calendar_months_represented": True,
                                "minimum_span_days": 45, "maximum_internal_gap_days": 24},
               "region_areas_km2": {k: g.area / 1e6 for k, g in regions.items()}, "inputs": inputs,
               "zone_file": ZONE_FILE.relative_to(ROOT).as_posix(), "zone_sha256": digest(ZONE_FILE.read_bytes()),
               "pilot_sha256": digest(PILOT.read_bytes()), "pilot_dates_matched": len(pilot["dates"]),
               "metadata_granules": len(records), "pass_groups": len(groups),
               "duplicate_generations_within_series": len(records) - sum(g["burst_count"] for g in groups),
               "unique_physical_passes": len({(g["platform"], g["absolute_orbit"], g["date_utc"]) for g in groups}),
               "eligible_pass_groups": sum(g["eligible_for_season_screen"] for g in groups),
               "orbit_groups": dict(sorted(Counter(g["relative_orbit"] for g in groups).items())),
               "years": list(per_year.values()), "eligible_season_combinations": comparing,
               "recommended_summer_series": first,
               "recommended_summer_passes": len(primary_passes),
               "recommended_summer_bytes_vv_vh_mask": sum(r["advertised_bytes_vv_vh_mask"] for r in primary_passes)}
    (output / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({k: v for k, v in summary.items() if k not in ("inputs", "eligible_season_combinations")}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=HERE / "tables")
    build(parser.parse_args().output)
