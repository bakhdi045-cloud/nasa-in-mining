"""Per radar window with a temporal reference: why a strict (<= 3 d) Sentinel-2 pair exists or not, i.e. what additional dated
imagery an admissible reference plan would need. Computed from study.json; no data is invented.

Run: python scripts/report_optical_needs.py  ->  docs/generated/optical_needs.md
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
s = json.loads((ROOT / "cases" / "benguerir-surface-study" / "output" / "study.json").read_text(encoding="utf-8"))
dev = {w["window_id"] for w in s["windows"] if w["development_window"]}
o = [f"# Besoins en imagerie optique datée — exécution {s['run_id']}", "",
     "Fenêtres de 12 jours ayant une référence temporelle suffisante (HH). Un lot **strict de réserve** exige ≥ 3 fenêtres hors développement, sans scène partagée entre elles ni avec le développement, "
     "avec des scènes à ≤ 3 jours des deux acquisitions radar. Générée par `scripts/report_optical_needs.py`.", "",
     "| Fenêtre radar | Développement | Optique stricte | Optique exploratoire (≤ 8 j) | Raison (scènes les plus proches) |", "|---|---|---|---|---|"]
n_strict_reserve = 0
for w in s["windows"]:
    p = next(x for x in w["pols"] if x["pol"] == "HH")
    if w["status"] != "computed" or p["baseline"]["status"] != "ok":
        continue
    st = next((c for c in w["optical"] if c["mode"] == "strict"), None)
    ex = next((c for c in w["optical"] if c["mode"] == "exploratory"), None)
    ok_strict = st and st["status"] == "ok"
    n_strict_reserve += bool(ok_strict and w["window_id"] not in dev)
    o.append(f"| {w['before_date']} → {w['after_date']} ({w['direction']}) | {'oui' if w['window_id'] in dev else ''} | {'oui' if ok_strict else (st or {}).get('status', '—')} | "
             f"{'oui' if ex and ex['status'] == 'ok' else (ex or {}).get('status', '—')} | {'' if ok_strict else ((st or {}).get('reason') or '')[:230]} |")
o += ["", f"Fenêtres de référence suffisante avec une paire stricte hors développement : **{n_strict_reserve}** (3 groupes indépendants requis).", ""]
(ROOT / "docs" / "generated" / "optical_needs.md").write_text("\n".join(o) + "\n", encoding="utf-8", newline="\n")
print("written docs/generated/optical_needs.md", n_strict_reserve)
