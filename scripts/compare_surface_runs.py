"""Scientific diff between two surface-study runs (study.json), computed, never typed by hand.

    python scripts/compare_surface_runs.py --old <old study.json> --new <new study.json> --out <dir>

Writes comparison.json and COMPARISON.md: calculable windows and their reference, coverage, descriptive deltas, flagged
surfaces and ratios with intervals, zone conclusions (Z1, N*), reference/evaluation counts and the output files whose hashes
changed. Differences are listed; their causes are explained in the agent report, not guessed here.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def hh(w):
    return next(p for p in w["pols"] if p["pol"] == "HH")


def val(m):
    return None if m is None else m.get("value")


def f(v, d=3):
    return "—" if v is None else f"{v:.{d}f}"


def window_row(w):
    p = hh(w)
    fl = p["flags"]
    st = next((z for z in p["zones"] if z["zone_id"] == "study"), None)
    u = fl and fl["ratio"].get("uncertainty")
    return {"status": w["status"], "baseline": p["baseline"]["status"], "n_pairs": p["baseline"]["n_pairs"], "method": p["baseline"].get("method"),
            "study_observed_fraction": val(st["observed_fraction"]) if st else None, "study_aggregate_db": val(st["aggregate_db"]) if st else None,
            "study_minus_control_db": val(p["study_minus_control_db"]),
            "study_flag_fraction": fl and val(fl["study_fraction"]), "control_flag_fraction": fl and val(fl["control_fraction"]),
            "ratio": fl and val(fl["ratio"]), "ratio_ci": [u["low"], u["high"]] if u and u.get("kind") == "block_bootstrap_interval" else None,
            "flagged_km2": fl and val(fl["study_flagged_area_km2"]), "darker_km2": fl and val(fl["darker_area_km2"]), "brighter_km2": fl and val(fl["brighter_area_km2"]),
            "sigma_db": val(p["baseline"].get("sigma_db")) if p["baseline"].get("sigma_db") else None,
            "alternatives": {a["method"]: {"status": a["baseline"]["status"], "n_pairs": a["baseline"]["n_pairs"],
                                           "ratio": a["flags"] and val(a["flags"]["ratio"])} for a in p.get("alternatives", [])}}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--old", type=Path, required=True)
    ap.add_argument("--new", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    old, new = json.loads(a.old.read_text(encoding="utf-8")), json.loads(a.new.read_text(encoding="utf-8"))
    ow = {w["window_id"]: window_row(w) for w in old["windows"]}
    nw = {w["window_id"]: window_row(w) for w in new["windows"]}
    out = {"old_run": old["run_id"], "new_run": new["run_id"], "old_schema": old["schema_version"], "new_schema": new["schema_version"],
           "old_protocol": [old["protocol"]["version"], old["protocol"]["sha256"]], "new_protocol": [new["protocol"]["version"], new["protocol"]["sha256"]],
           "windows": {}, "zones": {}, "references": {}, "optical": {}, "outputs": {}}
    md = [f"# Comparaison scientifique {old['run_id']} → {new['run_id']}", "", "Générée par `scripts/compare_surface_runs.py` à partir des deux `study.json`.", "",
          f"- Contrat {old['schema_version']} → {new['schema_version']} ; protocole {old['protocol']['version']} → {new['protocol']['version']}.", ""]
    md += ["## Fenêtres (HH)", "", "| Fenêtre | Réf. avant | Réf. après | Δ périm.−témoin avant → après (dB) | Fraction signalée avant → après | Rapport avant → après | Surface signalée (km²) avant → après | Couverture périm. avant → après |",
           "|---|---|---|---|---|---|---|---|"]
    n_cal_old = n_cal_new = 0
    for wid in ow:
        o, n = ow[wid], nw.get(wid)
        out["windows"][wid] = {"old": o, "new": n}
        if n is None:
            md.append(f"| {wid} | {o['baseline']} | absente | | | | | |")
            continue
        n_cal_old += o["baseline"] == "ok"
        n_cal_new += n["baseline"] == "ok"
        ci = lambda r: "" if not r["ratio_ci"] else f" [{f(r['ratio_ci'][0], 2)};{f(r['ratio_ci'][1], 2)}]"  # noqa: E731
        md.append(f"| {wid[5:-7]} | {o['baseline']} ({o['n_pairs']}) | {n['baseline']} ({n['n_pairs']}) | {f(o['study_minus_control_db'])} → {f(n['study_minus_control_db'])} | "
                  f"{f(o['study_flag_fraction'], 4)} → {f(n['study_flag_fraction'], 4)} | {f(o['ratio'], 2)}{ci(o)} → {f(n['ratio'], 2)}{ci(n)} | "
                  f"{f(o['flagged_km2'], 3)} → {f(n['flagged_km2'], 3)} | {f(o['study_observed_fraction'], 4)} → {f(n['study_observed_fraction'], 4)} |")
    md += ["", f"Fenêtres avec référence suffisante (HH) : {n_cal_old} → {n_cal_new}.", ""]
    out["windows_with_reference"] = {"old": n_cal_old, "new": n_cal_new}
    # previous method recomputed in the new run (named comparison)
    md += ["## Méthode précédente (v1.0.0) recalculée avec la nouvelle agrégation native", "", "| Fenêtre | Rapport v1 ancien run | Rapport v1 nouveau run | Couples v1 (nouveau) |", "|---|---|---|---|"]
    for wid, n in nw.items():
        v1 = n["alternatives"].get("v1_shared_among_references")
        if v1:
            md.append(f"| {wid[5:-7]} | {f(ow[wid]['ratio'], 3) if wid in ow else '—'} | {f(v1['ratio'], 3)} | {v1['n_pairs']} ({v1['status']}) |")
    md += ["", "## Zones", "", "| Zone | Radar avant | Radar après | Fenêtres élevées avant → après | Fraction médiane avant → après | Optique avant → après |", "|---|---|---|---|---|---|"]
    oz = {c["zone_id"]: c for c in old["conclusions"]}
    nz = {c["zone_id"]: c for c in new["conclusions"]}
    for zid in sorted(set(oz) | set(nz)):
        o, n = oz.get(zid), nz.get(zid)
        out["zones"][zid] = {"old": o and {k: o[k] for k in ("radar_variation", "radar_params", "optical_visible_change", "optical_params", "area_km2")},
                             "new": n and {k: n[k] for k in ("radar_variation", "radar_params", "optical_visible_change", "optical_params", "area_km2")}}
        g = lambda c, k: None if c is None else c["radar_params"].get(k)  # noqa: E731
        md.append(f"| {zid} | {o and o['radar_variation']} | {n and n['radar_variation']} | {g(o, 'n_windows_elevated')}/{g(o, 'n_windows_with_baseline')} → {g(n, 'n_windows_elevated')}/{g(n, 'n_windows_with_baseline')} | "
                  f"{f(g(o, 'median_flagged_fraction'), 4)} → {f(g(n, 'median_flagged_fraction'), 4)} | {o and o['optical_visible_change']} → {n and n['optical_visible_change']} |")
    ro, rn = old["references"], new["references"]
    out["references"] = {"old": {"status": ro["status"], "n_units_sampled": ro["n_units_sampled"], "n_annotated": ro["n_annotated"]},
                         "new": {"status": rn["status"], "n_units_sampled": rn["n_units_sampled"], "n_annotated": rn["n_annotated"],
                                 "lots": [{k: l[k] for k in ("lot_id", "can_support_validation", "n_windows", "n_groups", "n_sites", "n_units_sampled", "frame_sizes", "status", "missing")} for l in rn.get("lots", [])]}}
    md += ["", "## Échantillon de références", "", f"- Avant : {sum(ro['n_units_sampled'].values())} unités ({ro['n_units_sampled']}), statut {ro['status']}.",
           f"- Après : {sum(rn['n_units_sampled'].values())} unités ({rn['n_units_sampled']}), statut {rn['status']}.", "",
           "| Lot | Peut étayer une validation | Fenêtres | Groupes | Sites | Unités tirées | Manque |", "|---|---|---:|---:|---:|---|---|"]
    for l in rn.get("lots", []):
        md.append(f"| {l['lot_id']} | {l['can_support_validation']} | {l['n_windows']} | {l['n_groups']} | {l['n_sites']} | {sum(l['n_units_sampled'].values())} | {'; '.join(l['missing'])} |")
    eo = {e["mode"]: (e["n_radar_comparisons"], e["n_unique_optical_pairs"], e["n_groups_ci_above_1"]) for e in old["evidence"]["optical"]}
    en = {e["mode"]: (e["n_radar_comparisons"], e["n_unique_optical_pairs"], e["n_groups_ci_above_1"]) for e in new["evidence"]["optical"]}
    out["optical"] = {"old": eo, "new": en}
    md += ["", "## Appui optique (comparaisons, couples distincts, couples avec IC > 1)", "", f"- Avant : {eo}", f"- Après : {en}", ""]
    oo = {o["path"]: o["sha256"] for o in old["manifest"]["outputs"]}
    no = {o["path"]: o["sha256"] for o in new["manifest"]["outputs"]}
    changed = sorted(k for k in oo if k in no and oo[k] != no[k])
    only_old, only_new = sorted(set(oo) - set(no)), sorted(set(no) - set(oo))
    out["outputs"] = {"old": len(oo), "new": len(no), "unchanged": sum(1 for k in oo if no.get(k) == oo[k]), "changed": len(changed), "only_old": len(only_old), "only_new": len(only_new),
                      "changed_examples": changed[:12]}
    md += ["## Fichiers de sortie", "", f"- Avant {len(oo)}, après {len(no)} ; identiques : {out['outputs']['unchanged']} ; modifiés : {len(changed)} ; retirés : {len(only_old)} ; ajoutés : {len(only_new)}.", ""]
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "comparison.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8", newline="\n")
    (a.out / "COMPARISON.md").write_text("\n".join(md) + "\n", encoding="utf-8", newline="\n")
    print("written", a.out)


if __name__ == "__main__":
    main()
