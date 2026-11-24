"""Priority 4: second viewing geometry. Applies the frozen persistence method (protocol 1.0.0) to the admissible Sentinel-1A T045
summers (ascending, evening) separately from T154 (descending, morning), on the cells observable by both orbits, and compares the sign
of the study - matched control difference and the location of persistent cells.

Inputs: T045 files in .cache/opera-t045 (download manifest in cases/benguerir-opera-robustness/t045/), the T154 cube, the matched
controls of the published robustness run.  Output: cases/benguerir-opera-robustness/t045/  Run: python scripts/run_t045_comparison.py
"""
from __future__ import annotations

import csv
from datetime import date, datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import ListedColormap  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
import numpy as np  # noqa: E402
import rasterio  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))
import run_opera_robustness as R  # noqa: E402
from nasa_in_mining.mining import export  # noqa: E402

CASE = ROOT / "cases/benguerir-opera-robustness"
OUT = CASE / "t045"
CACHE = ROOT / ".cache/opera-t045"
BURSTS = ("T045-094696-IW2", "T045-094697-IW2")
AGREE = {0: "aucune des deux", 1: "même signe sur les deux orbites", 2: "T154 seule", 3: "T045 seule", 4: "signes opposés"}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def t045_cube(year_dates, dims, affine, cfg):
    man = json.loads((OUT / "download_manifest.json").read_text(encoding="utf-8"))
    entries = {}
    for f in man["files"]:
        p = CACHE / f["path"]
        if sha(p) != f["sha256"]:
            raise ValueError(f"hash mismatch {p.name}")
        entries[(f["date"], f["granule_id"].split("_")[3], f["layer"])] = p
    n = len(year_dates)
    stable = np.ones((2, *dims), bool)
    vals = np.full((n, 2, 2, *dims), np.nan, np.float32)
    for i, d in enumerate(year_dates):
        for j, b in enumerate(BURSTS):
            mask = R.H.read_patch(entries[d, b, "mask"], dims, affine, 32629, 30, 255)
            v = np.stack([R.H.read_patch(entries[d, b, p], dims, affine, 32629, 30, np.nan) for p in ("VV", "VH")])
            good = (mask == cfg["mask_code"]) & np.all(np.isfinite(v) & (v > 0), axis=0)
            stable[j] &= good
            vals[i, j] = np.where(good, v, np.nan)
    support = stable.any(0)
    owner = np.argmax(stable, 0)
    cube = np.full((n, 2, *dims), np.nan, np.float32)
    for j in range(2):
        use = support & (owner == j)
        cube[:, :, use] = vals[:, j][:, :, use]
    return cube, support


def matched_diff(st, m_study, m_ctrl, stratum, strata):
    pe = float((st[m_study] != 0).mean())
    num = den = 0.0
    for s_ in strata:
        cs = m_ctrl & (stratum == s_)
        ns = float((m_study & (stratum == s_)).sum())
        if cs.sum() and ns:
            num += ns * float((st[cs] != 0).mean())
            den += ns
    return pe * 100, num / den * 100


def block_ci(st, m_study, m_ctrl, stratum, sector, strata, cx, cy, B=2000, seed=20261124):
    bk = (np.floor(cy / 1000).astype(np.int64) * 100000 + np.floor(cx / 1000).astype(np.int64))
    S = {s_: i for i, s_ in enumerate(strata)}

    def counts(cells):
        idx = np.nonzero(cells)
        u, inv = np.unique(bk[idx], return_inverse=True)
        si = np.array([S[v] for v in stratum[idx]])
        n = np.zeros((len(u), len(S)))
        k = np.zeros((len(u), len(S)))
        np.add.at(n, (inv, si), 1)
        np.add.at(k, (inv, si), (st[idx] != 0).astype(float))
        return n, k
    sn, sk = counts(m_study)
    secs = [counts(m_ctrl & (sector == q)) for q in range(8) if (m_ctrl & (sector == q)).any()]
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(B):
        d = rng.integers(0, len(sn), len(sn))
        ns, ks = sn[d].sum(0), sk[d].sum(0)
        nc, kc = np.zeros(len(S)), np.zeros(len(S))
        for n, k in secs:
            e = rng.integers(0, len(n), len(n))
            nc += n[e].sum(0)
            kc += k[e].sum(0)
        w = ns / ns.sum()
        ok = nc > 0
        pc = np.sum(w[ok] / w[ok].sum() * kc[ok] / nc[ok])
        out.append((ks.sum() / ns.sum() - pc) * 100)
    return [float(v) for v in np.percentile(out, [2.5, 97.5])], len(sn)


def main() -> None:
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    proto = json.loads((CASE / "protocol.json").read_text(encoding="utf-8"))
    hist = json.loads((R.HIST / "protocol.json").read_text(encoding="utf-8"))
    features, fwd, dims, affine = R.extended_grid(hist, proto["priority_1_matched_controls"]["candidate_ring_m"][1])
    with rasterio.open(CASE / "output/rasters/controls.tif") as src:
        ctrl = src.read(1)
    with rasterio.open(CASE / "output/rasters/slope_deg.tif") as s1, rasterio.open(CASE / "output/rasters/landcover2020.tif") as s2:
        slope, lc = s1.read(1), s2.read(1)
    summary = json.loads((CASE / "output/summary.json").read_text(encoding="utf-8"))
    strata = summary["matched_strata"]
    bins = np.array(proto["priority_1_matched_controls"]["strata"]["slope_bins_deg"], float)
    sbin = np.clip(np.digitize(np.nan_to_num(slope, nan=0), bins[1:-1]), 0, len(bins) - 2)
    stratum = np.nan_to_num(lc, nan=0).astype(np.int32) * 10 + sbin
    m_study0 = ctrl == 2
    m_ctrl0 = (ctrl >= 20) & (ctrl < 28)
    sector = np.where(m_ctrl0, ctrl - 20, -1).astype(np.int16)
    yy, xx = np.mgrid[0:dims[0], 0:dims[1]]
    cx, cy = affine * (xx + 0.5, yy + 0.5)
    dates154, sup154, years154, _ = R.radar_cube(hist, dims, affine)
    sel = list(csv.DictReader(open(OUT / "selection.csv", encoding="utf-8")))
    rows, agree_rows, pairs = [], [], []
    maps = {}
    for r in sel:
        y = int(r["summer"])
        if r["admissible"] != "True":
            continue
        d045 = r["early_dates"].split("|") + r["late_dates"].split("|")
        for a, b in zip(r["early_dates"].split("|") + r["late_dates"].split("|"), r["t154_early"].split("|") + r["t154_late"].split("|")):
            pairs.append({"summer": y, "group": "début" if a in r["early_dates"] else "fin", "t045_date": a, "t154_date": b,
                          "offset_days": (date.fromisoformat(a) - date.fromisoformat(b)).days})
        cube45, sup45 = t045_cube(d045, dims, affine, hist)
        ds154, cube154 = years154[y]
        shared = sup154 & sup45
        ms, mc = m_study0 & shared, m_ctrl0 & shared
        for j, pol in enumerate(("VV", "VH")):
            st154, _ = R.persistence(cube154[:, j], 3, 2.0, sup154)
            st045, _ = R.persistence(cube45[:, j], 3, 2.0, sup45)
            res = {}
            for orb, st in (("T154", st154), ("T045", st045)):
                pe, pc = matched_diff(st, ms, mc, stratum, strata)
                ci, nb = block_ci(st, ms, mc, stratum, sector, strata, cx, cy)
                res[orb] = pe - pc
                rows.append({"summer": y, "polarization": pol, "orbit": orb, "study_pct": round(pe, 4), "matched_control_pct": round(pc, 4), "difference_pp": round(pe - pc, 4),
                             "ci95_low_pp_1km": round(ci[0], 4), "ci95_high_pp_1km": round(ci[1], 4), "study_blocks": nb,
                             "reading": "excès" if ci[0] > 0 else "déficit" if ci[1] < 0 else "non distinguable de 0", "shared_support_study_cells": int(ms.sum()),
                             "shared_support_control_cells": int(mc.sum())})
            cat = np.zeros(dims, np.int8)
            a_, b_ = st154 != 0, st045 != 0
            cat[a_ & b_ & (st154 == st045)] = 1
            cat[a_ & ~b_] = 2
            cat[~a_ & b_] = 3
            cat[a_ & b_ & (st154 != st045)] = 4
            for reg, m in (("emprise", ms), ("témoins appariés", mc)):
                cnt = {AGREE[k]: int(((cat == k) & m).sum()) for k in AGREE}
                inter, union = int((a_ & b_ & m).sum()), int(((a_ | b_) & m).sum())
                agree_rows.append({"summer": y, "polarization": pol, "region": reg, "cells": int(m.sum()), **cnt, "jaccard_persistent": round(inter / union, 4) if union else None,
                                   "sign_of_difference_T154": "+" if res.get("T154", 0) > 0 else "−", "sign_of_difference_T045": "+" if res.get("T045", 0) > 0 else "−"})
            if pol == "VV":
                maps[y] = np.where(ms | mc, cat, -1)
            export.write_geotiff(OUT / f"accord_{y}_{pol}.tif", np.where(ms | mc, cat, np.nan).astype("float32"), affine, 32629,
                                 tags={"classes": json.dumps(AGREE, ensure_ascii=False), "support": "shared T154 and T045 support, study (matched) and matched controls"})
    with open(OUT / "comparaison.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n"); w.writeheader(); w.writerows(rows)
    with open(OUT / "accord_cellules.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(agree_rows[0]), lineterminator="\n"); w.writeheader(); w.writerows(agree_rows)
    with open(OUT / "dates_appariees.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(pairs[0]), lineterminator="\n"); w.writeheader(); w.writerows(pairs)
    # agreement maps, VV, crop to the study footprint +2 km
    rows_i, cols_i = np.nonzero(m_study0)
    r0, r1 = max(rows_i.min() - 67, 0), min(rows_i.max() + 67, dims[0])
    c0, c1 = max(cols_i.min() - 67, 0), min(cols_i.max() + 67, dims[1])
    colors = ["#ffffff", "#e7eaed", "#1b7837", "#c2352b", "#2166ac", "#ffb000"]
    fig, axes = plt.subplots(1, len(maps), figsize=(3.3 * len(maps), 4.6))
    for ax, (y, m) in zip(np.atleast_1d(axes), sorted(maps.items())):
        ax.imshow(m[r0:r1, c0:c1] + 1, cmap=ListedColormap(colors), vmin=-0.5, vmax=5.5, interpolation="nearest")
        ax.contour(m_study0[r0:r1, c0:c1], levels=[0.5], colors="#202b37", linewidths=0.7)
        ax.set_title(f"Été {y} · VV", fontsize=9)
        ax.axis("off")
    fig.legend(handles=[Patch(color=colors[k + 1], label=AGREE[k]) for k in AGREE] + [Patch(color="#ffffff", ec="#999", label="hors support commun / hors comparaison")],
               loc="lower center", ncol=3, fontsize=8, frameon=False)
    fig.suptitle("Persistance à 2 dB sur deux géométries : T154 (descendante, matin) et T045 (ascendante, soir) — emprise (contour) et témoins appariés proches", fontsize=9.5)
    fig.tight_layout(rect=(0, 0.1, 1, 0.93))
    fig.savefig(OUT / "carte_accord_divergence.png", dpi=130, metadata={"Software": "matplotlib"})
    plt.close(fig)
    files = ["scripts/run_t045_comparison.py", "scripts/run_opera_robustness.py", "scripts/run_opera_history.py", "scripts/fetch_t045.py", "cases/benguerir-opera-robustness/protocol.json"]
    code = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    dirty = bool(subprocess.check_output(["git", "status", "--porcelain", "--", *files], cwd=ROOT, text=True).strip())
    outs = [p for p in sorted(OUT.iterdir()) if p.name not in ("manifest.json",) and p.is_file()]
    (OUT / "manifest.json").write_text(json.dumps({"run_id": run_id, "code_commit": code, "code_dirty": dirty, "code": [{"path": f, "sha256": sha(ROOT / f)} for f in files],
                                                    "inputs": [{"path": "cases/benguerir-opera-robustness/output/manifest.json", "sha256": sha(CASE / "output/manifest.json")}],
                                                    "outputs": [{"path": p.name, "sha256": sha(p)} for p in outs]}, indent=1), encoding="utf-8", newline="\n")
    print(json.dumps({"run_id": run_id, "rows": [(r["summer"], r["polarization"], r["orbit"], r["difference_pp"], r["reading"]) for r in rows]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
