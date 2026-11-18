"""Prepare the review packet for the Benguerir boundary on dated contemporary imagery (a dossier, not a result).

It writes cases/benguerir-surface-study/boundary/review_packet/ : the working outline (the OSM 2020 map, unchanged), the dated
Sentinel-2 scenes with the outline drawn on them, boundary segments ranked by the optical contrast across the edge (an
automatic hint of where the outline may not follow a surface change), the OSM industrial parcels outside the outline,
the classes to survey, a decision grid and a review form that matches boundary/boundary_review_input.json.

Nothing here is a reviewed boundary. The agent draws NO proposal: any outline drawn later by a person must be recorded as a
proposal until an independent review exists; `operator_confirmed` needs a real written confirmation.

Run: python scripts/build_boundary_review_packet.py
"""
from __future__ import annotations

import json
from pathlib import Path
import sys

import numpy as np
import rasterio
from PIL import Image, ImageDraw
from pyproj import Transformer
from rasterio.features import geometry_mask
from shapely.geometry import LineString, mapping, shape
from shapely.ops import transform as stransform

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

CASE = ROOT / "cases" / "benguerir-surface-study"
OUT = CASE / "boundary" / "review_packet"
S2 = ROOT / "data" / "S2"
EPSG = 32629
SEG_M, BAND_M = 1000.0, 300.0


def clear_scenes(n: int = 3):
    rows = []
    for prov in sorted(S2.glob("*/provenance.json")):
        rec = json.loads(prov.read_text(encoding="utf-8"))
        with rasterio.open(prov.parent / "scl.tif") as src:
            scl = src.read(1)
        rows.append({"item": rec["item_id"], "datetime": rec["datetime"], "folder": prov.parent,
                     "clear": float(np.isin(scl, (4, 5, 6)).mean()), "platform": rec.get("platform"),
                     "processing_baseline": rec.get("processing_baseline")})
    ok = [r for r in rows if r["clear"] >= 0.95]
    return sorted(ok, key=lambda r: r["datetime"])[-n:], len(rows)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    zones = json.loads((CASE / "zones.geojson").read_text(encoding="utf-8"))
    study = shape(next(f for f in zones["features"] if f["id"] == "study")["geometry"])
    panels = next((f for f in zones["features"] if f["id"] == "panels_outside"), None)
    fwd = Transformer.from_crs(4326, EPSG, always_xy=True).transform
    study_m = stransform(fwd, study)
    scenes, n_read = clear_scenes()
    if not scenes:
        raise SystemExit("no clear local Sentinel-2 scene")
    with rasterio.open(scenes[-1]["folder"] / "stack.tif") as src:
        tr, shp = src.transform, (src.height, src.width)

    def mask_of(geom_m):
        return geometry_mask([mapping(geom_m)], out_shape=shp, transform=tr, invert=True)

    # ---- outline on dated scenes
    sources, images = [], []
    for sc in scenes:
        with rasterio.open(sc["folder"] / "stack.tif") as src:
            x = src.read().astype("float32")
        rgb = np.clip((np.moveaxis(x[[2, 1, 0]], 0, -1) - 0.03) / 0.47, 0, 1)
        im = Image.fromarray((np.nan_to_num(rgb) * 255).astype("uint8"), "RGB").resize((shp[1] * 2, shp[0] * 2), Image.NEAREST)
        d = ImageDraw.Draw(im)
        ring = [((cx - tr.c) / tr.a * 2, (cy - tr.f) / tr.e * 2) for cx, cy in study_m.exterior.coords]
        d.line(ring, fill=(255, 255, 255), width=2)
        d.rectangle([0, 0, 360, 16], fill=(0, 0, 0))
        d.text((4, 3), f"{sc['datetime'][:10]}  Sentinel-2 L2A  grille 20 m (x2)  contour OSM 2020", fill=(255, 255, 255))
        name = f"{sc['item']}_outline.png"
        (OUT / "imagery").mkdir(exist_ok=True)
        im.save(OUT / "imagery" / name, optimize=True)
        images.append(name)
        sources.append({"item": sc["item"], "datetime": sc["datetime"], "platform": sc["platform"], "processing_baseline": sc["processing_baseline"],
                        "clear_fraction_tile_crop": round(sc["clear"], 3), "image": f"imagery/{name}",
                        "provider": "ESA / Copernicus Sentinel-2 L2A, distributed by Earth Search (Element 84, AWS Open Data)",
                        "rights": "Copernicus Sentinel data terms: free, full and open; 'Contains modified Copernicus Sentinel data 2026'",
                        "resolution_note": "local analysis grid of 20 m derived from the Sentinel-2 bands (native 10 m for B02-B04, 20 m for the SWIR bands); not a very-high-resolution image"})

    # ---- boundary segments ranked by contrast across the edge
    with rasterio.open(scenes[-1]["folder"] / "stack.tif") as src:
        x = src.read().astype("float32")
    bright = np.nanmean(x, axis=0)
    ring = LineString(study_m.exterior.coords)
    n_seg = int(np.ceil(ring.length / SEG_M))
    inv = Transformer.from_crs(EPSG, 4326, always_xy=True).transform
    feats, rows = [], []
    for i in range(n_seg):
        seg = ring.interpolate(i * SEG_M), ring.interpolate(min((i + 1) * SEG_M, ring.length))
        part = LineString([ring.interpolate(t) for t in np.linspace(i * SEG_M, min((i + 1) * SEG_M, ring.length), 11)])
        band = part.buffer(BAND_M)
        inner = mask_of(band.intersection(study_m))
        outer = mask_of(band.difference(study_m))
        ok = np.isfinite(bright)
        if (inner & ok).sum() < 50 or (outer & ok).sum() < 50:
            contrast = None
        else:
            contrast = float(np.median(bright[inner & ok]) - np.median(bright[outer & ok]))
        rows.append({"segment": f"S{i + 1:02d}", "length_m": round(part.length), "contrast": contrast, "geom": stransform(inv, part)})
    ranked = sorted([r for r in rows if r["contrast"] is not None], key=lambda r: abs(r["contrast"]))
    low = {r["segment"] for r in ranked[: max(1, len(ranked) // 3)]}
    for r in rows:
        feats.append({"type": "Feature", "id": r["segment"], "geometry": mapping(r["geom"]),
                      "properties": {"segment": r["segment"], "length_m": r["length_m"],
                                     "brightness_inner_minus_outer_300m": None if r["contrast"] is None else round(r["contrast"], 4),
                                     "hint": "lowest third of |contrast|: examine first (automatic hint, not a finding)" if r["segment"] in low else "",
                                     "scene": scenes[-1]["item"]}})
    (OUT / "boundary_segments_to_check.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": feats}, indent=1), encoding="utf-8", newline="\n")

    # ---- working outline (unchanged OSM 2020) and parcels
    (OUT / "working_outline.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": [
        {"type": "Feature", "id": "working_outline", "geometry": next(f for f in zones["features"] if f["id"] == "study")["geometry"],
         "properties": {"state": "historical_map", "source": "OpenStreetMap way 638354631 v3, 2020-02-10", "license": "ODbL-1.0",
                        "note": "working outline = the historical map, NOT reviewed; no agent proposal"}}]}, indent=1), encoding="utf-8", newline="\n")
    if panels:
        (OUT / "osm_industrial_parcels_outside_outline_2020.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": [
            {**panels, "properties": {"semantics": "OSM 2020 multipolygons landuse=industrial, names P1S/P2/...; semantics NOT confirmed", "license": "ODbL-1.0"}}]}, indent=1),
            encoding="utf-8", newline="\n")
    (OUT / "imagery_sources.json").write_text(json.dumps({"scenes_read_locally": n_read, "criterion": "clear fraction >= 0.95 over the crop, three most recent",
                                                          "scenes": sources}, indent=1), encoding="utf-8", newline="\n")

    # ---- classes, grid, form, README
    classes = {
        "installations": "buildings, plant, workshops, rail/conveyor corridors, stockpile areas, fixed infrastructure",
        "visible_excavations": "open pits / benches / ramps / freshly disturbed ground contiguous with the pit",
        "waste_dumps": "overburden and tailings dumps (regular, elevated spoil heaps)",
        "ponds_basins": "settling ponds, water or wet-looking basins",
        "outside_not_mine": "agriculture, villages, natural ground (to confirm what lies just outside)"}
    (OUT / "classes_to_survey.json").write_text(json.dumps(classes, indent=1), encoding="utf-8", newline="\n")
    (OUT / "review_form.json").write_text(json.dumps({
        "state": None, "state_choices": ["historical_map", "draft_interpretation", "remote_sensing_reviewed", "operator_confirmed"],
        "required_for_remote_sensing_reviewed": ["reviewer", "review_date", "imagery_date", "imagery_source", "evidence"],
        "required_for_operator_confirmed": ["operator_contact_role", "confirmation_date", "evidence"],
        "reviewer": None, "review_date": None, "imagery_date": None, "imagery_source": None, "evidence": None,
        "operator_contact_role": None, "confirmation_date": None,
        "segments": [{"segment": r["segment"], "decision": None, "position_error_m": None, "comment": None} for r in rows],
        "decision_choices": ["follows_a_visible_limit", "inside_the_visible_limit", "outside_the_visible_limit", "no_visible_limit", "cannot_decide"],
        "classes": {k: {"seen": None, "comment": None} for k in classes},
        "note": "copy the filled values into boundary/boundary_review_input.json; the code refuses states without the required fields. A person's outline must be marked as a proposal until independently reviewed."},
        indent=1), encoding="utf-8", newline="\n")
    (OUT / "decision_grid.md").write_text(
        "# Grille de décision (revue du périmètre)\n\nPour chaque segment de `boundary_segments_to_check.geojson` (environ 1 km), sur les images datées de `imagery/` :\n\n"
        "| Décision | Quand la choisir |\n|---|---|\n| `follows_a_visible_limit` | le trait suit une limite visible (talus, bord de fosse, clôture, route, changement net de surface) |\n"
        "| `inside_the_visible_limit` | la limite visible est à l'extérieur du trait (la mine déborde) |\n| `outside_the_visible_limit` | la limite visible est à l'intérieur du trait |\n"
        "| `no_visible_limit` | aucune limite visible à cette résolution (20 m) : ne pas deviner |\n| `cannot_decide` | nuages, ombre, imagerie insuffisante |\n\n"
        "Renseigner l'erreur de position estimée en mètres quand elle est lisible. Relever aussi les classes de `classes_to_survey.json`.\n"
        "Les parcelles OSM industrielles hors contour (2020) ont une sémantique non confirmée : les décrire, ne pas les rattacher d'office à la mine.\n", encoding="utf-8", newline="\n")
    (OUT / "README.md").write_text(
        "# Dossier de revue du périmètre — Benguerir OCP\n\n"
        "**État actuel : `historical_map`, revue humaine en attente.** Ce dossier prépare la revue ; il ne contient aucune limite dessinée par l'agent.\n\n"
        f"- `working_outline.geojson` : contour de travail = carte OSM 2020 inchangée ; `imagery/` : {len(images)} scènes Sentinel-2 datées (les plus récentes claires) avec le contour tracé ; `imagery_sources.json` : sources, droits, limites de résolution.\n"
        "- `boundary_segments_to_check.geojson` : segments de ~1 km classés selon le contraste de luminosité de part et d'autre du bord (indice automatique des secteurs où le contour pourrait ne pas suivre une limite visible).\n"
        "- `osm_industrial_parcels_outside_outline_2020.geojson` : parcelles OSM 2020 hors contour, sémantique non confirmée.\n- `classes_to_survey.json`, `decision_grid.md`, `review_form.json`.\n\n"
        "Fichiers : `REVIEWER_PACKAGE.json` liste exactement ce qu'un relecteur recevrait (aucun résultat radar, aucune zone signalée) ; `REQUESTS_TO_OPERATOR.md` est un brouillon pour le porteur du projet (non envoyé).\n\n"
        "Limites : résolution de 20 m (pas d'imagerie très haute résolution locale), aucun relevé de terrain, aucun avis de l'opérateur. Une imagerie plus fine et datée, et un relecteur indépendant, sont nécessaires pour `remote_sensing_reviewed` ; une confirmation écrite d'OCP/UM6P pour `operator_confirmed`. Rien n'a été envoyé à OCP, à l'UM6P ou à un tiers.\n",
        encoding="utf-8", newline="\n")

    # ---- what to ask the operator (prepared, NOT sent), and the exact package a reviewer would receive
    (OUT / "REQUESTS_TO_OPERATOR.md").write_text(
        "# Informations à demander à OCP / UM6P (brouillon — non envoyé)\n\n"
        "**Ne rien envoyer sans l'instruction explicite du porteur du projet.** Ce brouillon ne contient aucun résultat radar ni aucune zone signalée.\n\n"
        "1. Le contour **autorisé / d'exploitation actuel** du site de Benguerir (fichier géoréférencé, CRS, date de validité, conditions de diffusion).\n"
        "2. Les images **datées** disponibles (ortho-photos, drones, imagerie très haute résolution) couvrant le périmètre, avec droits d'usage, à des dates proches des acquisitions NISAR du 17 juin au 15 octobre 2026.\n"
        "3. Le **calendrier des opérations** (décapage, tirs, chargement, remblai, dépôts, bassins) sur les zones que le porteur du projet jugera pertinentes, aux dates de la période.\n"
        "4. **Pluie et arrosage / abattage de poussière** aux dates des acquisitions radar (explication alternative d'une variation de rétrodiffusion).\n"
        "5. La **nature des parcelles industrielles OSM 2020** hors du contour (installations, dépôts, bassins) et la date de leur dernière modification.\n"
        "6. Un **contact** habilité à confirmer par écrit le contour (nécessaire à l'état `operator_confirmed`).\n\n"
        "Usage prévu : revue d'imagerie datée et évaluation exploratoire de changements de surface ; aucune qualification de concession, de production, de danger ou de volume.\n",
        encoding="utf-8", newline="\n")
    import hashlib
    files = sorted(f for f in OUT.rglob("*") if f.is_file() and f.name != "REVIEWER_PACKAGE.json")
    sha = lambda f: hashlib.sha256(f.read_bytes()).hexdigest()  # noqa: E731
    reviewer = [f for f in files if f.name in ("working_outline.geojson", "imagery_sources.json", "boundary_segments_to_check.geojson", "classes_to_survey.json", "decision_grid.md",
                                               "review_form.json", "osm_industrial_parcels_outside_outline_2020.geojson") or f.parent.name == "imagery"]
    (OUT / "REVIEWER_PACKAGE.json").write_text(json.dumps({
        "role_reviewer_receives": [{"path": str(f.relative_to(OUT)).replace("\\", "/"), "sha256": sha(f)} for f in reviewer],
        "role_analyst_only_never_sent": ["../../../../docs/audit/* (reviews)", "cases/benguerir-surface-study/output/study.json", "any radar layer, flag, zone Z1/N* or result",
                                         "REQUESTS_TO_OPERATOR.md (draft for the project owner, not for the reviewer)"],
        "blindness": "the reviewer package contains no radar result, no flagged zone and no study conclusion; the automatic contrast hint uses optical brightness only",
        "state_after_review": "remote_sensing_reviewed only with a real reviewer, date, imagery source and evidence; operator_confirmed only with a real written confirmation",
        "sent_to_anybody": False}, indent=1), encoding="utf-8", newline="\n")
    print(json.dumps({"scenes": [s["item"] for s in scenes], "segments": len(rows), "low_contrast_hints": len(low)}))


if __name__ == "__main__":
    main()
