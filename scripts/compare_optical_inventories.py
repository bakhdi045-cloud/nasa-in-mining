"""Compares the optical inventory of protocol 1.2.0 (kept in a trace folder) with the current one (protocol 1.3.x).

Run: python scripts/compare_optical_inventories.py <old_inventory_dir> <out.md>
Reads <old_inventory_dir>/inventory.json|csv and cases/benguerir-surface-study/optical_inventory/inventory.json|csv.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
NEW = ROOT / "cases" / "benguerir-surface-study" / "optical_inventory"


def main(old_dir: Path, out: Path) -> None:
    oi = json.loads((old_dir / "inventory.json").read_text(encoding="utf-8"))
    ni = json.loads((NEW / "inventory.json").read_text(encoding="utf-8"))
    orows = list(csv.DictReader(open(old_dir / "inventory.csv", encoding="utf-8")))
    nrows = list(csv.DictReader(open(NEW / "inventory.csv", encoding="utf-8")))
    ob = oi["result"]
    nb = {k: v["max_independent_groups"] for k, v in ni["result"]["bounds"].items()}
    o = ["# Comparaison des inventaires optiques : protocole 1.2.0 (avant) → protocole 1.3.1 (après)", "",
         "Généré par `scripts/compare_optical_inventories.py` à partir des deux `inventory.json` / `inventory.csv`.", "",
         "## Bornes de groupes stricts de réserve (3 requis)", "",
         "| Grandeur | Avant (1.2.0) | Après (1.3.1) |", "|---|---:|---:|",
         f"| Disponibilité au catalogue, toute qualité | {ob['strict_reserve_catalogue_availability_ignoring_quality']['max_independent_groups']} | {nb['catalogue_availability']} |",
         f"| Qualité nominale, critères de l'époque (« admissibles ») | {ob['strict_reserve_nominal_any_family']['max_independent_groups']} | — (remplacé par les bornes ci-dessous) |",
         f"| Possible (inconnus et désaccords inclus) | non calculée | {nb['possible_with_unknowns']} |",
         f"| Confirmé (deux acquisitions acceptées par leurs produits) | non calculé | {nb['confirmed']} |", "",
         "## Statuts de qualité par source (lignes de l'inventaire, cadre ≤ 8 j)", "",
         "| Source | Avant : statuts | Après : statuts |", "|---|---|---|"]

    def count(rows, key):
        c: dict = {}
        for r in rows:
            c.setdefault(r["source"], {}).setdefault(r[key], 0)
            c[r["source"]][r[key]] += 1
        return c
    co, cn = count(orows, "quality_status"), count(nrows, "quality_status")
    for src in sorted(set(co) | set(cn)):
        o.append(f"| {src} | {json.dumps(co.get(src, {}), ensure_ascii=False)} | {json.dumps(cn.get(src, {}), ensure_ascii=False)} |")
    o += ["", "## Produits du cadre strict (fenêtres hors développement) dont le statut ou les fractions changent", "",
          "| Produit | Avant (statut, clair périm./témoin) | Après (statut, clair périm./témoin) |", "|---|---|---|"]
    old_by = {}
    for r in orows:
        if r["within_strict"] == "True" and r["development"] == "False":
            old_by[r["product_id"]] = r
    seen = set()
    f = lambda v: "—" if v in (None, "") else f"{float(v):.2f}"  # noqa: E731
    for r in nrows:
        if r["within_strict"] == "True" and r["development"] == "False" and r["product_id"] not in seen:
            seen.add(r["product_id"])
            old = old_by.get(r["product_id"])
            if old is None:
                continue
            a = (old["quality_status"], f(old["clear_study"]), f(old["clear_control"]))
            b = (r["quality_status"], f(r["clear_study"]), f(r["clear_control"]))
            if a != b:
                o.append(f"| `{r['product_id']}` | {a[0]}, {a[1]} / {a[2]} | {b[0]}, {b[1]} / {b[2]} |")
    o += ["", "Les écarts de fractions pour un même produit viennent de la règle (ajout de la neige/glace et de l'aérosol élevé pour HLS, fill compté comme manquant) et de la fenêtre de lecture ; "
          "les nouveaux statuts « ne couvre pas la zone » concernent des produits d'une autre tuile ou d'une autre ligne WRS.", ""]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(o) + "\n", encoding="utf-8", newline="\n")
    print("written", out)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
