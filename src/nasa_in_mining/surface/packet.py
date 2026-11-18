"""Reference lots, eligibility table, immutable blind annotator packet and (when a person has filled it) the evaluation.

Two separate folders are written under `annotation/`:
- `annotator/` (and `annotator_package.zip`): optical chips with dates, a neutral marker on the 60 m unit, opaque unit ids in
  an order independent of the strata, a content manifest (`PACKET_MANIFEST.json`), instructions and the form. Nothing in it
  names a stratum, a window, an orbit, a lot or a radar quantity. It must not be sent to anybody without the project
  owner's instruction.
- `analyst/`: the assignment (unit -> window, lot, group, stratum, probability, valid/flagged cell counts and eligibility
  reason), the analyst manifest and the eligibility table.

Identity of a delivery
- `packet_id` = "PK-" + 16 hex digits of the SHA-256 of the canonical JSON of {public content, analyst commitment}. The
  public content holds every unit (geometry, optical scenes and UTC dates, image SHA-256), the protocol version and hash;
  the analyst commitment is the SHA-256 of the analyst manifest core. Changing any scene, date, image, geometry,
  assignment or protocol therefore changes the packet id AND the unit ids and fingerprints. Rebuilding the same inputs gives
  the same packet. The archive hash is not part of the id (no self-referencing hash).
- Answers must carry `packet_id` and the `unit_fingerprint` of each unit; the metadata carries the SHA-256 of the manifest.
- A published run freezes its packet under `cases/<case>/packets/<packet_id>/` (manifests and archive). Answers are checked
  against the frozen manifest of the packet they name; frozen packets are never rewritten and their answers are never
  reassigned to another packet.

Limits stated plainly: public ids are opaque but derivable from the analyst table (or the code and the data): they are not a
secret. The software verifies the form and consistency of answers, not that a human really is independent or blind.
The packets of runs 20261116T131850Z and 20261116T151130Z were never delivered and carry no answer; the first leaks the stratum.
"""
from __future__ import annotations

import csv
import hashlib
import io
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
               "strict", "exploratory", "reserve", "development", "GUNW", "quantile", "sigma", "inclusion", "probability", "lot", "majority",
               "n_valid", "n_flagged")
CHIP_CELLS = 21          # 21 x 21 analysis cells of context (420 m), unit in the centre
SCALE = 8
MANIFEST_VERSION = "packet-manifest-1"


def _chip(stack: np.ndarray, r0: int, c0: int, k: int, date_label: str) -> bytes:
    """PNG bytes: true-colour crop of the 20 m analysis grid with a neutral marker on the unit, a 100 m scale bar and the date."""
    from PIL import Image, ImageDraw
    h = CHIP_CELLS // 2
    rr0, cc0 = r0 + k // 2 - h, c0 + k // 2 - h
    rgb = np.full((CHIP_CELLS, CHIP_CELLS, 3), 0.0, dtype="float32")
    sub = stack[[2, 1, 0]]
    r_lo, c_lo = max(rr0, 0), max(cc0, 0)
    r_hi, c_hi = min(rr0 + CHIP_CELLS, sub.shape[1]), min(cc0 + CHIP_CELLS, sub.shape[2])
    rgb[r_lo - rr0:r_hi - rr0, c_lo - cc0:c_hi - cc0] = np.moveaxis(sub[:, r_lo:r_hi, c_lo:c_hi], 0, -1)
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
    buf = io.BytesIO()
    im.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def _zip(folder: Path, target: Path) -> None:
    """Deterministic archive (sorted entries, fixed timestamps): the same package always has the same hash."""
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(p for p in folder.rglob("*") if p.is_file()):
            info = zipfile.ZipInfo(str(f.relative_to(folder.parent)).replace("\\", "/"), date_time=(2026, 11, 16, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, f.read_bytes())


def leak_report(annotator_dir: Path) -> list[str]:
    """Names and contents of the annotator files that carry a stratum, window, lot, orbit, rule or radar word."""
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


def _sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def fingerprint(entry: dict) -> str:
    """Fingerprint of a unit's public manifest entry (everything but the fingerprint itself)."""
    return refs.sha256_text(refs.canonical({k: v for k, v in entry.items() if k != "fingerprint"}))[:12]


def packet_identity(public_core: dict, analyst_commitment: str) -> str:
    return "PK-" + refs.sha256_text(refs.canonical({"public": public_core, "analyst_commitment": analyst_commitment}))[:16]


def verify_packet(manifest: dict, analyst: dict, archive: Path | None) -> list[str]:
    """Internal consistency of a (frozen) packet: fingerprints, packet id, analyst commitment and archived image bytes."""
    err = []
    for u in manifest["units"]:
        if fingerprint(u) != u["fingerprint"]:
            err.append(f"unit {u['unit_id']}: fingerprint does not match its manifest entry")
    if refs.sha256_text(refs.canonical(analyst["core"])) != manifest["analyst_commitment"]:
        err.append("analyst manifest does not match the commitment of the public manifest")
    core = {k: v for k, v in manifest.items() if k not in ("packet_id", "analyst_commitment")}
    if packet_identity(core, manifest["analyst_commitment"]) != manifest["packet_id"]:
        err.append("packet_id does not match the content of the manifest")
    if archive is not None:
        if not archive.is_file():
            err.append("archive missing")
        else:
            with zipfile.ZipFile(archive) as z:
                names = {n.split("/", 1)[-1]: n for n in z.namelist()}
                for u in manifest["units"]:
                    for im in u["images"]:
                        n = names.get(im["file"])
                        if n is None or _sha_bytes(z.read(n)) != im["sha256"]:
                            err.append(f"unit {u['unit_id']}: image {im['file']} is missing or altered in the archive")
    return err


def freeze(case_dir: Path, run_dir: Path, state: dict, run_id: str) -> Path:
    """Copy the manifests and the archive of a published packet into packets/<packet_id>/ (immutable) and update the index."""
    pid = state["packet_id"]
    dest = case_dir / "packets" / pid
    ann = run_dir / "annotation"
    files = {"PACKET_MANIFEST.json": ann / "annotator" / "PACKET_MANIFEST.json", "ANALYST_MANIFEST.json": ann / "analyst" / "ANALYST_MANIFEST.json",
             "annotator_package.zip": ann / "annotator_package.zip"}
    if dest.exists():
        for name, src in files.items():
            if name != "annotator_package.zip" and (dest / name).read_bytes() != src.read_bytes():
                raise RuntimeError(f"packet {pid} already frozen with a different {name}: frozen packets are never rewritten")
        return dest
    dest.mkdir(parents=True)
    for name, src in files.items():
        (dest / name).write_bytes(src.read_bytes())
    idx_path = case_dir / "packets" / "INDEX.json"
    idx = json.loads(idx_path.read_text(encoding="utf-8")) if idx_path.exists() else {"packets": []}
    idx["packets"].append({"packet_id": pid, "run_id": run_id, "delivered_to": None, "answers_received": 0,
                           "note": "frozen on local publication; never sent to anybody without the project owner's instruction"})
    idx_path.write_text(json.dumps(idx, indent=1), encoding="utf-8", newline="\n")
    return dest


def build(case_dir: Path, cfg: dict, W: dict, opt_extra: dict, opt_comps: dict, Z: dict, calib: np.ndarray, grid: dict, epsg: int,
          out_dir: Path, log, dev_wids: set[str], protocol: dict):
    exports: list[Export] = []
    k = refs.UNIT_CELLS
    n_cells = k * k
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

    # ---- frame per window (nominal majority rule) and candidates for the draw
    candidates = []
    for wid, (mode, ex_, comp, row) in cand.items():
        rec, p = W[wid], W[wid]["pols"]["HH"]
        clear = ex_["before"]["clear"] & ex_["after"]["clear"]
        res = p["res"]
        fr, counters, vmap, fmap = refs.frame(res["flagged"] & clear, res["valid"] & clear, Z["study"], ctrl_elig)
        all_ctrl, _, _, _ = refs.frame(res["flagged"] & clear, res["valid"] & clear, Z["study"], Z["control"])
        n_ctrl_all = sum(len(all_ctrl[s]) for s in ("flagged_control", "unflagged_control"))
        n_ctrl_ok = sum(len(fr[s]) for s in ("flagged_control", "unflagged_control"))
        g = group_of[wid]
        role = "development" if (wid in dev_wids or g in dev_groups) else "reserve"
        lot = f"{mode}_{role}"
        offset = max(comp.gap_days_before or 0.0, comp.gap_days_after or 0.0)
        row.update(status="included", reason=("shares optical scenes with a development window" if role == "development" and wid not in dev_wids
                                              else "development window" if wid in dev_wids else "reserve candidate"),
                   lot=lot, optical_mode=mode, optical_before=ex_["before"]["datetime"][:10], optical_after=ex_["after"]["datetime"][:10],
                   optical_before_item=ex_["before"]["item_id"], optical_after_item=ex_["after"]["item_id"],
                   optical_before_datetime=ex_["before"]["datetime"], optical_after_datetime=ex_["after"]["datetime"],
                   gap_before_days=comp.gap_days_before, gap_after_days=comp.gap_days_after, optical_offset_days=offset, group=g,
                   joint_observable_fraction=comp.joint_observable_fraction.value, shares_scenes_with_development=g in dev_groups,
                   control_blocks_excluded_calibration_or_margin=int(n_ctrl_all - n_ctrl_ok),
                   **{f"eligible_{s}": int(len(fr[s])) for s in refs.STRATA}, **counters)
        elig_rows.append(row)
        for s in refs.STRATA:
            for r, c in fr[s]:
                nv, nf = int(vmap[r, c]), int(fmap[r, c])
                candidates.append({"lot": lot, "mode": mode, "role": role, "window_id": wid, "group": g, "stratum": s,
                                   "block_row": int(r), "block_col": int(c), "n_cells": n_cells, "n_valid": nv, "n_flagged": nf,
                                   "frac_valid": round(nv / n_cells, 4), "frac_flagged_of_valid": round(nf / nv, 4) if nv else None,
                                   "partly_observed": nv < n_cells, "mixed": 0 < nf < nv, "unit_rule": refs.UNIT_RULE_ID})

    units, cells = refs.draw(candidates, cfg["reference_per_stratum"], cfg["sampling_seed"])
    for u in units:                                    # eligibility reason in words, per unit (analyst side)
        if u["stratum"].startswith("flagged"):
            u["eligibility_reason"] = (f"flagged by the majority rule: {u['n_flagged']} of {u['n_valid']} valid cells flagged "
                                       f"({u['n_valid']} of {n_cells} cells valid)")
        elif u["stratum"].startswith("unflagged"):
            u["eligibility_reason"] = f"unflagged: all {n_cells} cells valid, none flagged"
        else:
            u["eligibility_reason"] = f"not observable: {u['n_valid']} of {n_cells} cells valid (fewer than 3)"

    # ---- images (bytes + hashes) first: they are part of every unit's identity
    prepared = []
    for u in units:
        mode, ex_, comp, _ = cand[u["window_id"]]
        r0, c0 = u["block_row"] * k, u["block_col"] * k
        x0, y0 = tr.c + c0 * tr.a, tr.f + r0 * tr.e
        x1, y1 = x0 + k * tr.a, y0 + k * tr.e
        d1, d2 = ex_["before"]["datetime"], ex_["after"]["datetime"]
        imgs = [(_chip(ex_["x0"], r0, c0, k, f"1 - {d1[:10]}"), ex_["before"]), (_chip(ex_["x1"], r0, c0, k, f"2 - {d2[:10]}"), ex_["after"])]
        prepared.append((u, (x0, y0, x1, y1), imgs))
    to_ll = Transformer.from_crs(epsg, 4326, always_xy=True).transform
    protocol_ref = {"version": protocol["version"], "sha256": protocol["sha256"]}

    def ring_of(bounds):
        x0, y0, x1, y1 = bounds
        return [[round(v, 6) for v in to_ll(x, y)] for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0))]
    by_internal = {}
    for u, bounds, imgs in prepared:
        by_internal[u["internal_id"]] = (ring_of(bounds), [(_sha_bytes(b), sc["item_id"], sc["datetime"]) for b, sc in imgs])

    def identity_of(u):
        ring, im = by_internal[u["internal_id"]]
        return refs.canonical({"protocol": protocol_ref, "rule": refs.UNIT_RULE_ID, "internal": u["internal_id"], "window": u["window_id"],
                               "stratum": u["stratum"], "n_valid": u["n_valid"], "n_flagged": u["n_flagged"], "ring": ring, "images": im})
    pub = refs.public_ids(units, identity_of, cfg["sampling_seed"])
    by_pub = {u["internal_id"]: u for u in pub}

    # ---- public manifest entries and analyst manifest
    manifest_units, analyst_units, ann_files = [], [], {}
    for u, bounds, imgs in prepared:
        pu = by_pub[u["internal_id"]]
        pid = pu["public_id"]
        ring = ring_of(bounds)
        images, optical = [], []
        for i, (b, sc) in enumerate(imgs, 1):
            name = f"chips/{pid}_{i}.png"
            ann_files[name] = b
            images.append({"file": name, "sha256": _sha_bytes(b), "pixels": CHIP_CELLS * SCALE, "grid_m": abs(tr.a), "scale": SCALE, "unit_marker": "white/black frame"})
            optical.append({"order": i, "item_id": sc["item_id"], "datetime": sc["datetime"], "platform": sc.get("platform")})
        entry = {"unit_id": pid, "geometry": ring, "optical": optical, "images": images}
        entry["fingerprint"] = fingerprint(entry)
        manifest_units.append(entry)
        mode, ex_, comp, _ = cand[u["window_id"]]
        analyst_units.append({k_: v for k_, v in pu.items() if k_ not in ("identity_sha256",)} | {
            "unit_fingerprint": entry["fingerprint"], "optical_before": ex_["before"]["datetime"][:10], "optical_after": ex_["after"]["datetime"][:10],
            "optical_before_item": ex_["before"]["item_id"], "optical_after_item": ex_["after"]["item_id"],
            "radar_before": W[u["window_id"]]["x"].time, "radar_after": W[u["window_id"]]["y"].time, "geometry": ring})
    order = {u["public_id"]: i for i, u in enumerate(pub)}
    manifest_units.sort(key=lambda e: order[e["unit_id"]])
    analyst_units.sort(key=lambda a: order[a["public_id"]])
    public_core = {"manifest_version": MANIFEST_VERSION, "protocol": protocol_ref, "units": manifest_units}
    analyst_core = {"protocol": protocol_ref, "unit_rule_id": refs.UNIT_RULE_ID, "unit_rule": refs.UNIT_RULE_TEXT, "seed": cfg["sampling_seed"],
                    "per_stratum_target": cfg["reference_per_stratum"], "control_margin_cells": margin, "cells": cells,
                    "units": [{k_: v for k_, v in a.items()} for a in analyst_units],
                    "eligibility": [{k_: v for k_, v in r.items()} for r in elig_rows]}
    commitment = refs.sha256_text(refs.canonical(analyst_core))
    packet_id = packet_identity(public_core, commitment)
    public_manifest = {"packet_id": packet_id, **public_core, "analyst_commitment": commitment}
    analyst_manifest = {"packet_id": packet_id, "core": analyst_core}

    # ---- files: annotator package
    ann_dir, ana_dir = out_dir / "annotation" / "annotator", out_dir / "annotation" / "analyst"
    for name, b in ann_files.items():
        (ann_dir / name).parent.mkdir(parents=True, exist_ok=True)
        (ann_dir / name).write_bytes(b)
    export.write_json(ann_dir / "PACKET_MANIFEST.json", public_manifest)
    manifest_sha = export.sha256(ann_dir / "PACKET_MANIFEST.json")
    feats = []
    for e in manifest_units:
        feats.append({"type": "Feature", "id": e["unit_id"], "geometry": {"type": "Polygon", "coordinates": [e["geometry"]]},
                      "properties": {"unit_id": e["unit_id"], "unit_fingerprint": e["fingerprint"], "date_1": e["optical"][0]["datetime"][:10],
                                     "date_2": e["optical"][1]["datetime"][:10], "chip_1": e["images"][0]["file"], "chip_2": e["images"][1]["file"]}})
    export.write_json(ann_dir / "units.geojson", {"type": "FeatureCollection", "packet_id": packet_id, "features": feats})
    export.write_csv(ann_dir / "annotation_form.csv", [{"packet_id": packet_id, "unit_id": e["unit_id"], "unit_fingerprint": e["fingerprint"], "label": "", "source": "",
                                                        "annotator": "", "blind_to_radar": "", "annotated_utc": "", "notes": ""} for e in manifest_units])
    export.write_json(ann_dir / "annotation_meta_template.json", {
        "packet_id": packet_id, "packet_manifest_sha256": manifest_sha, "reference_id": None, "reviewer": None, "reviewer_independent": None,
        "annotators": [], "blind_attestation": None, "method": None, "rights": None, "source": None, "date_start": None, "date_end": None,
        "note": "keep packet_id and packet_manifest_sha256 as given; booleans must be JSON true/false (not strings); the reviewer must be independent of the project team"})
    (ann_dir / "INSTRUCTIONS.md").write_text(
        "# Consignes d'annotation\n\n"
        f"Paquet `{packet_id}` (empreinte du manifeste : `{manifest_sha}`). Ce paquet est figé : ne pas modifier les fichiers ; les réponses sont liées à son identifiant, à l'empreinte de chaque unité et aux images décrites dans `PACKET_MANIFEST.json`.\n\n"
        "Pour chaque unité de `units.geojson` (carré de 60 m x 60 m, repéré par le cadre blanc/noir au centre des deux images), comparer "
        "l'image 1 et l'image 2 (Sentinel-2 en vraies couleurs, dates indiquées dans l'image) et dire s'il y a un **changement de surface visible** "
        "entre ces deux dates à l'intérieur du cadre.\n\n"
        "- Les images sont sur une grille de 20 m (une pile Sentinel-2 locale rééchantillonnée ; le pas natif est de 10 m) agrandie 8 fois ; "
        "la barre blanche mesure 100 m. L'intervalle entre les deux dates est plus long que n'importe quelle fenêtre d'un produit radar : "
        "répondre pour l'intervalle montré, pas pour une période supposée.\n"
        "- `label` : `change_visible`, `no_change_visible` ou `indeterminate` (nuage, ombre, résolution insuffisante). Ne jamais deviner.\n"
        "- `source` : `human` si vous annotez vous-même (toute proposition automatique ou d'un agent doit porter `agent` ou `automated` : elle sera comptée à part).\n"
        "- `blind_to_radar` : `true` seulement si vous n'avez consulté aucun produit radar ni aucune carte de résultats de ce projet ; sinon `false`.\n"
        "- Ne pas modifier `packet_id` ni `unit_fingerprint` ; `annotator` : votre nom (déclaré dans `annotation_meta.json`) ; `annotated_utc` : date ISO.\n"
        "- Compléter `annotation_meta_template.json` en `annotation_meta.json` (booléens JSON `true`/`false`, pas des chaînes ; conserver `packet_id` et `packet_manifest_sha256`).\n"
        "- Une seule personne annote par évaluation. Une seconde annotation indépendante éventuelle est évaluée séparément et leur accord est rapporté ; rien n'est fusionné automatiquement. Une unité laissée sans réponse est une non-réponse, comptée et bornée dans l'analyse (voir le protocole).\n"
        "- Ne pas chercher à deviner pourquoi une unité figure dans la liste ; l'ordre est aléatoire.\n\n"
        "Ce dossier ne doit être transmis à personne sans l'accord du porteur du projet.\n", encoding="utf-8", newline="\n")
    leaks = leak_report(ann_dir)
    if leaks:
        raise RuntimeError(f"the annotator package leaks study information: {leaks[:5]}")
    _zip(ann_dir, out_dir / "annotation" / "annotator_package.zip")
    export.write_json(ana_dir / "ANALYST_MANIFEST.json", {**analyst_manifest, "public_manifest_sha256": manifest_sha})
    export.write_json(ana_dir / "sampling_frame.json", {"packet_id": packet_id, **{k_: v for k_, v in analyst_core.items() if k_ != "eligibility"},
                                                        "note": "analyst file with strata, probabilities, groups, valid/flagged cell counts: never give it to annotators. Public ids are opaque but derivable from this table: not a secret"})
    export.write_csv(ana_dir / "units_analyst.csv", [{kk: vv for kk, vv in r.items() if kk != "geometry"} for r in analyst_units])
    export.write_json(ana_dir / "eligibility.json", elig_rows)
    export.write_csv(ana_dir / "eligibility.csv", elig_rows)
    (out_dir / "annotation" / "README.md").write_text(
        f"# Dossier d'annotation — paquet {packet_id}\n\n- `annotator/` et `annotator_package.zip` : paquet en aveugle figé (identifiants opaques, images datées, manifeste, consignes, formulaire).\n"
        "- `analyst/` : affectation, manifeste analyste, effectifs de cellules valides/signalées, table d'éligibilité. **Ne pas transmettre.**\n\n"
        "Le paquet de l'exécution 20261116T131850Z révélait la strate dans chaque identifiant : impropre. Le paquet de l'exécution 20261116T151130Z n'était lié ni aux scènes ni aux dates ni aux images : remplacé, sans aucune réponse.\n",
        encoding="utf-8", newline="\n")
    for path, fmt, key in (("annotator/units.geojson", "geojson", "reference_units"), ("annotator/annotation_form.csv", "csv", "reference_template"),
                           ("annotator/INSTRUCTIONS.md", "markdown", "reference_readme"), ("annotator/PACKET_MANIFEST.json", "json", "reference_manifest"),
                           ("annotator_package.zip", "zip", "reference_package"), ("analyst/sampling_frame.json", "json", "reference_sampling"),
                           ("analyst/ANALYST_MANIFEST.json", "json", "reference_analyst_manifest"), ("analyst/eligibility.csv", "csv", "reference_eligibility"),
                           ("README.md", "markdown", "reference_dossier")):
        f = out_dir / "annotation" / path
        exports.append(Export(id=key, format=fmt, path=f"annotation/{path}", description_key=f"export.{key}", sha256=export.sha256(f)))

    # ---- answers: resolved against the packet they name (frozen or current), never against another one
    ann_in = case_dir / cfg["annotation_dir"]
    annotations, errors, meta, answers_pid = [], [], None, None
    hist = None                                                      # evaluation context of an OLDER frozen packet named by the answers
    if (ann_in / "annotations.csv").exists() or (ann_in / "annotation_meta.json").exists():
        if not ((ann_in / "annotations.csv").exists() and (ann_in / "annotation_meta.json").exists()):
            errors.append("annotations.csv and annotation_meta.json must both be provided")
        else:
            meta = json.loads(log(ann_in / "annotation_meta.json", role="annotation_meta").read_text(encoding="utf-8"))
            errors += refs.validate_meta(meta)
            with open(log(ann_in / "annotations.csv", role="annotations"), encoding="utf-8", newline="") as fh:
                rows = [r for r in csv.DictReader(fh)]
            missing_cols = [c for c in refs.ANNOTATION_COLUMNS[:7] if rows and c not in rows[0]]
            pid_meta = meta.get("packet_id") if isinstance(meta.get("packet_id"), str) else None
            if missing_cols:
                errors.append(f"annotations.csv: missing columns {missing_cols}")
            elif pid_meta:
                answers_pid = pid_meta
                man = ana = archive = None
                if pid_meta == packet_id:
                    man, ana, archive = public_manifest, {"packet_id": packet_id, "core": analyst_core}, out_dir / "annotation" / "annotator_package.zip"
                    man_sha = manifest_sha
                else:
                    fdir = case_dir / "packets" / pid_meta
                    if (fdir / "PACKET_MANIFEST.json").is_file() and (fdir / "ANALYST_MANIFEST.json").is_file():
                        man = json.loads(log(fdir / "PACKET_MANIFEST.json", role="frozen_packet").read_text(encoding="utf-8"))
                        ana = json.loads(log(fdir / "ANALYST_MANIFEST.json", role="frozen_packet").read_text(encoding="utf-8"))
                        archive = fdir / "annotator_package.zip"
                        man_sha = export.sha256(fdir / "PACKET_MANIFEST.json")
                    else:
                        errors.append(f"packet {pid_meta} is neither the packet of this run ({packet_id}) nor a frozen packet under packets/: answers refused")
                if man is not None:
                    if meta.get("packet_manifest_sha256") != man_sha:
                        errors.append("meta.packet_manifest_sha256 does not match the manifest of the packet")
                    errors += [f"packet integrity: {e}" for e in verify_packet(man, ana, archive)]
                    if not errors:
                        fp = {u["unit_id"]: u["fingerprint"] for u in man["units"]}
                        rows = [r for r in rows if (r.get("label") or "").strip()]
                        annotations, perr = refs.parse_annotations(rows, fp, pid_meta, meta.get("annotators") if isinstance(meta.get("annotators"), list) else None)
                        errors += perr
                if man is not None and pid_meta != packet_id:
                    core = ana["core"]
                    hist = {"scope": "historical", "packet_id": pid_meta, "units": core["units"], "elig": core.get("eligibility", []), "cells": core.get("cells", []),
                            "seed": core.get("seed", cfg["sampling_seed"]), "evidence_path": f"packets/{pid_meta}/annotator_package.zip"}
            else:
                errors.append("meta.packet_id missing")
    def make_lots(ctx: dict, answers: list) -> tuple[list, list, bool, int]:
        """Lots of ONE packet, described only by that packet's own units, eligibility, frame sizes and identity. A historical
        context evaluates its own answers but never yields evidence for the current study."""
        out, eff, ok, total = [], [], False, 0
        current = ctx["scope"] == "current"
        units, elig, frame_cells = ctx["units"], ctx["elig"], ctx["cells"]
        for lot_id in sorted({u["lot"] for u in units} | {r["lot"] for r in elig if r.get("lot")}):
            lu = [u for u in units if u["lot"] == lot_id]
            lrows = [r for r in elig if r.get("lot") == lot_id]
            mode, role = lot_id.split("_")
            ids = {u["public_id"] for u in lu}
            la = [a_ for a_ in answers if a_["unit_id"] in ids]
            total += len(la)
            can = mode == "strict" and role == "reserve" and current
            by_s = {s_: sum(1 for u in lu if u["stratum"] == s_) for s_ in refs.STRATA}
            fsz = {s_: sum(c_["frame_size"] for c_ in frame_cells if c_["lot"] == lot_id and c_["stratum"] == s_) for s_ in refs.STRATA}
            fl = [u for u in lu if u["stratum"].startswith("flagged")]
            comp = {"flagged_units_sampled": len(fl), "flagged_units_mixed": sum(1 for u in fl if u["mixed"]),
                    "flagged_units_partly_observed": sum(1 for u in fl if u["partly_observed"]),
                    "flagged_units_fully_flagged_and_fully_observed": sum(1 for u in fl if not u["mixed"] and not u["partly_observed"])}
            ev, missing, status = None, [], "awaiting_annotations"
            if errors:
                status, missing = "invalid_input", errors[:8]
            elif la and meta is not None:
                ev = refs.evaluate(lu, la, seed=ctx["seed"])
                missing = ev.get("missing", [])
                status = "evaluated" if ev["status"] == "evaluated" else "annotated_insufficient"
                if status == "evaluated" and not current:
                    missing = [f"historical evaluation of packet {ctx['packet_id']}: it describes that packet only and does not support the current study"]
                elif status == "evaluated" and can:
                    ref = refs.to_reference_evidence(ev, meta, lu, "visible_surface_change_at_flagged_cells", ctx["evidence_path"])
                    if ref is not None and ref.effective():
                        eff.append(ref)
                        ok = True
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
            out.append(ReferenceLot(
                lot_id=lot_id, mode=mode, role=role, can_support_validation=can, n_windows=len({r["window_id"] for r in lrows}),
                n_groups=len({r["group"] for r in lrows}), n_sites=len({(u["block_row"], u["block_col"]) for u in lu}), n_units_sampled=by_s,
                frame_sizes=fsz, optical_offset_days={"max": max((r["optical_offset_days"] for r in lrows), default=None)}, composition=comp, status=status,
                n_annotated=len(la), evaluation=None if ev is None else {kk: vv for kk, vv in ev.items() if kk in
                                                                        ("status", "metrics", "intervals", "n_groups", "ignored", "indeterminate_rate", "scope", "composition",
                                                                         "n_flagged_determinate", "n_unflagged_determinate", "n_indeterminate", "n_annotated_counted")},
                missing=missing, scope=ctx["scope"], packet_id=ctx["packet_id"]))
        return out, eff, ok, total

    current_ctx = {"scope": "current", "packet_id": packet_id, "units": analyst_units, "elig": elig_rows, "cells": cells, "seed": cfg["sampling_seed"],
                   "evidence_path": "annotation/annotator/units.geojson"}
    lots, effective, any_eval, total_ann = make_lots(current_ctx, annotations if answers_pid in (None, packet_id) else [])
    if hist is not None:
        lots_hist, _, _, _ = make_lots(hist, annotations)           # described by the historical packet; its evidence is dropped on purpose
        lots = lots + lots_hist
    cur_lots = [l for l in lots if l.scope == "current"]
    if not any(l.can_support_validation for l in cur_lots):
        lots.append(ReferenceLot(lot_id="strict_reserve", mode="strict", role="reserve", can_support_validation=True, n_windows=0, n_groups=0,
                                 n_sites=0, n_units_sampled={s: 0 for s in refs.STRATA}, frame_sizes={s: 0 for s in refs.STRATA},
                                 optical_offset_days={"max": None}, status="awaiting_annotations", n_annotated=0, evaluation=None, packet_id=packet_id,
                                 missing=["no strict optical pair outside the development windows and their shared scenes",
                                          f"independent_groups>={refs.MIN_REFERENCE_GROUPS} (frame holds 0)"]))
        cur_lots = [l for l in lots if l.scope == "current"]
    overall = "evaluated" if any_eval else ("annotated_insufficient" if (total_ann or errors) else "awaiting_annotations")
    val_lot = next(l for l in cur_lots if l.can_support_validation)
    previous = [dict(p_) for p_ in cfg.get("previous_packets", [])]
    for p_ in previous:
        p_.setdefault("replaced_by", packet_id)
    idx_path = case_dir / "packets" / "INDEX.json"
    if idx_path.exists():
        for e in json.loads(idx_path.read_text(encoding="utf-8"))["packets"]:
            if e["packet_id"] != packet_id:
                previous.append({"packet_id": e["packet_id"], "run": e["run_id"], "status": "frozen", "annotations": e.get("answers_received", 0),
                                 "delivered": e.get("delivered_to") is not None})
    state = ReferenceState(
        status=overall,
        unit_definition=f"{k} x {k} analysis cells ({k * abs(tr.a):g} m), majority rule {refs.UNIT_RULE_ID}, eligible; seeded draw per (lot, dependence group, stratum)",
        sampling_file="annotation/analyst/sampling_frame.json", annotation_template="annotation/annotator/annotation_form.csv",
        n_units_sampled={s: sum(l.n_units_sampled.get(s, 0) for l in cur_lots) for s in refs.STRATA}, n_annotated=total_ann,
        n_indeterminate=0, evaluation=None, missing=(errors[:8] if errors else val_lot.missing if overall != "evaluated" else []), lots=lots,
        eligibility_file="annotation/analyst/eligibility.csv", annotator_package="annotation/annotator_package.zip",
        previous_packet_status="runs 20261116T131850Z (stratum readable in every identifier) and 20261116T151130Z (identifiers not bound to scenes, dates or images): never delivered, no answer, not to be used",
        unit_rule_id=refs.UNIT_RULE_ID, unit_rule=refs.UNIT_RULE_TEXT, packet_id=packet_id, packet_manifest_sha256=manifest_sha,
        answers_packet_id=answers_pid, previous_packets=previous)
    return {"state": state, "effective": effective, "packet_id": packet_id}, exports
