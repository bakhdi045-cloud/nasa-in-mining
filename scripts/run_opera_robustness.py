"""Robustness of the T154 summer persistence differences at Benguerir (protocol cases/benguerir-opera-robustness/protocol.json, priority 1).

Recomputes the historical persistence (protocol 1.0.0, unchanged) on an extended 30 m grid from the same 276 verified OPERA files,
checks it against the published GeoTIFFs of run 20261119T022113123928Z, builds matched control sectors from public relief, land
cover and mining footprints (never from radar variations), compares study and matched controls per summer / polarisation /
threshold, and estimates 95 % intervals by a spatial block bootstrap that keeps the matching.

Run:  python scripts/run_opera_robustness.py [--publish]
"""
from __future__ import annotations

import argparse
from datetime import date, datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys

import numpy as np
from pyproj import Transformer
import rasterio
from rasterio.enums import Resampling
from rasterio.features import geometry_mask, rasterize
from rasterio.transform import from_origin
from rasterio.warp import reproject
from scipy import ndimage
from shapely.geometry import shape, mapping
from shapely.ops import transform, unary_union

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
import run_opera_history as H  # noqa: E402  (the historical method, reused unchanged)
from nasa_in_mining.mining import export  # noqa: E402

CASE = ROOT / "cases/benguerir-opera-robustness"
HIST = ROOT / "cases/benguerir-opera-history"
INPUTS = CASE / "inputs"
POLS = ("VV", "VH")
SECTORS = ("N", "NE", "E", "SE", "S", "SW", "W", "NW")
LC_NAMES = {10: "arbres", 20: "arbustes", 30: "prairies", 40: "cultures", 50: "bâti", 60: "sol nu / végétation clairsemée", 70: "neige",
            80: "eau permanente", 90: "zones humides", 95: "mangroves", 100: "mousses et lichens"}


def read_json(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


# ------------------------------------------------------------------------------------------------ grid and radar
def extended_grid(cfg_hist: dict, widen_m: float):
    spacing, epsg = cfg_hist["pixel_spacing_m"], cfg_hist["grid_epsg"]
    features = {f["id"]: f for f in read_json(H.ZONES)["features"]}
    fwd = Transformer.from_crs(4326, epsg, always_xy=True).transform
    study = transform(fwd, shape(features["study"]["geometry"]))
    w, s, e, n = study.bounds
    w, s, e, n = w - widen_m, s - widen_m, e + widen_m, n + widen_m
    w, s = math.floor(w / spacing) * spacing, math.floor(s / spacing) * spacing
    e, n = math.ceil(e / spacing) * spacing, math.ceil(n / spacing) * spacing
    dims = (int((n - s) // spacing), int((e - w) // spacing))
    return features, fwd, dims, from_origin(w, n, spacing, spacing)


def radar_cube(cfg: dict, dims, affine):
    """Same validity, same burst ownership as protocol 1.0.0; returns per-year values on the owner burst (only what is needed)."""
    manifest = read_json(H.DOWNLOAD)
    entries = {}
    for item in manifest["files"]:
        path = H.CACHE / item["path"]
        burst = item["granule_id"].split("_")[3]
        entries[(item["date"], burst, item["layer"])] = (path, item["sha256"])
    dates = sorted({k[0] for k in entries})
    bursts = cfg["bursts"]
    if len(dates) != 46:
        raise ValueError("expected 46 dates")
    checked = 0
    for (d, b, layer), (path, h) in entries.items():
        if sha(path) != h:
            raise ValueError(f"hash mismatch {path.name}")
        checked += 1
    epsg, pixel = cfg["grid_epsg"], cfg["pixel_spacing_m"]

    def read(d, b):
        mask = H.read_patch(entries[d, b, "mask"][0], dims, affine, epsg, pixel, 255)
        vals = np.stack([H.read_patch(entries[d, b, p][0], dims, affine, epsg, pixel, np.nan) for p in POLS])
        good = (mask == cfg["mask_code"]) & np.all(np.isfinite(vals) & (vals > 0), axis=0)
        return good, vals

    stable = np.ones((len(bursts), *dims), bool)
    for d in dates:
        for j, b in enumerate(bursts):
            good, _ = read(d, b)
            stable[j] &= good
    support = stable.any(axis=0)
    owner = np.argmax(stable, axis=0)
    years = {}
    for year in cfg["period"]:
        ds = [d for d in dates if d[:4] == str(year)]
        cube = np.full((len(ds), len(POLS), *dims), np.nan, np.float32)
        for i, d in enumerate(ds):
            for j, b in enumerate(bursts):
                good, vals = read(d, b)
                use = support & (owner == j)
                cube[i][:, use] = vals[:, use]
        years[year] = (ds, cube)
    return dates, support, years, checked


# ------------------------------------------------------------------------------------------------ covariates
def covariates(dims, affine, epsg):
    prov = read_json(INPUTS / "provenance.json")
    for k in ("dem", "worldcover"):
        if sha(ROOT / prov[k]["file"]) != prov[k]["sha256"]:
            raise ValueError(f"{k} crop differs from its provenance")
    elev = np.full(dims, np.nan, np.float32)
    with rasterio.open(ROOT / prov["dem"]["file"]) as src:
        reproject(source=rasterio.band(src, 1), destination=elev, dst_transform=affine, dst_crs=f"EPSG:{epsg}",
                  resampling=Resampling.bilinear, dst_nodata=np.nan, src_nodata=src.nodata)
    gy, gx = np.gradient(elev.astype("float64"), 30.0)
    slope = np.degrees(np.arctan(np.hypot(gx, gy))).astype("float32")
    # land cover: 10 m grid nested in the 30 m grid, nearest, then majority of the 9 pixels (ties -> smaller code)
    fine_t = from_origin(affine.c, affine.f, 10.0, 10.0)
    fine = np.zeros((dims[0] * 3, dims[1] * 3), np.uint8)
    with rasterio.open(ROOT / prov["worldcover"]["file"]) as src:
        reproject(source=rasterio.band(src, 1), destination=fine, dst_transform=fine_t, dst_crs=f"EPSG:{epsg}",
                  resampling=Resampling.nearest, dst_nodata=0, src_nodata=0)
    blocks = fine.reshape(dims[0], 3, dims[1], 3).transpose(0, 2, 1, 3).reshape(*dims, 9)
    classes = np.array(sorted(LC_NAMES))
    counts = np.stack([(blocks == c).sum(axis=-1) for c in classes], axis=-1)
    lc = np.where(counts.max(axis=-1) > 0, classes[np.argmax(counts, axis=-1)], 0).astype(np.uint8)   # argmax takes the first (smallest) on ties
    return elev, slope, lc, prov


def exclusions(features, fwd, dims, affine, lc, prov, margin_m):
    geoms = [transform(fwd, shape(features[k]["geometry"])) for k in ("study", "panels_outside", "mining_2019")]
    maus = read_json(ROOT / prov["maus"]["clip_file"])["features"]
    geoms += [transform(fwd, shape(f["geometry"])) for f in maus]
    osm_n = 0
    if prov.get("osm", {}).get("polygons_file"):
        osm = read_json(ROOT / prov["osm"]["polygons_file"])["features"]
        geoms += [transform(fwd, shape(f["geometry"])).buffer(0) for f in osm]
        osm_n = len(osm)
    mining = unary_union([g for g in geoms if g.is_valid and not g.is_empty])
    mining_buf = mining.buffer(margin_m)
    excl_mining = geometry_mask([mapping(mining_buf)], out_shape=dims, transform=affine, invert=True)
    built_water = np.isin(lc, (50, 80))
    excl_lc = ndimage.binary_dilation(built_water, iterations=3)          # 90 m on a 30 m grid (cross-shaped dilation)
    osm_excl = transform(fwd, shape(features["exclusions"]["geometry"]))
    excl_osm = geometry_mask([mapping(osm_excl)], out_shape=dims, transform=affine, invert=True)
    return excl_mining, excl_lc, excl_osm, {"mining_polygons_used": len(geoms), "osm_polygons": osm_n, "maus_polygons": len(maus),
                                              "mining_union_km2": mining.area / 1e6, "mining_buffered_km2": mining_buf.area / 1e6}


# ------------------------------------------------------------------------------------------------ main computation
def persistence(cube, n, t, support):
    early = np.median(cube[:n], axis=0)
    term = H.db_ratio(cube[-n:], early[None])
    up = np.all(term >= t, axis=0)
    down = np.all(term <= -t, axis=0)
    return np.where(support, up.astype(np.int8) - down.astype(np.int8), 0).astype(np.int8), early


def run(out: Path, run_id: str) -> dict:
    proto = read_json(CASE / "protocol.json")
    cfg = read_json(HIST / "protocol.json")
    P1 = proto["priority_1_matched_controls"]
    epsg, pixel = cfg["grid_epsg"], cfg["pixel_spacing_m"]
    features, fwd, dims, affine = extended_grid(cfg, P1["candidate_ring_m"][1])
    yy, xx = np.mgrid[0:dims[0], 0:dims[1]]
    cx, cy = affine * (xx + 0.5, yy + 0.5)
    study_poly = transform(fwd, shape(features["study"]["geometry"]))
    zones = {k: geometry_mask([mapping(transform(fwd, shape(features[k]["geometry"])))], out_shape=dims, transform=affine, invert=True)
             for k in ("study", "control", "control_screened")}
    dates, support, years, checked = radar_cube(cfg, dims, affine)
    elev, slope, lc, prov = covariates(dims, affine, epsg)
    excl_mining, excl_lc, excl_osm, excl_info = exclusions(features, fwd, dims, affine, lc, prov, P1["exclusion_margin_m"])
    dist = ndimage.distance_transform_edt(~zones["study"]) * pixel
    ring = (dist >= P1["candidate_ring_m"][0]) & (dist <= P1["candidate_ring_m"][1])
    c0 = study_poly.centroid
    bearing = (np.degrees(np.arctan2(cx - c0.x, cy - c0.y)) + 360.0) % 360.0
    sector = (((bearing + 22.5) % 360.0) // 45.0).astype(np.int8)
    slope_bins = np.array(P1["strata"]["slope_bins_deg"], float)
    sbin = np.clip(np.digitize(slope, slope_bins[1:-1]), 0, len(slope_bins) - 2).astype(np.int8)
    covar_ok = np.isfinite(slope) & (lc > 0)
    candidate = ring & support & covar_ok & ~excl_mining & ~excl_lc & ~excl_osm & ~zones["study"]
    study_cells = zones["study"] & support & covar_ok
    stratum = lc.astype(np.int32) * 10 + sbin
    # ---- matching (no radar variation used)
    rules = P1["matching"]
    st_ids = np.unique(stratum[study_cells])
    matched_strata, strata_rows = [], []
    for s_ in st_ids:
        ccount = [int((candidate & (stratum == s_) & (sector == k)).sum()) for k in range(8)]
        n_c = sum(ccount)
        ok = n_c >= 300 and sum(1 for v in ccount if v >= 30) >= 3
        n_s = int((study_cells & (stratum == s_)).sum())
        strata_rows.append({"stratum": int(s_), "land_cover": int(s_ // 10), "land_cover_name": LC_NAMES.get(int(s_ // 10), "?"),
                            "slope_bin": f"{slope_bins[s_ % 10]:g}-{slope_bins[s_ % 10 + 1]:g} deg", "study_cells": n_s,
                            "control_cells": n_c, "sectors_with_30_cells": sum(1 for v in ccount if v >= 30), "matched": ok,
                            **{f"control_{SECTORS[k]}": ccount[k] for k in range(8)}})
        if ok:
            matched_strata.append(int(s_))
    m_study = study_cells & np.isin(stratum, matched_strata)
    m_ctrl = candidate & np.isin(stratum, matched_strata)
    unmatched_km2 = float((study_cells & ~m_study).sum() * pixel ** 2 / 1e6)
    # ---- reproduction check against the published historical persistence rasters
    hist_t = HIST / "output" / "rasters"
    with rasterio.open(hist_t / "common_support.tif") as src:
        h_aff = src.transform
        h_dims = (src.height, src.width)
        h_sup = src.read(1)
    off_c, off_r = ~affine * (h_aff.c, h_aff.f)
    oc, orow = int(round(off_c)), int(round(off_r))
    if abs(off_c - oc) > 1e-6 or abs(off_r - orow) > 1e-6 or oc < 0 or orow < 0 or orow + h_dims[0] > dims[0] or oc + h_dims[1] > dims[1]:
        raise RuntimeError("the historical grid is not nested in the extended grid")
    sl = (slice(orow, orow + h_dims[0]), slice(oc, oc + h_dims[1]))
    fin = np.isfinite(h_sup)
    repro = {"historical_cells_compared": int(fin.sum()), "support_mismatch_cells": int(np.sum(((h_sup == 1) != support[sl]) & fin))}
    # ---- persistence on the extended grid
    n = cfg["endpoint_date_count"]
    thresholds = sorted({proto["radar"]["thresholds_db"]["main"], *proto["radar"]["thresholds_db"]["sensitivity"]})
    states, early_med, mismatch = {}, {}, {}
    for year, (ds, cube) in years.items():
        for j, pol in enumerate(POLS):
            for t in thresholds:
                st, early = persistence(cube[:, j], n, t, support)
                states[(year, pol, t)] = st
                if t == cfg["main_threshold_db"]:
                    early_med[(year, pol)] = early
                    with rasterio.open(hist_t / f"{year}_{pol}_persistence.tif") as src:
                        h = src.read(1)
                    sub = st[sl]
                    valid = np.isfinite(h)
                    mismatch[f"{year}_{pol}"] = int(np.sum(sub[valid] != h[valid].astype(np.int8)))
    repro["persistence_mismatch_cells"] = mismatch
    series = []
    if any(mismatch.values()) or repro["support_mismatch_cells"]:
        raise RuntimeError(f"recomputed persistence differs from the published run: {repro}")
    # ---- per-acquisition radar series (priority 3): median dB change to the early-summer median, study and matched controls
    for year, (ds, cube) in years.items():
        for j, pol in enumerate(POLS):
            early = early_med[(year, pol)]
            for i, d in enumerate(ds):
                diff = H.db_ratio(cube[i, j], early)
                row = {"date": d, "year": year, "polarization": pol, "study_median_db": float(np.median(diff[m_study])),
                       "matched_control_median_db": float(np.median(diff[m_ctrl]))}
                for k in range(8):
                    cm = m_ctrl & (sector == k)
                    row[f"sector_{SECTORS[k]}_median_db"] = float(np.median(diff[cm])) if cm.sum() >= 30 else None
                series.append(row)
    years.clear()
    # ---- blocks
    def blocks(size_m):
        bx = np.floor(cx / size_m).astype(np.int64)
        by = np.floor(cy / size_m).astype(np.int64)
        return (by - by.min()) * 100000 + (bx - bx.min())
    Q = [(y, p, t) for y in cfg["period"] for p in POLS for t in thresholds]
    S = matched_strata
    s_index = {s_: i for i, s_ in enumerate(S)}
    persist_stack = np.stack([states[q] != 0 for q in Q])   # (Q, H, W)

    def unit_counts(cells, keys):
        """cells: bool mask; keys: unit id per cell -> (units, n[u,s], k[u,s,q])"""
        idx = np.nonzero(cells)
        ukeys, inv = np.unique(keys[idx], return_inverse=True)
        si = np.array([s_index[v] for v in stratum[idx]])
        nmat = np.zeros((len(ukeys), len(S)), np.int64)
        np.add.at(nmat, (inv, si), 1)
        kmat = np.zeros((len(ukeys), len(S), len(Q)), np.int64)
        pv = persist_stack[:, idx[0], idx[1]].T.astype(np.int64)  # (cells, Q)
        np.add.at(kmat, (inv, si), pv)
        return ukeys, nmat, kmat

    def estimate(n_s, k_s, n_c, k_c):
        """study and matched-control fractions from aggregated counts (last axes: strata, Q)."""
        ne = n_s.sum(-1)
        pe = k_s.sum(-2) / ne[..., None]
        w = n_s / ne[..., None]
        with np.errstate(invalid="ignore", divide="ignore"):
            pcs = k_c / n_c[..., None]
        present = n_c > 0
        wv = np.where(present, w, 0.0)
        wsum = wv.sum(-1, keepdims=True)
        pc = np.einsum("...s,...sq->...q", wv / wsum, np.nan_to_num(pcs))
        return pe, pc, (~present & (w > 0)).sum(-1)

    rng = np.random.default_rng(20261124)
    B = 2000
    results = {}
    block_info = {}
    for size in (P1["uncertainty"]["block_size_m"]["main"], P1["uncertainty"]["block_size_m"]["sensitivity"]):
        bk = blocks(size)
        su, sn, sk = unit_counts(m_study, bk)
        sec_units = []
        for k in range(8):
            cm = m_ctrl & (sector == k)
            if cm.any():
                cu, cn, ck = unit_counts(cm, bk)
                sec_units.append((k, cn, ck))
        pe0, pc0, _ = estimate(sn.sum(0), sk.sum(0), sum(c[1].sum(0) for c in sec_units), sum(c[2].sum(0) for c in sec_units))
        reps_e, reps_c, dropped = [], [], 0
        for b in range(B):
            dr = rng.integers(0, len(su), len(su))
            ns_r, ks_r = sn[dr].sum(0), sk[dr].sum(0)
            nc_r = np.zeros(len(S), np.int64)
            kc_r = np.zeros((len(S), len(Q)), np.int64)
            for k, cn, ck in sec_units:
                dc = rng.integers(0, len(cn), len(cn))
                nc_r += cn[dc].sum(0)
                kc_r += ck[dc].sum(0)
            pe, pc, nd = estimate(ns_r, ks_r, nc_r, kc_r)
            reps_e.append(pe)
            reps_c.append(pc)
            dropped += int(nd)
        de = (np.array(reps_e) - np.array(reps_c)) * 100
        lo, hi = np.percentile(de, [2.5, 97.5], axis=0)
        results[size] = {"pe": pe0, "pc": pc0, "lo": lo, "hi": hi, "n_study_blocks": len(su), "n_control_blocks": int(sum(len(c[1]) for c in sec_units)),
                         "control_blocks_by_sector": {SECTORS[k]: len(cn) for k, cn, _ in sec_units}, "dropped_strata_events": dropped}
        block_info[size] = {k: v for k, v in results[size].items() if k not in ("pe", "pc", "lo", "hi")}
    # ---- table
    main_size = P1["uncertainty"]["block_size_m"]["main"]
    alt_size = P1["uncertainty"]["block_size_m"]["sensitivity"]
    rows = []
    for qi, (y, p, t) in enumerate(Q):
        r1, r2 = results[main_size], results[alt_size]
        d = (r1["pe"][qi] - r1["pc"][qi]) * 100
        reading = "excès" if r1["lo"][qi] > 0 else "déficit" if r1["hi"][qi] < 0 else "non distinguable de 0"
        base = {"year": y, "polarization": p, "threshold_db": t}
        rows.append({**base, "comparison": "témoins appariés", "study_pct": r1["pe"][qi] * 100, "control_pct": r1["pc"][qi] * 100, "difference_pp": d,
                     "ci95_low_pp_1km": r1["lo"][qi], "ci95_high_pp_1km": r1["hi"][qi], "ci95_low_pp_2km": r2["lo"][qi], "ci95_high_pp_2km": r2["hi"][qi],
                     "reading_1km": reading, "study_cells": int(m_study.sum()), "control_cells": int(m_ctrl.sum())})
        st = states[(y, p, t)]
        full_study = zones["study"] & support
        for key, label in (("control", "témoin historique initial"), ("control_screened", "témoin historique filtré")):
            reg = zones[key] & support
            ps, pcx = float((st[full_study] != 0).mean()), float((st[reg] != 0).mean())
            rows.append({**base, "comparison": label, "study_pct": ps * 100, "control_pct": pcx * 100, "difference_pp": (ps - pcx) * 100,
                         "ci95_low_pp_1km": None, "ci95_high_pp_1km": None, "ci95_low_pp_2km": None, "ci95_high_pp_2km": None, "reading_1km": "sans intervalle (référence historique)",
                         "study_cells": int(full_study.sum()), "control_cells": int(reg.sum())})
        ps_m = float((st[m_study] != 0).mean())
        for k in range(8):
            cm = m_ctrl & (sector == k)
            if not cm.any():
                continue
            # reweighted to the study strata present in this sector
            num = den = 0.0
            for s_ in S:
                cs = cm & (stratum == s_)
                if cs.sum() >= 30:
                    w = float((m_study & (stratum == s_)).sum())
                    num += w * float((st[cs] != 0).mean())
                    den += w
            if den:
                rows.append({**base, "comparison": f"secteur {SECTORS[k]} (repondéré)", "study_pct": ps_m * 100, "control_pct": num / den * 100,
                             "difference_pp": (ps_m - num / den) * 100, "ci95_low_pp_1km": None, "ci95_high_pp_1km": None, "ci95_low_pp_2km": None,
                             "ci95_high_pp_2km": None, "reading_1km": "secteur seul, descriptif", "study_cells": int(m_study.sum()), "control_cells": int(cm.sum())})
    # historical control rows must equal statistics.csv of the reference run
    import csv as _csv
    hist_stats = list(_csv.DictReader(open(HIST / "output" / "statistics.csv", encoding="utf-8")))
    hmap = {(int(r["year"]), r["polarization"], float(r["threshold_db"]), r["region"]): float(r["persistent_fraction"]) for r in hist_stats}
    hist_check = []
    for r in rows:
        if r["comparison"] in ("témoin historique initial", "témoin historique filtré"):
            region = "control" if "initial" in r["comparison"] else "control_screened"
            ref_c = hmap[(r["year"], r["polarization"], r["threshold_db"], region)] * 100
            ref_s = hmap[(r["year"], r["polarization"], r["threshold_db"], "study")] * 100
            hist_check.append(abs(ref_c - r["control_pct"]) < 1e-9 and abs(ref_s - r["study_pct"]) < 1e-9)
    repro["historical_statistics_rows_equal"] = f"{sum(hist_check)}/{len(hist_check)}"
    if not all(hist_check):
        raise RuntimeError("historical control rows differ from statistics.csv")
    # ---- balance diagnostics
    def lc_dist(mask, weights=None):
        vals = lc[mask]
        return {int(c): float((vals == c).mean()) for c in np.unique(vals)}
    w_ctrl = np.zeros(dims)
    for s_ in S:
        cs = m_ctrl & (stratum == s_)
        if cs.any():
            w_ctrl[cs] = (m_study & (stratum == s_)).sum() / m_study.sum() / cs.sum()
    def wmean(v, w):
        return float(np.sum(v * w) / np.sum(w))
    raw_ring = ring & support & covar_ok & ~zones["study"]
    bal = {"study_matched": {"cells": int(m_study.sum()), "slope_mean": float(slope[m_study].mean()), "slope_sd": float(slope[m_study].std()), "land_cover": lc_dist(m_study)},
           "study_all": {"cells": int(study_cells.sum()), "slope_mean": float(slope[study_cells].mean()), "land_cover": lc_dist(study_cells)},
           "ring_raw_1_10km": {"cells": int(raw_ring.sum()), "slope_mean": float(slope[raw_ring].mean()), "land_cover": lc_dist(raw_ring)},
           "historical_control_screened": {"cells": int((zones["control_screened"] & support).sum()), "slope_mean": float(slope[zones["control_screened"] & support].mean()),
                                           "land_cover": lc_dist(zones["control_screened"] & support)},
           "matched_controls_reweighted": {"cells": int(m_ctrl.sum()), "slope_mean": wmean(slope[m_ctrl], w_ctrl[m_ctrl])}}
    def smd(a_mask, b_mean, b_sd=None):
        return (float(slope[m_study].mean()) - b_mean) / float(slope[m_study].std())
    for k in ("ring_raw_1_10km", "historical_control_screened", "matched_controls_reweighted"):
        bal[k]["slope_smd_vs_matched_study"] = smd(None, bal[k]["slope_mean"])
    def tvd(a, b):
        keys = set(a) | set(b)
        return 0.5 * sum(abs(a.get(k, 0) - b.get(k, 0)) for k in keys)
    lc_w = {}
    for s_ in S:
        c = s_ // 10
        lc_w[c] = lc_w.get(c, 0) + float((m_study & (stratum == s_)).sum() / m_study.sum())
    bal["matched_controls_reweighted"]["land_cover"] = lc_w
    for k in ("ring_raw_1_10km", "historical_control_screened", "matched_controls_reweighted"):
        bal[k]["land_cover_tvd_vs_matched_study"] = tvd(bal["study_matched"]["land_cover"], bal[k]["land_cover"])
    # ---- correlogram diagnostic (retrospective): correlation of the persistence indicator at lags along rows/cols in the study, VV 2024 2 dB
    corr = {}
    ind = (states[(2024, "VV", 2.0)] != 0).astype(float)
    for lag_m in (30, 90, 150, 300, 600, 1000, 2000):
        L = int(round(lag_m / pixel))
        a, b = ind[:, :-L], ind[:, L:]
        mk = m_study[:, :-L] & m_study[:, L:]
        if mk.sum() > 100:
            corr[lag_m] = float(np.corrcoef(a[mk], b[mk])[0, 1])
    # ---- write outputs
    (out / "rasters").mkdir(parents=True)
    (out / "maps").mkdir()
    ctrl_map = np.full(dims, np.nan, np.float32)
    ctrl_map[candidate] = 10 + sector[candidate]            # candidate (not matched) 10-17
    ctrl_map[m_ctrl] = 20 + sector[m_ctrl]                  # matched control 20-27
    ctrl_map[study_cells] = 1
    ctrl_map[m_study] = 2
    export.write_geotiff(out / "rasters/controls.tif", ctrl_map, affine, epsg, tags={"classes": "1 study unmatched, 2 study matched, 10+k candidate control sector k, 20+k matched control sector k (k: N NE E SE S SW W NW)"})
    export.write_geotiff(out / "rasters/slope_deg.tif", np.where(np.isfinite(slope), slope, np.nan).astype("float32"), affine, epsg, tags={"source": "Copernicus DEM GLO-30"})
    export.write_geotiff(out / "rasters/landcover2020.tif", lc.astype("float32"), affine, epsg, tags={"source": "ESA WorldCover 2020 v100, majority to 30 m"})
    export.write_geotiff(out / "rasters/exclusions.tif", (excl_mining * 1 + excl_lc * 2 + excl_osm * 4).astype("float32"), affine, epsg,
                         tags={"bits": "1 public mining footprint + 500 m, 2 built-up/water + 90 m, 4 OSM exclusion layer"})
    export.write_csv(out / "robustness.csv", rows)
    export.write_csv(out / "strata.csv", strata_rows)
    export.write_csv(out / "radar_series.csv", series)
    summary = {"run_id": run_id, "data_nature": "real", "protocol_sha256": sha(CASE / "protocol.json"), "historical_protocol_sha256": sha(HIST / "protocol.json"),
               "reference_run": read_json(HIST / "output" / "manifest.json")["run_id"], "grid": {"dims": dims, "affine": list(affine)[:6], "epsg": epsg},
               "sources_checked": checked, "reproduction_check": repro, "exclusions": excl_info,
               "matched_strata": S, "study_cells_with_covariates": int(study_cells.sum()), "study_cells_matched": int(m_study.sum()),
               "study_unmatched_km2": unmatched_km2, "study_matched_km2": float(m_study.sum() * pixel ** 2 / 1e6), "study_support_km2": float((zones["study"] & support).sum() * pixel ** 2 / 1e6),
               "control_matched_cells": int(m_ctrl.sum()), "control_matched_km2": float(m_ctrl.sum() * pixel ** 2 / 1e6),
               "control_cells_by_sector": {SECTORS[k]: int((m_ctrl & (sector == k)).sum()) for k in range(8)},
               "blocks": {str(k): v for k, v in block_info.items()}, "balance": bal, "correlogram_vv_2024_2db": corr, "bootstrap_replicates": B,
               "dates": dates}
    export.write_json(out / "summary.json", summary)
    return {"rows": rows, "summary": summary, "dims": dims, "affine": affine, "epsg": epsg, "ctrl_map": ctrl_map, "zones": zones, "support": support,
            "states": states, "series": series, "m_study": m_study, "m_ctrl": m_ctrl, "sector": sector, "stratum": stratum, "lc": lc}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--publish", action="store_true")
    args = ap.parse_args()
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    folder = CASE / "runs" / f"{run_id}.pending"
    folder.mkdir(parents=True)
    res = run(folder, run_id)
    import render_robustness as R
    R.render(folder, res)
    outputs = [{"path": p.relative_to(folder).as_posix(), "sha256": sha(p)} for p in sorted(folder.rglob("*")) if p.is_file()]
    code = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    code_files = ["scripts/run_opera_robustness.py", "scripts/run_opera_history.py", "scripts/render_robustness.py", "src/nasa_in_mining/mining/export.py",
                  "cases/benguerir-opera-robustness/protocol.json", "cases/benguerir-opera-robustness/protocol_amendment_1.0.1.json"]
    dirty = bool(subprocess.check_output(["git", "status", "--porcelain", "--", *code_files], cwd=ROOT, text=True).strip())   # only the files this run executes
    dl = read_json(H.DOWNLOAD)
    export.write_json(folder / "manifest.json", {"run_id": run_id, "code_commit": code, "code_dirty": dirty,
                      "code": [{"path": p.relative_to(ROOT).as_posix(), "sha256": sha(p)} for p in (Path(__file__), ROOT / "scripts/run_opera_history.py", ROOT / "scripts/render_robustness.py", ROOT / "src/nasa_in_mining/mining/export.py")],
                      "protocol_sha256": sha(CASE / "protocol.json"),
                      "inputs": [{"path": H.DOWNLOAD.relative_to(ROOT).as_posix(), "sha256": sha(H.DOWNLOAD), "files_verified": len(dl["files"])},
                                 {"path": H.ZONES.relative_to(ROOT).as_posix(), "sha256": sha(H.ZONES)},
                                 {"path": (INPUTS / "provenance.json").relative_to(ROOT).as_posix(), "sha256": sha(INPUTS / "provenance.json")}] +
                                [{"path": f"cases/benguerir-opera-history/output/{x}", "sha256": sha(HIST / "output" / x)} for x in ("statistics.csv", "manifest.json")],
                      "outputs": outputs})
    final = folder.with_suffix("")
    folder.rename(final)
    if args.publish:
        published = CASE / "output"
        if published.exists():
            ap.error("a published output already exists; keep it and compare instead")
        shutil.copytree(final, published)
    print(json.dumps({"run": run_id, "outputs": len(outputs), "repro": res["summary"]["reproduction_check"], "unmatched_km2": res["summary"]["study_unmatched_km2"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
