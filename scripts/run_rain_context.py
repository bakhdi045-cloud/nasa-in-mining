"""Priority 3 (amendment 1.0.1): rain before each of the 46 T154 acquisitions and co-variation of the study and the control sectors.

Inputs: NASA POWER daily IMERG (UTC) raw responses, the T154 acquisition table (UTC times), the radar series of the published
robustness run. Output: cases/benguerir-opera-robustness/pluie/ (CSV, figure, manifest).  Run: python scripts/run_rain_context.py
"""
from __future__ import annotations

import csv
from datetime import date, datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / "cases/benguerir-opera-robustness"
ACQ = ROOT / "docs/agent-history/20261118T233153Z-opera-history/tables/acquisitions.csv"
SECTORS = ("N", "NE", "E", "SE", "S", "SW", "W", "NW")
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "svg.fonttype": "none", "svg.hashsalt": "benguerir"})


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load_rain():
    prov = json.loads((CASE / "inputs/power_provenance.json").read_text(encoding="utf-8"))
    series = {}
    for pt in prov["points"]:
        path = ROOT / pt["file"]
        if sha(path) != pt["sha256"]:
            raise ValueError(f"rain file changed: {path}")
        d = json.loads(path.read_text(encoding="utf-8"))
        if d["parameters"]["IMERG_PRECTOT"]["units"] != "mm/day" or d["header"]["time_standard"] != "UTC":
            raise ValueError("unexpected units or time standard")
        fill = d["header"]["fill_value"]
        series[(pt["lat"], pt["lon"], pt["main"])] = {date(int(k[:4]), int(k[4:6]), int(k[6:])): (None if v == fill else float(v))
                                                      for k, v in d["properties"]["parameter"]["IMERG_PRECTOT"].items()}
    return prov, series


def window_sum(s: dict, day: date, n: int):
    vals = [s.get(day - timedelta(days=i)) for i in range(1, n + 1)]
    missing = sum(v is None for v in vals)
    return (None if missing else round(sum(vals), 3)), missing


def run(out: Path, run_id: str) -> dict:
    prov, rain = load_rain()
    main = next(v for k, v in rain.items() if k[2])
    acq = {r["date_utc"]: r for r in csv.DictReader(open(ACQ, encoding="utf-8-sig")) if r["relative_orbit"] == "T154" and r["platform"] == "Sentinel-1A" and r["season"] == "JJA"}
    radar = list(csv.DictReader(open(CASE / "output/radar_series.csv", encoding="utf-8")))
    dates = sorted({r["date"] for r in radar})
    if len(dates) != 46 or any(d not in acq for d in dates):
        raise ValueError("the 46 radar dates are not all in the acquisition table")
    rows = []
    for d in dates:
        day = date.fromisoformat(d)
        r72, m72 = window_sum(main, day, 3)
        r7, m7 = window_sum(main, day, 7)
        nb = [window_sum(v, day, 3)[0] for v in rain.values()]
        nb7 = [window_sum(v, day, 7)[0] for v in rain.values()]
        rows.append({"date": d, "acquisition_utc": acq[d]["first_burst_utc"], "rain_72h_mm": r72, "rain_7d_mm": r7, "missing_days_72h": m72, "missing_days_7d": m7,
                     "rain_72h_mm_3x3_mean": None if None in nb else round(float(np.mean(nb)), 3), "rain_7d_mm_3x3_mean": None if None in nb7 else round(float(np.mean(nb7)), 3),
                     "rain_day_of_acquisition_mm_not_counted": main.get(day),
                     "window_note": "complete UTC days D-3..D-1 / D-7..D-1; ends 00:00 UTC of the acquisition day (about 6.5 h before the passage)"})
    # co-variation between consecutive acquisitions of a summer (protocol rule)
    cov = []
    for pol in ("VV", "VH"):
        sel = {r["date"]: r for r in radar if r["polarization"] == pol}
        for a, b in zip(dates, dates[1:]):
            if a[:4] != b[:4]:
                continue
            ra, rb = sel[a], sel[b]
            ds = float(rb["study_median_db"]) - float(ra["study_median_db"])
            dsec = [float(rb[f"sector_{k}_median_db"]) - float(ra[f"sector_{k}_median_db"]) for k in SECTORS if rb[f"sector_{k}_median_db"] not in ("", None)]
            same = sum(1 for v in dsec if abs(v) >= 0.5 and np.sign(v) == np.sign(ds))
            if abs(ds) >= 0.5 and same >= 6:
                cls = "ensemble"
            elif abs(ds) >= 0.5 and float(np.median(np.abs(dsec))) < 0.25:
                cls = "localisée"
            else:
                cls = "mixte ou faible"
            rr = next(x for x in rows if x["date"] == b)
            cov.append({"polarization": pol, "from": a, "to": b, "study_change_db": round(ds, 3), "matched_control_change_db": round(float(rb["matched_control_median_db"]) - float(ra["matched_control_median_db"]), 3),
                        "sectors_same_direction_ge_0_5db": same, "sectors_median_abs_change_db": round(float(np.median(np.abs(dsec))), 3), "class": cls,
                        "rain_72h_mm_before_to": rr["rain_72h_mm"], "rain_7d_mm_before_to": rr["rain_7d_mm"]})
    with open(out / "pluie_acquisitions.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader(); w.writerows(rows)
    with open(out / "covariation.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(cov[0]), lineterminator="\n")
        w.writeheader(); w.writerows(cov)
    # figure: one row per summer; daily rain bars, VV and VH study / matched control medians
    years = sorted({d[:4] for d in dates})
    fig, axes = plt.subplots(len(years), 1, figsize=(10.5, 2.0 * len(years) + 0.8), sharey=False)
    for ax, y in zip(axes, years):
        ds_ = [d for d in dates if d[:4] == y]
        d0, d1 = date.fromisoformat(ds_[0]) - timedelta(days=8), date.fromisoformat(ds_[-1]) + timedelta(days=1)
        days = [d0 + timedelta(days=i) for i in range((d1 - d0).days)]
        ax2 = ax.twinx()
        ax2.bar(days, [main.get(d) or 0 for d in days], color="#7fb3c9", width=0.9, label="Pluie quotidienne IMERG (mm, jour UTC)")
        ax2.set_ylim(0, max(10, max((main.get(d) or 0) for d in days) * 1.15))
        ax2.set_ylabel("mm/j", color="#3d7c99")
        for pol, ls in (("VV", "-"), ("VH", "--")):
            sel = [r for r in radar if r["polarization"] == pol and r["year"] == y]
            x = [date.fromisoformat(r["date"]) for r in sel]
            ax.plot(x, [float(r["study_median_db"]) for r in sel], ls, color="#c2352b", marker="o", ms=3, label=f"Emprise {pol}")
            ax.plot(x, [float(r["matched_control_median_db"]) for r in sel], ls, color="#154f72", marker="s", ms=3, label=f"Témoins appariés {pol}")
        for c in cov:
            if c["to"][:4] == y and c["polarization"] == "VV" and c["class"] != "mixte ou faible":
                ax.annotate("ensemble" if c["class"] == "ensemble" else "localisée", (date.fromisoformat(c["to"]), 0), xytext=(0, 14), textcoords="offset points",
                            ha="center", fontsize=7, color="#202b37", arrowprops={"arrowstyle": "-", "color": "#9aa5ab"})
        ax.axhline(0, color="#9aa5ab", lw=0.8)
        ax.set_zorder(ax2.get_zorder() + 1)
        ax.patch.set_visible(False)
        ax.set_ylabel(f"Été {y}\nΔ médiane (dB)")
    h1, l1 = axes[0].get_legend_handles_labels()
    from matplotlib.patches import Patch
    fig.legend(h1 + [Patch(color="#7fb3c9")], l1 + ["Pluie quotidienne IMERG (mm, jour UTC)"], loc="lower center", ncol=5, fontsize=8, frameon=False)
    fig.suptitle("Pluie IMERG (NASA POWER, quotidienne UTC, cellule 0,1°) et médiane de la variation radar T154 par rapport au début d'été (VV, VH)\n"
                 "Étiquettes VV : « ensemble » = emprise et ≥ 6 secteurs varient dans le même sens ; « localisée » = l'emprise seule varie", fontsize=9.5)
    fig.tight_layout(rect=(0, 0.04, 1, 0.96))
    fig.savefig(out / "figure_pluie_radar.png", dpi=140, metadata={"Software": "matplotlib"})
    fig.savefig(out / "figure_pluie_radar.svg", metadata={"Date": None})
    plt.close(fig)
    counts = {}
    for c in cov:
        counts.setdefault(c["polarization"], {}).setdefault(c["class"], 0)
        counts[c["polarization"]][c["class"]] += 1
    summary = {"run_id": run_id, "source": "NASA POWER daily IMERG_PRECTOT (UTC), amendment 1.0.1", "rain_points": len(rain),
               "acquisitions": len(rows), "missing_values_72h": sum(r["missing_days_72h"] for r in rows), "missing_values_7d": sum(r["missing_days_7d"] for r in rows),
               "rain_72h_mm_range": [min(r["rain_72h_mm"] for r in rows), max(r["rain_72h_mm"] for r in rows)],
               "acquisitions_with_72h_rain_ge_1mm": [r["date"] for r in rows if r["rain_72h_mm"] >= 1], "covariation_counts": counts,
               "covariation_together": [(c["polarization"], c["to"]) for c in cov if c["class"] == "ensemble"],
               "covariation_localised": [(c["polarization"], c["to"]) for c in cov if c["class"] == "localisée"]}
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    return summary


def main() -> None:
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    out = CASE / "runs" / f"pluie_{run_id}"
    out.mkdir(parents=True)
    summary = run(out, run_id)
    files = ["scripts/run_rain_context.py", "cases/benguerir-opera-robustness/protocol_amendment_1.0.1.json"]
    code = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    dirty = bool(subprocess.check_output(["git", "status", "--porcelain", "--", *files], cwd=ROOT, text=True).strip())
    ins = [CASE / "inputs/power_provenance.json", ACQ, CASE / "output/radar_series.csv", CASE / "output/manifest.json"]
    (out / "manifest.json").write_text(json.dumps({"run_id": run_id, "code_commit": code, "code_dirty": dirty, "code": [{"path": f, "sha256": sha(ROOT / f)} for f in files],
                                                    "inputs": [{"path": p.relative_to(ROOT).as_posix(), "sha256": sha(p)} for p in ins],
                                                    "outputs": [{"path": p.name, "sha256": sha(p)} for p in sorted(out.iterdir()) if p.name != "manifest.json"]}, indent=1),
                                        encoding="utf-8", newline="\n")
    target = CASE / "pluie"
    if not target.exists():
        shutil.copytree(out, target)
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
