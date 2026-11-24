"""Priority 2: confront the T154 persistence (VV, 2 dB) with Sentinel-2 L2A before/after views (protocol 1.0.0, priority_2_sentinel2).

Rules fixed in the protocol before any image was examined: windows from the T154 dates, scene = highest clear fraction (SCL) over the
sampled units, 90 m units, 15 units per stratum and summer (seed 20261124 + year), observable if >= 80 % clear on both scenes,
automatic class from |dNDVI| and |dB11| against the 95th percentile of the observable unflagged control units of the same summer.
Plates are blind: opaque labels, radar status only in the analyst key. No visual reading is counted unless a reader is declared.

Output: cases/benguerir-opera-robustness/optique/  Run: python scripts/run_optical_check.py
"""
from __future__ import annotations

import csv
from datetime import date, datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import rasterio  # noqa: E402
from rasterio.windows import Window  # noqa: E402
import requests  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))
import run_opera_robustness as R  # noqa: E402
from nasa_in_mining.access import sentinel2 as s2acc  # noqa: E402

CASE = ROOT / "cases/benguerir-opera-robustness"
EARTH = "https://earth-search.aws.element84.com/v1/search"
STRATA = ("flagged_study", "unflagged_study", "flagged_control", "unflagged_control")
TILE_X0 = 600000.0          # western edge of MGRS 29SPR (UTM 29N easting)
UA = "nasa-in-mining research script"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def search(start: date, end: date) -> list[dict]:
    body = {"collections": ["sentinel-2-l2a"], "query": {"grid:code": {"eq": "MGRS-29SPR"}},
            "datetime": f"{start.isoformat()}T00:00:00Z/{end.isoformat()}T23:59:59Z", "limit": 100}
    r = requests.post(EARTH, json=body, headers={"User-Agent": UA}, timeout=120)
    r.raise_for_status()
    return sorted(r.json()["features"], key=lambda f: f["properties"]["datetime"])


def read_unit_windows(href: str, units: list[dict], res: float, pad_px: int, transform0) -> list[np.ndarray]:
    """One 33 x 33 window at 10 m per unit (the 90 m unit is pixels 12..20), nearest resampling for 20 m bands. One open COG."""
    from rasterio.enums import Resampling
    from rasterio.windows import from_bounds
    out = []
    with rasterio.Env(**s2acc.GDAL_ENV):
        with rasterio.open(href) as src:
            if src.crs.to_epsg() != 32629:
                raise ValueError("unexpected CRS")
            for u in units:
                w = from_bounds(u["x0"] - 120, u["y1"] - 210, u["x0"] + 210, u["y1"] + 120, src.transform)
                out.append(src.read(1, window=w, out_shape=(33, 33), boundless=True, fill_value=0, resampling=Resampling.nearest))
    return out


def stretch(pair):
    """Display only: one linear stretch per unit, 2nd-98th percentiles of both dates together (the same for before and after)."""
    v = np.concatenate([a[a > 0] for a in pair]) if any((a > 0).any() for a in pair) else np.array([0.0, 1.0])
    lo, hi = np.percentile(v, [2, 98])
    return lo, max(hi, lo + 1e-3)


def run(out: Path, run_id: str) -> dict:
    proto = json.loads((CASE / "protocol.json").read_text(encoding="utf-8"))
    hist = json.loads((R.HIST / "protocol.json").read_text(encoding="utf-8"))
    features, fwd, dims, affine = R.extended_grid(hist, proto["priority_1_matched_controls"]["candidate_ring_m"][1])
    with rasterio.open(CASE / "output/rasters/controls.tif") as src:
        ctrl = src.read(1)
        if tuple(src.transform)[:6] != tuple(affine)[:6]:
            raise ValueError("control map grid differs")
    dates, support, years, _ = R.radar_cube(hist, dims, affine)
    nb_r, nb_c = dims[0] // 3, dims[1] // 3
    region = np.full(dims, 0, np.int8)
    region[ctrl == 2] = 1
    region[(ctrl >= 20) & (ctrl < 28)] = 2
    units_all, scenes_rows, comp_rows, key_rows = [], [], [], []
    for year, (ds, cube) in years.items():
        st, _ = R.persistence(cube[:, 0], hist["endpoint_date_count"], 2.0, support)     # VV, 2 dB, protocol 1.0.0
        blk = lambda a: a[:nb_r * 3, :nb_c * 3].reshape(nb_r, 3, nb_c, 3).transpose(0, 2, 1, 3).reshape(nb_r, nb_c, 9)  # noqa: E731
        reg, s9, sup9 = blk(region), blk(st), blk(support)
        same_region = (reg == reg[..., :1]).all(-1) & (reg[..., 0] > 0)
        up, down = (s9 == 1).sum(-1), (s9 == -1).sum(-1)
        flagged = same_region & ((up >= 7) | (down >= 7))
        unflag = same_region & sup9.all(-1) & (up == 0) & (down == 0)
        rr, cc = np.mgrid[0:nb_r, 0:nb_c]
        x0 = affine.c + cc * 90.0
        y1 = affine.f - rr * 90.0
        inside = x0 >= TILE_X0 + 30
        rng = np.random.default_rng(20261124 + year)
        chosen = []
        for name in STRATA:
            r_code = 1 if name.endswith("study") else 2
            m = (flagged if name.startswith("flagged") else unflag) & (reg[..., 0] == r_code) & inside
            idx = np.argwhere(m)
            pick = idx if len(idx) <= 15 else idx[rng.choice(len(idx), 15, replace=False)]
            for i, j in sorted(map(tuple, pick)):
                direction = "hausse" if up[i, j] >= 7 else "baisse" if down[i, j] >= 7 else "aucune"
                chosen.append({"year": year, "stratum": name, "frame_size": int(len(idx)), "block_row": int(i), "block_col": int(j),
                               "x0": float(x0[i, j]), "y1": float(y1[i, j]), "radar_direction": direction})
        # windows from the T154 dates
        early, late = ds[:3], ds[-3:]
        wins = {"debut": (date.fromisoformat(early[0]) - timedelta(days=10), date.fromisoformat(early[-1])),
                "fin": (date.fromisoformat(late[0]), date.fromisoformat(late[-1]) + timedelta(days=10))}
        picked = {}
        for wname, (a, b) in wins.items():
            best = None
            for it in search(a, b):
                scl = read_unit_windows(it["assets"]["scl"]["href"], chosen, 20.0, 0, None)
                clear = float(np.mean([np.isin(w[12:21, 12:21], (4, 5, 6)).mean() for w in scl]))
                mid = a + (b - a) / 2
                dt_ = abs((date.fromisoformat(it["properties"]["datetime"][:10]) - mid).days)
                scenes_rows.append({"year": year, "window": wname, "window_start": a.isoformat(), "window_end": b.isoformat(), "item": it["id"],
                                    "datetime_utc": it["properties"]["datetime"], "tile_cloud_pct": it["properties"].get("eo:cloud_cover"),
                                    "clear_fraction_over_units": round(clear, 4), "processing_baseline": it["properties"].get("s2:processing_baseline"), "selected": False})
                if best is None or (clear, -dt_) > (best[0], -best[1]):
                    best = (clear, dt_, it)
            if best is None:
                raise RuntimeError(f"no Sentinel-2 scene for {year} {wname}")
            picked[wname] = best[2]
            for s in scenes_rows:
                if s["year"] == year and s["window"] == wname and s["item"] == best[2]["id"]:
                    s["selected"] = True
        # bands for the chosen scenes
        bands = {}
        for wname, it in picked.items():
            bands[wname] = {b: read_unit_windows(it["assets"][a]["href"], chosen, res, pad, None)
                            for a, b, res, pad in (("blue", "B02", 10.0, 12), ("green", "B03", 10.0, 12), ("red", "B04", 10.0, 12), ("nir", "B08", 10.0, 12),
                                                   ("swir16", "B11", 20.0, 0), ("scl", "SCL20", 20.0, 0))}
        for k, u in enumerate(chosen):
            obs, med = {}, {}
            for wname in ("debut", "fin"):
                b = bands[wname]
                core = lambda a: a[12:21, 12:21].astype("float64")  # noqa: E731
                s10 = core(b["SCL20"][k])
                red, nir = core(b["B04"][k]) / 10000.0, core(b["B08"][k]) / 10000.0
                clear10 = np.isin(s10, (4, 5, 6)) & (red > 0) & (nir > 0)
                obs[wname] = clear10
                with np.errstate(invalid="ignore", divide="ignore"):
                    ndvi = (nir - red) / (nir + red)
                b11 = core(b["B11"][k]) / 10000.0
                clear20 = np.isin(s10, (4, 5, 6)) & (b11 > 0)
                med[wname] = (float(np.median(ndvi[clear10])) if clear10.any() else None, float(np.median(b11[clear20])) if clear20.any() else None)
            joint = float((obs["debut"] & obs["fin"]).mean())
            u.update({"clear_both_fraction": round(joint, 3), "observable": joint >= 0.8,
                      "ndvi_debut": med["debut"][0], "ndvi_fin": med["fin"][0], "b11_debut": med["debut"][1], "b11_fin": med["fin"][1]})
            u["d_ndvi"] = None if None in (u["ndvi_debut"], u["ndvi_fin"]) else u["ndvi_fin"] - u["ndvi_debut"]
            u["d_b11"] = None if None in (u["b11_debut"], u["b11_fin"]) else u["b11_fin"] - u["b11_debut"]
        ref = [u for u in chosen if u["stratum"] == "unflagged_control" and u["observable"]]
        t_ndvi = float(np.percentile([abs(u["d_ndvi"]) for u in ref], 95)) if len(ref) >= 5 else None
        t_b11 = float(np.percentile([abs(u["d_b11"]) for u in ref], 95)) if len(ref) >= 5 else None
        for u in chosen:
            if not u["observable"]:
                u["optical_class"] = "observation insuffisante"
            elif t_ndvi is None:
                u["optical_class"] = "observation insuffisante (seuil non calculable)"
            else:
                u["optical_class"] = "changement visible (automatique)" if (abs(u["d_ndvi"]) > t_ndvi or abs(u["d_b11"]) > t_b11) else "aucun changement discernable (automatique)"
            u.update({"threshold_abs_d_ndvi": t_ndvi, "threshold_abs_d_b11": t_b11, "scene_debut": picked["debut"]["id"], "scene_fin": picked["fin"]["id"],
                      "scene_debut_utc": picked["debut"]["properties"]["datetime"], "scene_fin_utc": picked["fin"]["properties"]["datetime"]})
            u["unit_label"] = "O-" + hashlib.sha256(f"{run_id}|{year}|{u['block_row']}|{u['block_col']}".encode()).hexdigest()[:6]
        # blind plates: random order, opaque labels, no radar information
        order = rng.permutation(len(chosen))
        plates_dir = out / "planches"
        plates_dir.mkdir(exist_ok=True)
        for p0 in range(0, len(order), 30):
            ids = order[p0:p0 + 30]
            fig, axes = plt.subplots(6, 10, figsize=(15, 9.6))
            for ax in axes.flat:
                ax.axis("off")
            for n, k in enumerate(ids):
                u = chosen[k]
                pair = [np.dstack([bands[w][c][k] for c in ("B04", "B03", "B02")]).astype("float64") / 10000.0 for w in ("debut", "fin")]
                lo, hi = stretch(pair)
                for side, wname in enumerate(("debut", "fin")):
                    rgb = np.clip((pair[side] - lo) / (hi - lo), 0, 1)
                    ax = axes.flat[n * 2 + side]
                    ax.imshow(rgb, interpolation="nearest")
                    ax.add_patch(plt.Rectangle((11.5, 11.5), 9, 9, fill=False, ec="#ffd400", lw=1.2))
                    ax.set_title(f"{u['unit_label']} · {'avant' if side == 0 else 'après'}", fontsize=7)
            fig.suptitle(f"Été {year} · Sentinel‑2 L2A, couleurs naturelles étirées par unité (même étirement avant/après), 10 m · avant {picked['debut']['properties']['datetime'][:10]}, après {picked['fin']['properties']['datetime'][:10]}"
                         " · carré jaune = unité de 90 m · statut radar masqué", fontsize=10)
            fig.tight_layout(rect=(0, 0, 1, 0.96))
            fig.savefig(plates_dir / f"planche_{year}_{p0 // 30 + 1}.png", dpi=110, metadata={"Software": "matplotlib"})
            plt.close(fig)
        np.savez_compressed(plates_dir / f"vignettes_{year}.npz", labels=np.array([u["unit_label"] for u in chosen]),
                            **{f"{w}_{b}": np.stack(bands[w][b]) for w in ("debut", "fin") for b in ("B02", "B03", "B04", "B08", "B11", "SCL20")})
        units_all += chosen
    # tables
    opt = out / "analyste"
    opt.mkdir(exist_ok=True)
    keys = ["year", "unit_label", "stratum", "radar_direction", "frame_size", "block_row", "block_col", "x0", "y1", "scene_debut", "scene_debut_utc", "scene_fin", "scene_fin_utc",
            "clear_both_fraction", "observable", "ndvi_debut", "ndvi_fin", "d_ndvi", "b11_debut", "b11_fin", "d_b11", "threshold_abs_d_ndvi", "threshold_abs_d_b11", "optical_class"]
    with open(opt / "unites_et_statut_radar.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys, lineterminator="\n", extrasaction="ignore")
        w.writeheader(); w.writerows(units_all)
    with open(out / "scenes.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(scenes_rows[0]), lineterminator="\n")
        w.writeheader(); w.writerows(scenes_rows)
    agree = []
    for year in sorted({u["year"] for u in units_all}) + ["toutes"]:
        for reg_name in ("study", "control"):
            sel = [u for u in units_all if (year == "toutes" or u["year"] == year) and u["stratum"].endswith(reg_name)]
            f_ = [u for u in sel if u["stratum"].startswith("flagged")]
            n_ = [u for u in sel if u["stratum"].startswith("unflagged")]
            ch = lambda L: sum(1 for u in L if u["optical_class"].startswith("changement"))  # noqa: E731
            no = lambda L: sum(1 for u in L if u["optical_class"].startswith("aucun"))  # noqa: E731
            ins = lambda L: sum(1 for u in L if u["optical_class"].startswith("observation"))  # noqa: E731
            agree.append({"year": year, "region": "emprise" if reg_name == "study" else "témoins appariés",
                          "flagged_units": len(f_), "flagged_optical_change": ch(f_), "flagged_no_change": no(f_), "flagged_unobservable": ins(f_),
                          "unflagged_units": len(n_), "unflagged_optical_change": ch(n_), "unflagged_no_change": no(n_), "unflagged_unobservable": ins(n_),
                          "agreements": ch(f_) + no(n_), "disagreements": no(f_) + ch(n_), "unobservable": ins(f_) + ins(n_)})
    with open(out / "accord_radar_optique.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(agree[0]), lineterminator="\n")
        w.writeheader(); w.writerows(agree)
    (out / "LECTURE.md").write_text(
        "# Planches Sentinel‑2 avant/après\n\nLes planches `planches/` montrent des unités de 90 m (carré jaune) au début et à la fin de chaque été, sous un identifiant opaque. "
        "Le statut radar est masqué ; la clé est dans `analyste/` et ne doit pas être consultée avant une lecture.\n\n"
        "**Aucune lecture visuelle n'a été réalisée pour ce calcul : aucun lecteur n'est déclaré.** Seules les comparaisons automatiques (NDVI et réflectance SWIR B11) sont chiffrées "
        "dans `accord_radar_optique.csv`. Une lecture future doit indiquer qui l'a réalisée et son indépendance vis‑à‑vis du radar.\n", encoding="utf-8", newline="\n")
    tot = next(a for a in agree if a["year"] == "toutes" and a["region"] == "emprise")
    totc = next(a for a in agree if a["year"] == "toutes" and a["region"] == "témoins appariés")
    summary = {"run_id": run_id, "units": len(units_all), "observable": sum(1 for u in units_all if u["observable"]), "visual_reader": None,
               "study_totals": tot, "control_totals": totc, "scenes_selected": [s for s in scenes_rows if s["selected"]]}
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1, default=str), encoding="utf-8", newline="\n")
    return summary


def main() -> None:
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    out = CASE / "runs" / f"optique_{run_id}"
    out.mkdir(parents=True)
    summary = run(out, run_id)
    files = ["scripts/run_optical_check.py", "scripts/run_opera_robustness.py", "scripts/run_opera_history.py", "cases/benguerir-opera-robustness/protocol.json"]
    code = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    dirty = bool(subprocess.check_output(["git", "status", "--porcelain", "--", *files], cwd=ROOT, text=True).strip())
    (out / "manifest.json").write_text(json.dumps({"run_id": run_id, "code_commit": code, "code_dirty": dirty, "code": [{"path": f, "sha256": sha(ROOT / f)} for f in files],
                                                    "inputs": [{"path": "cases/benguerir-opera-robustness/output/rasters/controls.tif", "sha256": sha(CASE / "output/rasters/controls.tif")},
                                                               {"path": "docs/agent-history/20261119T011856Z-opera-download/download_manifest.json", "sha256": sha(R.H.DOWNLOAD)}],
                                                    "outputs": [{"path": p.relative_to(out).as_posix(), "sha256": sha(p)} for p in sorted(out.rglob("*")) if p.is_file() and p.name != "manifest.json"]},
                                                   indent=1), encoding="utf-8", newline="\n")
    target = CASE / "optique"
    if not target.exists():
        shutil.copytree(out, target)
    print(json.dumps({k: summary[k] for k in ("run_id", "units", "observable", "study_totals", "control_totals")}, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
