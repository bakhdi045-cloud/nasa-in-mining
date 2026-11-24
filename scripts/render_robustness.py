"""Figures and map of the robustness run (French labels). Called by run_opera_robustness.py; reads only the computed results."""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import ListedColormap  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
import numpy as np  # noqa: E402

SECTORS = ("N", "NE", "E", "SE", "S", "SW", "W", "NW")
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "svg.fonttype": "none", "svg.hashsalt": "benguerir"})
META = {"Creator": "nasa-in-mining", "Date": None}


def figure_six_summers(rows: list[dict], out: Path) -> None:
    years = sorted({r["year"] for r in rows})
    fig, axes = plt.subplots(len(years), 2, figsize=(10.5, 1.35 * len(years) + 1.4), sharex="col", sharey=True)
    for ci, pol in enumerate(("VV", "VH")):
        sel = [r for r in rows if r["polarization"] == pol and r["threshold_db"] == 2.0]
        allv = [v for r in sel for v in (r["difference_pp"], r["ci95_low_pp_1km"], r["ci95_high_pp_1km"], r["ci95_low_pp_2km"], r["ci95_high_pp_2km"]) if v is not None]
        lim = max(abs(min(allv)), abs(max(allv))) * 1.12
        for ri, y in enumerate(years):
            ax = axes[ri, ci]
            ax.axvline(0, color="#202b37", lw=1)
            m = next(r for r in sel if r["year"] == y and r["comparison"] == "témoins appariés")
            sectors = [r["difference_pp"] for r in sel if r["year"] == y and r["comparison"].startswith("secteur")]
            hist = next(r for r in sel if r["year"] == y and r["comparison"] == "témoin historique filtré")
            ax.scatter(sectors, [0.32] * len(sectors), s=14, color="#9aa5ab", marker="|", label="Secteur témoin seul (repondéré)" if ri == 0 else None, zorder=2)
            ax.plot([m["ci95_low_pp_2km"], m["ci95_high_pp_2km"]], [0, 0], color="#7fb3c9", lw=7, solid_capstyle="butt", label="IC 95 % (blocs 2 km)" if ri == 0 else None, zorder=2)
            ax.plot([m["ci95_low_pp_1km"], m["ci95_high_pp_1km"]], [0, 0], color="#154f72", lw=3, solid_capstyle="butt", label="IC 95 % (blocs 1 km)" if ri == 0 else None, zorder=3)
            ax.scatter([m["difference_pp"]], [0], s=34, color="#c2352b", zorder=4, label="Emprise − témoins appariés" if ri == 0 else None)
            ax.scatter([hist["difference_pp"]], [-0.32], s=30, facecolors="none", edgecolors="#00876b", lw=1.4, zorder=4,
                       label="Emprise − témoin historique filtré" if ri == 0 else None)
            ax.set_xlim(-lim, lim)
            ax.set_ylim(-0.7, 0.7)
            ax.set_yticks([])
            fr = lambda v: f"{v:+.2f}".replace(".", ",").replace("-", "−")  # noqa: E731
            ax.text(-lim * 0.98, 0.45, f"{fr(m['difference_pp'])} pp  IC 95 % [{fr(m['ci95_low_pp_1km'])} ; {fr(m['ci95_high_pp_1km'])}]", fontsize=7.5, color="#202b37", va="center")
            if ci == 0:
                ax.set_ylabel(f"Été {y}", rotation=0, ha="right", va="center", fontsize=10)
            if ri == 0:
                ax.set_title(f"{pol} · seuil 2 dB", fontsize=11)
            for sp in ("top", "right", "left"):
                ax.spines[sp].set_visible(False)
        axes[-1, ci].set_xlabel("Écart de part persistante, points de pourcentage (emprise − témoins)")
    h, l = axes[0, 0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=3, frameon=False, fontsize=8, bbox_to_anchor=(0.5, 0.0))
    fig.suptitle("Benguerir, Sentinel‑1A T154, étés 2020–2025 : l'emprise présente‑t‑elle plus de changements persistants que des témoins comparables ?", fontsize=10.5, y=0.995)
    fig.tight_layout(rect=(0, 0.06, 1, 0.97))
    fig.savefig(out / "figure_six_etes.png", dpi=150, metadata={"Software": "matplotlib"})
    fig.savefig(out / "figure_six_etes.svg", metadata={"Date": None})
    plt.close(fig)


def controls_map(res: dict, out: Path) -> None:
    m = res["ctrl_map"]
    show = np.full(m.shape, 0, np.int16)
    show[m == 1] = 1
    show[m == 2] = 2
    show[(m >= 10) & (m < 20)] = 3
    for k in range(8):
        show[m == 20 + k] = 4 + k
    colors = ["#ffffff00", "#e0a3a0", "#7a1f1a", "#d9dcd6", "#1b9e77", "#d95f02", "#7570b3", "#e7298a", "#66a61e", "#e6ab02", "#a6761d", "#1f78b4"]
    fig, ax = plt.subplots(figsize=(11.5, 8.4))
    ax.imshow(np.where(show == 0, np.nan, show), cmap=ListedColormap(colors[1:]), vmin=0.5, vmax=11.5, interpolation="nearest")
    ax.set_xticks([])
    ax.set_yticks([])
    handles = [Patch(color=colors[1], label="Emprise : strates sans témoin équivalent"), Patch(color=colors[2], label="Emprise : partie comparée"),
               Patch(color=colors[3], label="Candidat témoin hors strates appariées")]
    handles += [Patch(color=colors[4 + k], label=f"Témoin apparié, secteur {SECTORS[k]}") for k in range(8)]
    ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(1.01, 1.0), fontsize=8, frameon=False)
    s = res["summary"]
    ax.set_title(f"Secteurs témoins appariés (relief GLO‑30, couverture WorldCover 2020) · 1–10 km de l'emprise\n"
                 f"Blanc : exclusions (emprises minières publiques + 500 m, bâti/eau + 90 m, couche OSM) ou hors support. Nord en haut, maille 30 m.", fontsize=9)
    fig.tight_layout()
    fig.savefig(out / "maps" / "temoins_apparies.png", dpi=130, metadata={"Software": "matplotlib"})
    plt.close(fig)


def render(out: Path, res: dict) -> None:
    figure_six_summers(res["rows"], out)
    controls_map(res, out)
