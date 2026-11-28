"""Evolution maps for long-term mine planning, derived from the published yearly class maps (no new learning).

Amendments: cases/benguerir-suivi-surfaces/amendement-1.0.2.json (evolution outputs), 1.0.3 (summers 2015–2017) and 1.0.4
(opening confirmed over two observed summers, shared with run_suivi_surfaces.py through nasa_in_mining.mining.cumul). Reads cases/benguerir-suivi-surfaces/output/classes-YYYY.tif
and domaine.geojson, writes output/evolution/ with its own manifest that references the class maps by SHA-256.

Run from the repository root:  .venv/Scripts/python.exe scripts/render_suivi_evolution.py
"""
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import rasterio
from PIL import Image
from rasterio.features import geometry_mask
from shapely.geometry import shape

ROOT = Path(__file__).resolve().parents[1]
import sys
sys.path.insert(0, str(ROOT / "src"))
from nasa_in_mining.mining.export import write_geotiff  # noqa: E402
from nasa_in_mining.mining.cumul import confirmed_opening, first_detection_last_summer  # noqa: E402

CASE = ROOT / "cases/benguerir-suivi-surfaces"
OUT = CASE / "output"
# sequential ramp for years (one blue hue, light to dark, contrasting with the ochre ground); first year = already exploited (grey)
GREY = "#8d969a"
BLUES = ["#c6dbef", "#9ecae1", "#6baed6", "#4292c6", "#2171b5", "#08519c", "#08306b", "#041f4a"]


def year_colors(n):
    """Grey for the first year, then n - 1 blues spread evenly along the ramp (linear in RGB between its stops)."""
    stops = np.array([[int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in BLUES], float)
    out = [GREY]
    for t in np.linspace(0, len(BLUES) - 1, n - 1) if n > 2 else [0.0][: n - 1]:
        i = min(int(t), len(BLUES) - 2)
        c = stops[i] + (t - i) * (stops[i + 1] - stops[i])
        out.append("#" + "".join(f"{int(round(v)):02x}" for v in c))
    return out


# same hue per quantity as the curves of the interface (palette checked with the dataviz validator)
CHANGE = {1: ("Ouverture", "#2a78d6"), 2: ("Mise en résidus", "#eb6834"), 3: ("Nivellement ou décapage", "#1baf7a"),
          4: ("Retour à « hors exploitation »", "#7a7f82"), 5: ("Installations nouvelles", "#6250d6")}
DISPLAY = {2: "#1baf7a", 3: "#eb6834", 4: "#6250d6"}   # surface remaniée lisse, résidus, installations
MASKED_CLASS_2 = "#b8b0a3"   # amendment 1.0.6: class 2 of a masked summer, "surface minière, type non publié"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def rgba(hexcolor: str, alpha: int = 230):
    h = hexcolor.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (alpha,)


def main():
    summary = json.loads((OUT / "resume.json").read_text(encoding="utf-8"))
    # publication rule decided after the result (amendment 1.0.6): masked summers and change types
    pub_path = OUT / "publication.json"
    publication = json.loads(pub_path.read_text(encoding="utf-8")) if pub_path.exists() else None
    if publication and publication["run_id"] != summary["run_id"]:
        raise SystemExit("publication.json ne correspond pas au calcul publié")
    masked_years = set(publication["masque"]["annees"]) if publication else set()
    masked_transitions = set(publication["masque"]["transitions"]) if publication else set()
    masked_types = set(publication["masque"]["types_de_changement"]) if publication else set()
    years = summary["annees"]
    first = years[0]
    # fallback of amendment 1.0.4: the cumulative footprint (and the opening map) starts later than the series
    start = (summary.get("repli") or {}).get("debut_cumul", first)
    cum_years = [y for y in years if y >= start]
    open_colors, residue_colors = year_colors(len(cum_years)), year_colors(len(years))
    srcs = {y: OUT / f"classes-{y}.tif" for y in years}
    with rasterio.open(srcs[first]) as ds:
        transform, shape_ = ds.transform, (ds.height, ds.width)
    classes = {y: rasterio.open(p).read(1) for y, p in srcs.items()}
    dom_geojson = json.loads((OUT / "domaine.geojson").read_text(encoding="utf-8"))
    dom = ~geometry_mask([shape(dom_geojson["features"][0]["geometry"])], out_shape=shape_, transform=transform)
    cell_ha = summary["grille"]["pas_m"] ** 2 / 10_000

    tmp = OUT / "evolution.pending"
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir()

    # opening year (confirmed over two observed summers, amendment 1.0.4) and first residue year (0 = never), in the counting domain
    observed = {y: (classes[y] > 0) & dom for y in years}
    opening = confirmed_opening({y: classes[y] for y in cum_years}, {y: observed[y] for y in cum_years})
    pending = first_detection_last_summer({y: classes[y] for y in cum_years}, {y: observed[y] for y in cum_years})
    residue = np.zeros(shape_, "uint16")
    for y in years:
        residue[(residue == 0) & observed[y] & (classes[y] == 3)] = y
    write_geotiff(tmp / "ouverture-a-confirmer.tif", pending.astype("uint8"), transform, 32629, nodata=None,
                  tags={"definition": f"classé 2 ou 3 pour la première fois à l'été {years[-1]}, à confirmer", "run_classes": summary["run_id"]})
    for name, arr, definition, ys, colors in (
            ("annee-ouverture", opening, f"premier été d'une ouverture confirmée l'été observé suivant, à partir de {start}", cum_years, open_colors),
            ("annee-residus", residue, "premier été classé résidus", years, residue_colors)):
        write_geotiff(tmp / f"{name}.tif", arr, transform, 32629, nodata=0, tags={"definition": definition, "run_classes": summary["run_id"]})
        img = np.zeros((*shape_, 4), "uint8")
        for i, y in enumerate(ys):
            img[arr == y] = rgba(colors[i])
        if name == "annee-ouverture":                  # openings of the last summer, still to be confirmed, in its colour
            img[pending] = rgba(colors[-1])
        Image.fromarray(img).save(tmp / f"{name}.png", optimize=True)

    # display copies of the yearly class maps in the colours of the curves (the published class maps are unchanged)
    for y in years:
        img = np.zeros((*shape_, 4), "uint8")
        for k, color in DISPLAY.items():
            img[classes[y] == k] = rgba(MASKED_CLASS_2 if (k == 2 and y in masked_years) else color, 225)
        Image.fromarray(img).save(tmp / f"affichage-classes-{y}.png", optimize=True)

    rows = []
    for prev, y in zip(years, years[1:]):
        a, b = classes[prev], classes[y]
        both = (a > 0) & (b > 0) & dom
        ch = np.zeros(shape_, "uint8")
        ch[both & (a == 1) & np.isin(b, (2, 3))] = 1
        ch[both & (a == 2) & (b == 3)] = 2
        ch[both & (a == 3) & (b == 2)] = 3
        ch[both & np.isin(a, (2, 3)) & (b == 1)] = 4
        ch[both & (a != 4) & (b == 4)] = 5
        hidden = masked_types if y in masked_transitions else set()
        for k in hidden:                                # not published (amendment 1.0.6): neither mapped nor counted
            ch[ch == k] = 0
        write_geotiff(tmp / f"changements-{y}.tif", ch, transform, 32629, nodata=None,
                      tags={"classes": json.dumps({k: v[0] for k, v in CHANGE.items()}, ensure_ascii=False), "de": prev, "a": y})
        img = np.zeros((*shape_, 4), "uint8")
        for k, (_, color) in CHANGE.items():
            if k in hidden:
                continue
            img[ch == k] = rgba(color, 240)
            one = np.zeros((*shape_, 4), "uint8")      # one image per change type, so that each can be shown or hidden
            one[ch == k] = rgba(color, 240)
            Image.fromarray(one).save(tmp / f"changements-{y}-{k}.png", optimize=True)
        Image.fromarray(img).save(tmp / f"changements-{y}.png", optimize=True)
        row = {"de": prev, "a": y, "observe_deux_etes_ha": float(both.sum() * cell_ha)}
        for k, (label, _) in CHANGE.items():
            row[f"t{k}_ha"] = None if k in hidden else float((ch == k).sum() * cell_ha)
        row["ouverture_annee_ha"] = None if y <= start or y == years[-1] else float((opening == y).sum() * cell_ha)
        rows.append(row)

    # consistency with the published indicator: area opened in year y == nouvelle_exploitee_ha
    published = {r["annee"]: r["nouvelle_exploitee_ha"] for r in summary["surfaces"]}
    for r in rows:
        if (r["ouverture_annee_ha"] is None) != (published[r["a"]] is None) or (
                r["ouverture_annee_ha"] is not None and abs(r["ouverture_annee_ha"] - published[r["a"]]) > 1e-6):
            raise SystemExit(f"incohérence avec resume.json pour {r['a']}")
    if abs(float(pending.sum() * cell_ha) - summary["a_confirmer"]["surface_ha"]) > 1e-6:
        raise SystemExit("incohérence de l'ouverture à confirmer")
    already = float((opening == start).sum() * cell_ha)
    if abs(already - next(r for r in summary["surfaces"] if r["annee"] == start)["exploitee_cumulee_ha"]) > 1e-6:
        raise SystemExit("incohérence de l'empreinte initiale")

    cols = list(rows[0])
    with (tmp / "evolution.csv").open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(",".join(cols) + "\n")
        for r in rows:
            fh.write(",".join("" if r[c] is None else f"{r[c]:.4f}" if isinstance(r[c], float) else str(r[c]) for c in cols) + "\n")
    legend = {"annees": years, "debut_cumul": start, "masque": publication["masque"] if publication else None,
              "couleur_classe_2_masquee": MASKED_CLASS_2, "annees_ouverture": cum_years, "couleurs_annees": open_colors,
              "couleurs_annees_residus": residue_colors, "couleurs_classes": {str(k): v for k, v in DISPLAY.items()},
              "changements": {str(k): {"nom": v[0], "couleur": v[1]} for k, v in CHANGE.items()},
              "deja_exploite_ha": already, "a_confirmer_ha": float(pending.sum() * cell_ha),
              "regle_ouverture": "ouverture confirmée : classes 2 ou 3 l'été y et au prochain été observé (amendement 1.0.4)", "transitions": rows}
    (tmp / "evolution.json").write_text(json.dumps(legend, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    me = Path(__file__).resolve()
    manifest = {
        "derive_de": summary["run_id"],
        "amendement_sha256": sha(CASE / "amendement-1.0.2.json"),
        "amendements_sha256": {v: sha(CASE / f"amendement-{v}.json") for v in ("1.0.2", "1.0.3", "1.0.4")},
        "code": {"path": str(me.relative_to(ROOT)).replace("\\", "/"), "sha256": sha(me)},
        "code_partage": {"path": "src/nasa_in_mining/mining/cumul.py", "sha256": sha(ROOT / "src/nasa_in_mining/mining/cumul.py")},
        "code_commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip(),
        "inputs": {p.name: sha(p) for p in list(srcs.values()) + [OUT / "domaine.geojson", OUT / "resume.json"] + ([pub_path] if publication else [])},
        "outputs": {p.name: sha(p) for p in sorted(tmp.iterdir()) if p.is_file()},
    }
    (tmp / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    final = OUT / "evolution"
    if final.exists():
        shutil.rmtree(final)
    tmp.rename(final)
    print(json.dumps({"derive_de": summary["run_id"], "fichiers": len(manifest["outputs"]), "deja_exploite_ha": round(already, 2)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
