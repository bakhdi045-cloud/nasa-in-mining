"""Reference lots, eligibility table, blind annotator package and (when a person has filled it) the evaluation.

Two separate folders are written under `annotation/`:
- `annotator/` (and `annotator_package.zip`): optical chips with dates, a neutral marker on the 60 m unit, opaque
  unit ids in an order independent of the strata, instructions and the form. Nothing in it names a stratum, a window, an
  orbit, a lot or a radar quantity. It must not be sent to anybody without the project owner's instruction.
- `analyst/`: the mapping from opaque ids to windows, strata, probabilities, groups and lots, and the eligibility table.

The packet of run 20261116T131850Z leaked the stratum in every identifier (188 of 188): it is superseded and unfit for a
blind review; annotations made on it must not be used as blind.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path
import zipfile

import numpy as np
from pyproj import Transformer
from scipy import ndimage

from ..mining import export
from ..mining.contract import Export
from . import references as refs
from .contract import ReferenceLot, ReferenceState

LEAK_TOKENS = ("flagged", "unflagged", "stratum", "study", "control", "not_observable", "GCOV", "delta", "ascending", "descending",
               "strict", "exploratory", "reserve", "development", "GUNW", "quantile", "sigma", "inclusion", "probability", "lot")
CHIP_CELLS = 21          # 21 x 21 analysis cells of context (420 m), unit in the centre
SCALE = 8


def _chip(stack: np.ndarray, r0: int, c0: int, k: int, date_label: str, path: Path) -> None:
    """True-colour crop of the 20 m analysis grid with a neutral marker on the unit, a 100 m scale bar and the date."""
    from PIL import Image, ImageDraw
    h = CHIP_CELLS // 2
    rr0, cc0 = r0 + k // 2 - h, c0 + k // 2 - h
    rgb = np.full((CHIP_CELLS, CHIP_CELLS, 3), 0.0, dtype="float32")
    sub = stack[[2, 1, 0]]
    r_lo, c_lo = max(rr0, 0), max(cc0, 0)
    r_hi, c_hi = min(rr0 + CHIP_CELLS, sub.shape[1]), min(cc0 + CHIP_CELLS, sub.shape[2])
    patch = np.moveaxis(sub[:, r_lo:r_hi, c_lo:c_hi], 0, -1)
    rgb[r_lo - rr0:r_hi - rr0, c_lo - cc0:c_hi - cc0] = patch
    img8 = (np.clip((np.nan_to_num(rgb) - 0.03) / 0.47, 0, 1) * 255).astype("uint8")
    im = Image.fromarray(img8, "RGB").resize((CHIP_CELLS * SCALE, CHIP_CELLS * SCALE), Image.NEAREST)
    d = ImageDraw.Draw(im)
    u0 = (CHIP_CELLS // 2 - k // 2) * SCALE
    u1 = u0 + k * SCALE
    d.rectangle([u0 - 1, u0 - 1, u1, u1], outline=(255, 255, 255), width=1)
    d.rectangle([u0 - 3, u0 - 3, u1 + 2, u1 + 2], outline=(0, 0, 0), width=1)
    y = CHIP_CELLS * SCALE - 8
    d.rectangle([4, y - 1, 4 + 5 * SCALE, y + 3], fill=(255, 255, 255), outline=(0, 0, 0))
    d.text((4, y - 12), "100 m", fill=(255, 255, 255))
    d.rectangle([2, 2, 2 + 8 * len(date_label) + 6, 14], fill=(0, 0, 0))
    d.text((5, 3), date_label, fill=(255, 255, 255))
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path, optimize=True)


def _zip(folder: Path, target: Path) -> None:
    """Deterministic archive (sorted entries, fixed timestamps): the same package always has the same hash."""
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(p for p in folder.rglob("*") if p.is_file()):
            info = zipfile.ZipInfo(str(f.relative_to(folder.parent)).replace("\\", "/"), date_time=(2026, 11, 16, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, f.read_bytes())


def leak_report(annotator_dir: Path) -> list[str]:
    """Names and contents of the annotator files that carry a stratum, window, lot, orbit or radar word."""
    bad = []
    for f in sorted(p for p in annotator_dir.rglob("*") if p.is_file()):
        rel = str(f.relative_to(annotator_dir)).replace("\\", "/")
        texts = [rel]
        if f.suffix in (".geojson", ".csv", ".json"):
            texts.append(f.read_text(encoding="utf-8"))
        for t in texts:
            low = t.lower()
            for tok in LEAK_TOKENS:
                if tok.lower() in low:
                    bad.append(f"{rel}: contains '{tok}'")
                    break
    return bad


def build(case_dir: Path, cfg: dict, W: dict, opt_extra: dict, opt_comps: dict, Z: dict, calib: np.ndarray, grid: dict, epsg: int,
          out_dir: Path, log, dev_wids: set[str]):
    exports: list[Export] = []
    k = refs.UNIT_CELLS
    margin = int(cfg.get("reference_margin_cells", 1))
    ctrl_eval = Z["control"] & ~calib
    ctrl_elig = ndimage.binary_erosion(ctrl_eval, iterations=margin) if margin else ctrl_eval
    tr = grid["transform"]

    # ---- candidate windows: radar flags (primary reference) and an optical pair, strict preferred
    cand, elig_rows, pair_of = {}, [], {}
    for wid, rec in W.items():
        p = rec["pols"].get("HH")
        row = {"window_id": wid, "direction": rec["x"].direction, "radar_before": rec["x"].date, "radar_after": rec["y"].date,
               "span_days": rec["span"], "development_window": wid in dev_wids}
        if not p or p.get("res") is None:
            row.update(status="excluded", reason="no radar flags: " + (p["baseline"].reason if p and p.get("baseline") and p["baseline"].reason
                                                                       else "window not computed"))
            elig_rows.append(row)
            continue
        mode = "strict" if f"{wid}|strict" in opt_extra else "exploratory" if f"{wid}|exploratory" in opt_extra else None
        if mode is None:
            row.update(status="excluded", reason="no usable optical pair within 8 days of the radar acquisitions")
            elig_rows.append(row)
            continue
        ex_ = opt_extra[f"{wid}|{mode}"]
        comp = next(c for c in opt_comps[wid] if c.mode == mode)
        pair_of[wid] = (ex_["before"]["item_id"], ex_["after"]["item_id"])
        cand[wid] = (mode, ex_, comp, row)
    group_of = refs.dependence_groups(pair_of)
    dev_groups = {group_of[w] for w in cand if w in dev_wids}

    # ---- frame per window (eligible blocks) and candidates for the draw
    candidates = []
    for wid, (mode, ex_, comp, row) in cand.items():
        rec, p = W[wid], W[wid]["pols"]["HH"]
        clear = ex_["before"]["clear"] & ex_["after"]["clear"]
        res = p["res"]
        fr, counters = refs.frame(res["flagged"] & clear, res["valid"] & clear, Z["study"], ctrl_elig)
        # control blocks wholly in the control zone but excluded because they touch calibration cells or the margin
        all_ctrl, _ = refs.frame(res["flagged"] & clear, res["valid"] & clear, Z["study"], Z["control"])
        n_ctrl_all = sum(len(all_ctrl[s]) for s in ("flagged_control", "unflagged_control"))
        n_ctrl_ok = sum(len(fr[s]) for s in ("flagged_control", "unflagged_control"))
        g = group_of[wid]
        role = "development" if (wid in dev_wids or g in dev_groups) else "reserve"
        lot = f"{mode}_{role}"
        offset = max(comp.gap_days_before or 0.0, comp.gap_days_after or 0.0)
        row.update(status="included", reason=("shares optical scenes with a development window" if role == "development" and wid not in dev_wids
                                              else "development window" if wid in dev_wids else "reserve candidate"),
                   lot=lot, optical_mode=mode, optical_before=ex_["before"]["datetime"][:10], optical_after=ex_["after"]["datetime"][:10],
                   gap_before_days=comp.gap_days_before, gap_after_days=comp.gap_days_after, optical_offset_days=offset, group=g,
                   joint_observable_fraction=comp.joint_observable_fraction.value, shares_scenes_with_development=g in dev_groups,
                   control_blocks_excluded_calibration_or_margin=int(n_ctrl_all - n_ctrl_ok),
                   **{f"eligible_{s}": int(len(fr[s])) for s in refs.STRATA}, **counters)
        elig_rows.append(row)
        for s in refs.STRATA:
            for r, c in fr[s]:
                candidates.append({"lot": lot, "mode": mode, "role": role, "window_id": wid, "group": g, "stratum": s,
                                   "block_row": int(r), "block_col": int(c)})

    units, cells = refs.draw(candidates, cfg["reference_per_stratum"], cfg["sampling_seed"])
    pub = refs.opaque_ids(units, cfg["sampling_seed"])
    sampled_by_window: dict[str, int] = {}
    for u in pub:
        sampled_by_window[u["window_id"]] = sampled_by_window.get(u["window_id"], 0) + 1
    for row in elig_rows:
        row["units_sampled"] = sampled_by_window.get(row["window_id"], 0)

    # ---- files: annotator package and analyst folder
    ann_dir, ana_dir = out_dir / "annotation" / "annotator", out_dir / "annotation" / "analyst"
    to_ll = Transformer.from_crs(epsg, 4326, always_xy=True).transform
    feats, form, analyst_rows = [], [], []
    for u in pub:
        mode, ex_, comp, _ = cand[u["window_id"]]
        r0, c0 = u["block_row"] * k, u["block_col"] * k
        x0, y0 = tr.c + c0 * tr.a, tr.f + r0 * tr.e
        x1, y1 = x0 + k * tr.a, y0 + k * tr.e
        ring = [[round(v, 6) for v in to_ll(x, y)] for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0))]
        d1, d2 = ex_["before"]["datetime"][:10], ex_["after"]["datetime"][:10]
        pid = u["public_id"]
        _chip(ex_["x0"], r0, c0, k, f"1 - {d1}", ann_dir / "chips" / f"{pid}_1.png")
        _chip(ex_["x1"], r0, c0, k, f"2 - {d2}", ann_dir / "chips" / f"{pid}_2.png")
        lon, lat = to_ll((x0 + x1) / 2, (y0 + y1) / 2)
        feats.append({"type": "Feature", "id": pid, "geometry": {"type": "Polygon", "coordinates": [ring]},
                      "properties": {"unit_id": pid, "date_1": d1, "date_2": d2, "chip_1": f"chips/{pid}_1.png", "chip_2": f"chips/{pid}_2.png",
                                     "lon": round(lon, 6), "lat": round(lat, 6)}})
        form.append({"unit_id": pid, "label": "", "source": "", "annotator": "", "blind_to_radar": "", "annotated_utc": "", "notes": ""})
        analyst_rows.append({k_: v for k_, v in u.items()} | {"optical_before": d1, "optical_after": d2, "lon": round(lon, 6), "lat": round(lat, 6)})
    export.write_json(ann_dir / "units.geojson", {"type": "FeatureCollection", "features": feats})
    export.write_csv(ann_dir / "annotation_form.csv", form)
    export.write_json(ann_dir / "annotation_meta_template.json", {
        "reference_id": None, "reviewer": None, "reviewer_independent": None, "annotators": [], "blind_attestation": None, "method": None,
        "rights": None, "source": None, "date_start": None, "date_end": None,
        "note": "booleans must be JSON true/false (not strings); the reviewer must be independent of the project team"})
    (ann_dir / "INSTRUCTIONS.md").write_text(
        "# Consignes d'annotation\n\n"
        "Pour chaque unité de `units.geojson` (carré de 60 m x 60 m, repéré par le cadre blanc/noir au centre des deux images), comparer "
        "l'image 1 et l'image 2 (Sentinel-2 en vraies couleurs, dates indiquées dans l'image) et dire s'il y a un **changement de surface visible** "
        "entre ces deux dates à l'intérieur du cadre.\n\n"
        "- Les images sont sur une grille de 20 m (une pile Sentinel-2 locale rééchantillonnée ; le pas natif est de 10 m) agrandie 8 fois ; "
        "la barre blanche mesure 100 m. L'intervalle entre les deux dates est plus long que n'importe quelle fenêtre d'un produit radar : "
        "répondre pour l'intervalle montré, pas pour une période supposée.\n"
        "- `label` : `change_visible`, `no_change_visible` ou `indeterminate` (nuage, ombre, résolution insuffisante). Ne jamais deviner.\n"
        "- `source` : `human` si vous annotez vous-même (toute proposition automatique ou d'un agent doit porter `agent` ou `automated` : elle sera comptée à part).\n"
        "- `blind_to_radar` : `true` seulement si vous n'avez consulté aucun produit radar ni aucune carte de résultats de ce projet ; sinon `false`.\n"
        "- `annotator` : votre nom (déclaré dans `annotation_meta.json`) ; `annotated_utc` : date ISO.\n"
        "- Compléter `annotation_meta_template.json` en `annotation_meta.json` (booléens JSON `true`/`false`, pas des chaînes).\n"
        "- Ne pas chercher à deviner pourquoi une unité figure dans la liste ; l'ordre est aléatoire.\n\n"
        "Ce dossier ne doit être transmis à personne sans l'accord du porteur du projet.\n", encoding="utf-8", newline="\n")
    leaks = leak_report(ann_dir)
    if leaks:
        raise RuntimeError(f"the annotator package leaks study information: {leaks[:5]}")
    _zip(ann_dir, out_dir / "annotation" / "annotator_package.zip")
    export.write_json(ana_dir / "sampling_frame.json", {
        "seed": cfg["sampling_seed"], "per_stratum_target": cfg["reference_per_stratum"], "unit_cells": k, "unit_size_m": k * abs(tr.a),
        "control_margin_cells": margin, "cells": cells, "n_units": len(pub), "units": analyst_rows,
        "note": "analyst file with strata, probabilities, groups and the keyed-hash mapping of opaque ids: never give it to annotators"})
    export.write_csv(ana_dir / "units_analyst.csv", [{kk: vv for kk, vv in r.items()} for r in analyst_rows])
    export.write_json(ana_dir / "eligibility.json", elig_rows)
    export.write_csv(ana_dir / "eligibility.csv", elig_rows)
    (out_dir / "annotation" / "README.md").write_text(
        "# Dossier d'annotation\n\n- `annotator/` et `annotator_package.zip` : paquet en aveugle (identifiants opaques, images datées, consignes, formulaire).\n"
        "- `analyst/` : plan d'échantillonnage, correspondance des identifiants, table d'éligibilité. **Ne pas transmettre.**\n\n"
        "Le paquet de l'exécution 20261116T131850Z révélait la strate dans chaque identifiant : il est déclaré impropre à une revue en aveugle.\n",
        encoding="utf-8", newline="\n")
    for path, fmt, key in (("annotator/units.geojson", "geojson", "reference_units"), ("annotator/annotation_form.csv", "csv", "reference_template"),
                           ("annotator/INSTRUCTIONS.md", "markdown", "reference_readme"), ("annotator_package.zip", "json", "reference_package"),
                           ("analyst/sampling_frame.json", "json", "reference_sampling"), ("analyst/eligibility.csv", "csv", "reference_eligibility"),
                           ("README.md", "markdown", "reference_dossier")):
        f = out_dir / "annotation" / path
        exports.append(Export(id=key, format="zip" if path.endswith(".zip") else fmt, path=f"annotation/{path}",
                              description_key=f"export.{key}", sha256=export.sha256(f)))

    # ---- lots, annotations and evaluation
    ann_in = case_dir / cfg["annotation_dir"]
    annotations, errors, meta = [], [], None
    raw_n = 0
    if (ann_in / "annotations.csv").exists() or (ann_in / "annotation_meta.json").exists():
        if not ((ann_in / "annotations.csv").exists() and (ann_in / "annotation_meta.json").exists()):
            errors.append("annotations.csv and annotation_meta.json must both be provided")
        else:
            meta = json.loads(log(ann_in / "annotation_meta.json", role="annotation_meta").read_text(encoding="utf-8"))
            errors += refs.validate_meta(meta)
            with open(log(ann_in / "annotations.csv", role="annotations"), encoding="utf-8", newline="") as fh:
                rows = [r for r in csv.DictReader(fh)]
            missing_cols = [c for c in refs.ANNOTATION_COLUMNS[:6] if rows and c not in rows[0]]
            if missing_cols:
                errors.append(f"annotations.csv: missing columns {missing_cols}")
            else:
                rows = [r for r in rows if (r.get("label") or "").strip()]
                raw_n = len(rows)
                annotations, perr = refs.parse_annotations(rows, {u["public_id"] for u in pub},
                                                          meta.get("annotators") if isinstance(meta.get("annotators"), list) else None)
                errors += perr
    lots, effective, any_eval, total_ann = [], [], False, 0
    for lot_id in sorted({u["lot"] for u in pub} | {r["lot"] for r in elig_rows if r.get("lot")}):
        lu = [u for u in pub if u["lot"] == lot_id]
        lrows = [r for r in elig_rows if r.get("lot") == lot_id]
        mode, role = lot_id.split("_")
        ids = {u["public_id"] for u in lu}
        la = [a for a in annotations if a["unit_id"] in ids]
        total_ann += len(la)
        can = mode == "strict" and role == "reserve"
        by_s = {s: sum(1 for u in lu if u["stratum"] == s) for s in refs.STRATA}
        fsz = {s: sum(c["frame_size"] for c in cells if c["lot"] == lot_id and c["stratum"] == s) for s in refs.STRATA}
        ev, missing, status = None, [], "awaiting_annotations"
        if errors:
            status, missing = "invalid_input", errors[:8]
        elif la and meta is not None:
            ev = refs.evaluate(lu, la, seed=cfg["sampling_seed"])
            missing = ev.get("missing", [])
            status = "evaluated" if ev["status"] == "evaluated" else "annotated_insufficient"
            if status == "evaluated" and can:
                ref = refs.to_reference_evidence(ev, meta, lu, "visible_surface_change_at_flagged_cells", "annotation/annotator/units.geojson")
                if ref is not None and ref.effective():
                    effective.append(ref)
                    any_eval = True
                else:
                    status, missing = "annotated_insufficient", (ref.missing() if ref else ["reference"])
            elif status == "evaluated":
                missing = ["lot cannot support a validation (" + ("development role" if role == "development" else "exploratory optical mode") + ")"]
        else:
            if not lu:
                missing = ["no eligible unit in this lot"]
            if can and len({u["group"] for u in lu}) < refs.MIN_REFERENCE_GROUPS:
                missing = missing + [f"independent_groups>={refs.MIN_REFERENCE_GROUPS} (frame holds {len({u['group'] for u in lu})})"]
            missing = missing or ["annotations_filled_by_an_independent_person"]
        lots.append(ReferenceLot(
            lot_id=lot_id, mode=mode, role=role, can_support_validation=can, n_windows=len({r["window_id"] for r in lrows}),
            n_groups=len({r["group"] for r in lrows}), n_sites=len({(u["block_row"], u["block_col"]) for u in lu}), n_units_sampled=by_s,
            frame_sizes=fsz, optical_offset_days={"max": max((r["optical_offset_days"] for r in lrows), default=None)}, status=status,
            n_annotated=len(la), evaluation=None if ev is None else {kk: vv for kk, vv in ev.items() if kk in
                                                                    ("status", "metrics", "intervals", "n_groups", "ignored", "indeterminate_rate", "scope",
                                                                     "n_flagged_determinate", "n_unflagged_determinate", "n_indeterminate", "n_annotated_counted")},
            missing=missing))
    if not any(l.can_support_validation for l in lots):
        lots.append(ReferenceLot(lot_id="strict_reserve", mode="strict", role="reserve", can_support_validation=True, n_windows=0, n_groups=0,
                                 n_sites=0, n_units_sampled={s: 0 for s in refs.STRATA}, frame_sizes={s: 0 for s in refs.STRATA},
                                 optical_offset_days={"max": None}, status="awaiting_annotations", n_annotated=0, evaluation=None,
                                 missing=["no strict optical pair outside the development windows and their shared scenes",
                                          f"independent_groups>={refs.MIN_REFERENCE_GROUPS} (frame holds 0)"]))
    overall = "evaluated" if any_eval else ("annotated_insufficient" if (total_ann or errors) else "awaiting_annotations")
    val_lot = next(l for l in lots if l.can_support_validation)
    state = ReferenceState(
        status=overall,
        unit_definition=f"{k} x {k} analysis cells ({k * abs(tr.a):g} m), homogeneous, eligible, seeded draw per (lot, dependence group, stratum)",
        sampling_file="annotation/analyst/sampling_frame.json", annotation_template="annotation/annotator/annotation_form.csv",
        n_units_sampled={s: sum(l.n_units_sampled.get(s, 0) for l in lots) for s in refs.STRATA}, n_annotated=total_ann,
        n_indeterminate=0, evaluation=None, missing=(errors[:8] if errors else val_lot.missing if overall != "evaluated" else []), lots=lots,
        eligibility_file="annotation/analyst/eligibility.csv", annotator_package="annotation/annotator_package.zip",
        previous_packet_status="run 20261116T131850Z: unfit for a blind review (stratum in every identifier); not to be used")
    return {"state": state, "effective": effective}, exports
