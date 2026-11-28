"""Publish a monitoring calculation kept in runs/ under a decision taken after its result (amendment 1.0.6).

The run is copied unchanged into cases/benguerir-suivi-surfaces/output/ (its manifest stays valid); the publication rule
(which quantities are masked, why, who decided) is written next to it in output/publication.json, which the interface
and the evolution maps read. Run scripts/render_suivi_evolution.py afterwards.

Run from the repository root:  .venv/Scripts/python.exe scripts/publish_suivi_run.py 20261128T190229003129Z --amendement 1.0.6
"""
import argparse
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / "cases/benguerir-suivi-surfaces"
OUT = CASE / "output"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run_id")
    ap.add_argument("--amendement", required=True)
    args = ap.parse_args()
    run = CASE / "runs" / args.run_id
    amendment_path = CASE / f"amendement-{args.amendement}.json"
    amendment = json.loads(amendment_path.read_text(encoding="utf-8"))
    if args.run_id not in amendment["objet"]:
        raise SystemExit(f"l'amendement {args.amendement} ne vise pas le calcul {args.run_id}")
    manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    if manifest["run_id"] != args.run_id or manifest["code_dirty"]:
        raise SystemExit("calcul incohérent ou produit avec du code non commité")
    for name, digest in manifest["outputs"].items():
        if sha(run / name) != digest:
            raise SystemExit(f"fichier du calcul modifié : {name}")
    summary = json.loads((run / "resume.json").read_text(encoding="utf-8"))
    masked = amendment["masquage"]["annees"]
    publication = {
        "run_id": args.run_id, "amendement": args.amendement, "amendement_sha256": sha(amendment_path),
        "nature": amendment["nature"], "decideur": amendment["decideur"], "raison": amendment["raison"],
        "criteres_du_calcul": summary.get("criteres"),
        "masque": {"annees": masked, "grandeurs": ["remaniee_lisse_ha", "classe_2_ha"],
                   # transitions (identified by their second summer) that touch a masked summer
                   "types_de_changement": [2, 3], "transitions": [y for y in summary["annees"][1:] if y in masked or y - 1 in masked]},
        "avertissements": amendment["avertissements"],
        "code_commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip(),
    }
    tmp = OUT.with_name("output.pending")
    if tmp.exists():
        shutil.rmtree(tmp)
    shutil.copytree(run, tmp)
    (tmp / "publication.json").write_text(json.dumps(publication, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    if OUT.exists():
        shutil.rmtree(OUT)                 # the evolution maps are rebuilt by render_suivi_evolution.py
    tmp.rename(OUT)
    print(json.dumps({"publie": args.run_id, "amendement": args.amendement, "fichiers": len(manifest["outputs"]),
                      "masque": publication["masque"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
