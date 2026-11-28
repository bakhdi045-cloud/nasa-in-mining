"""Sectors for a waste-dump reconnaissance campaign (protocol cases/benguerir-secteurs-reconnaissance/protocole.json 1.0.0).

Pure functions on yearly class rasters (0 not observed, 1 outside mining, 2 smooth reworked surface, 3 waste dumps,
4 facilities): a regular grid, per-pixel histories aggregated per sector, three situations, a deterministic selection and
the comparison metrics. No file is read here; scripts/run_secteurs_reconnaissance.py does the I/O.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

DUMP = 3
PIXEL_HA = 0.01
SITUATIONS = {"P": "Dépôt ancien persistant", "E": "Extension récente", "T": "Transition difficile à interpréter"}
PARTNER = {1: "hors exploitation", 2: "surface remaniée lisse", 4: "installations et stocks"}
INTERPRETATIONS = {
    1: "un dépôt mince ou un bord de verse qui se confond avec le sol naturel, une reprise partielle des stériles, ou une erreur de classement en bordure",
    2: "des cycles de nivellement puis de remise en cordons, ou une confusion entre cordons et surface lisse (classe lisse peu fiable)",
    4: "un stock temporaire déplacé, ou une confusion avec la classe « installations et stocks » (peu fiable)",
}


@dataclass(frozen=True)
class Params:
    step_px: int = 50                 # 500 m on the 10 m grid
    min_domain_share: float = 0.5     # of the nominal cell area
    well_observed_share: float = 0.8  # observable / in-domain area for a summer to count as sufficiently observed
    min_well_observed: int = 6
    min_dump_ever_ha: float = 1.0
    persistent_share: float = 0.8
    persistent_min_after: int = 5
    p_min_ha: float = 5.0
    e_min_ha: float = 2.0
    t_min_ha: float = 2.0
    t_min_index: float = 0.10
    first_seen_ha: float = 1.0

    def scaled(self, step_px: int) -> "Params":
        """Same rules on another cell size: hectare thresholds scale with the nominal cell area."""
        k = (step_px / self.step_px) ** 2
        return Params(step_px=step_px, min_domain_share=self.min_domain_share, well_observed_share=self.well_observed_share,
                      min_well_observed=self.min_well_observed, min_dump_ever_ha=self.min_dump_ever_ha * k,
                      persistent_share=self.persistent_share, persistent_min_after=self.persistent_min_after,
                      p_min_ha=self.p_min_ha * k, e_min_ha=self.e_min_ha * k, t_min_ha=self.t_min_ha * k,
                      t_min_index=self.t_min_index, first_seen_ha=self.first_seen_ha * k)


def sector_id(row: int, col: int, step_m: int) -> str:
    return f"S{step_m}-L{row:02d}-C{col:02d}"


def pixel_histories(classes: dict[int, np.ndarray], dom: np.ndarray, p: Params = Params()) -> dict:
    """Per-pixel masks over the summers of `classes` (first = years[0], last = years[-1]). Unobserved pixel-years are skipped:
    they never count as a change nor as an absence of change."""
    years = sorted(classes)
    first, last = years[0], years[-1]
    shape = dom.shape
    obs = {y: dom & (classes[y] > 0) for y in years}
    dump = {y: obs[y] & (classes[y] == DUMP) for y in years}
    after = years[1:]
    n_obs_after = sum(obs[y].astype(np.int16) for y in after)
    n_dump_after = sum(dump[y].astype(np.int16) for y in after)
    persistent = dump[first] & (n_obs_after >= p.persistent_min_after) & (n_dump_after >= p.persistent_share * np.maximum(n_obs_after, 1))
    persistence_share = np.where(dump[first] & (n_obs_after > 0), n_dump_after / np.maximum(n_obs_after, 1), 0.0)
    # first summer classed as dumps, and the number of observed non-dump summers before it
    first_dump = np.zeros(shape, np.int16)
    non_dump_before = np.zeros(shape, np.int16)
    for y in years:
        new = (first_dump == 0) & dump[y]
        first_dump[new] = y
        non_dump_before += ((first_dump == 0) & obs[y] & ~dump[y]).astype(np.int16)
    window = (last - 2, last - 1)
    extension = np.isin(first_dump, window) & dump[last] & (non_dump_before >= 2)
    # alternation between "dump" and "other class" across consecutive observed summers
    n_obs = sum(obs[y].astype(np.int16) for y in years)
    switches = np.zeros(shape, np.int16)
    partner = {k: np.zeros(shape, np.int16) for k in PARTNER}
    last_cls = np.zeros(shape, np.uint8)
    for y in years:
        c = np.where(obs[y], classes[y], 0).astype(np.uint8)
        seen = last_cls > 0
        sw = obs[y] & seen & ((c == DUMP) != (last_cls == DUMP))
        switches += sw.astype(np.int16)
        other = np.where(c == DUMP, last_cls, c)
        for k in PARTNER:
            partner[k] += (sw & (other == k)).astype(np.int16)
        last_cls = np.where(obs[y], c, last_cls)
    alternating = (n_obs >= p.min_well_observed) & (switches >= 3)
    recent = []
    for a, b in ((last - 2, last - 1), (last - 1, last)):
        if a in classes and b in classes:
            both = obs[a] & obs[b]
            to_dump = both & (classes[a] != DUMP) & (classes[b] == DUMP)
            recent.append({"de": a, "a": b, "both": both, "to_dump": to_dump, "from_smooth": to_dump & (classes[a] == 2)})
    return {"years": years, "obs": obs, "dump": dump, "persistent": persistent, "persistence_share": persistence_share,
            "first_dump": first_dump, "extension": extension, "alternating": alternating, "switches": switches,
            "partner": partner, "recent": recent, "smooth_last": obs[last] & (classes[last] == 2),
            "facilities_last": obs[last] & (classes[last] == 4)}


def cell_index(shape: tuple[int, int], step_px: int) -> tuple[np.ndarray, int, int]:
    rows, cols = -(-shape[0] // step_px), -(-shape[1] // step_px)
    r = np.arange(shape[0]) // step_px
    c = np.arange(shape[1]) // step_px
    return (r[:, None] * cols + c[None, :]).astype(np.int32), rows, cols


def aggregate(h: dict, dom: np.ndarray, p: Params) -> list[dict]:
    """Per-sector indicators (hectares), eligibility with its reason, situations and scores."""
    shape = dom.shape
    idx, rows, cols = cell_index(shape, p.step_px)
    n = rows * cols
    flat = idx.ravel()

    def ha(mask, weights=None):
        w = mask.ravel().astype(np.float64) if weights is None else (mask * weights).ravel().astype(np.float64)
        return np.bincount(flat, weights=w, minlength=n) * PIXEL_HA

    years, first, last = h["years"], h["years"][0], h["years"][-1]
    total = np.bincount(flat, minlength=n) * PIXEL_HA
    in_dom = ha(dom)
    obs = {y: ha(h["obs"][y]) for y in years}
    dump = {y: ha(h["dump"][y]) for y in years}
    persistent = ha(h["persistent"])
    pers_share_sum = ha(h["dump"][first], h["persistence_share"])
    pers_pixels = ha(h["dump"][first] & (sum(h["obs"][y].astype(int) for y in years[1:]) > 0))
    extension = ha(h["extension"])
    alternating = ha(h["alternating"])
    alt_by_year = {y: (ha(h["alternating"] & h["dump"][y]), ha(h["alternating"] & h["obs"][y])) for y in years}
    partner = {k: ha(h["alternating"], h["partner"][k]) for k in PARTNER}
    smooth_last, fac_last = ha(h["smooth_last"]), ha(h["facilities_last"])
    recent = [{"de": t["de"], "a": t["a"], "both": ha(t["both"]), "to": ha(t["to_dump"]), "from2": ha(t["from_smooth"])} for t in h["recent"]]
    nominal = (p.step_px ** 2) * PIXEL_HA
    out = []
    for i in range(n):
        r, c = divmod(i, cols)
        if total[i] == 0:
            continue
        well = {y: bool(in_dom[i] > 0 and obs[y][i] >= p.well_observed_share * in_dom[i]) for y in years}
        mean_obs = float(np.mean([obs[y][i] for y in years]))
        first_seen = next((y for y in years if dump[y][i] >= p.first_seen_ha), None)
        partners = {k: float(v[i]) for k, v in partner.items()}
        sw_total = sum(partners.values())
        cause = max(partners, key=lambda k: (partners[k], -k)) if sw_total > 0 else None
        s = {
            "id": sector_id(r, c, p.step_px * 10), "ligne": r, "colonne": c, "emprise_px": [c * p.step_px, r * p.step_px, min((c + 1) * p.step_px, shape[1]), min((r + 1) * p.step_px, shape[0])],
            "surface_totale_ha": round(float(total[i]), 2), "surface_domaine_ha": round(float(in_dom[i]), 2),
            "observable_ha": {str(y): round(float(obs[y][i]), 2) for y in years},
            "ete_suffisamment_observe": {str(y): well[y] for y in years},
            "verses_ha": {str(y): round(float(dump[y][i]), 2) for y in years},
            "lisse_ha_dernier_ete": round(float(smooth_last[i]), 2), "installations_ha_dernier_ete": round(float(fac_last[i]), 2),
            "premiere_observation_verses": first_seen, "deja_visible_premier_ete": bool(dump[first][i] >= p.first_seen_ha),
            "verses_anciennes_persistantes_ha": round(float(persistent[i]), 2),
            "persistance_moyenne": round(float(pers_share_sum[i] / pers_pixels[i]), 3) if pers_pixels[i] > 0 else None,
            "extension_recente_ha": round(float(extension[i]), 2),
            "passages_recents": [{"de": t["de"], "a": t["a"], "vers_verses_ha": round(float(t["to"][i]), 2),
                                  "depuis_lisse_ha": round(float(t["from2"][i]), 2), "observe_deux_dates_ha": round(float(t["both"][i]), 2)} for t in recent],
            "alternance_ha": round(float(alternating[i]), 2),
            "indice_alternance": round(float(alternating[i] / mean_obs), 3) if mean_obs > 0 else 0.0,
            "alternance_par_ete": {str(y): round(float(a / o), 3) if o > 0 else None for y, (a, o) in ((y, (alt_by_year[y][0][i], alt_by_year[y][1][i])) for y in years)},
            "cause_alternance": None if cause is None else {"classe": cause, "nom": PARTNER[cause], "part": round(partners[cause] / sw_total, 3),
                                                             "interpretations": INTERPRETATIONS[cause]},
            "part_alternances_classes_peu_fiables": round((partners[2] + partners[4]) / sw_total, 3) if sw_total > 0 else None,
        }
        # eligibility, first failed rule recorded in clear
        n_well = sum(well.values())
        if in_dom[i] < p.min_domain_share * nominal:
            reason = f"moins de {p.min_domain_share:.0%} de la maille dans le domaine ({in_dom[i]:.1f} ha)"
        elif n_well < p.min_well_observed or not (well[years[-1]] and well[years[-2]]):
            reason = f"observation insuffisante ({n_well} étés sur {len(years)} observés à 80 %, dont les deux derniers obligatoires)"
        elif max(dump[y][i] for y in years) < p.min_dump_ever_ha:
            reason = f"moins de {p.min_dump_ever_ha:g} ha de verses lors de chaque été"
        else:
            reason = None
        s["eligible"], s["raison_exclusion"] = reason is None, reason
        scores = {"P": s["verses_anciennes_persistantes_ha"], "E": s["extension_recente_ha"], "T": s["alternance_ha"]}
        qualifies = {"P": scores["P"] >= p.p_min_ha, "E": scores["E"] >= p.e_min_ha,
                     "T": scores["T"] >= p.t_min_ha and s["indice_alternance"] >= p.t_min_index}
        s["scores"] = scores
        s["situations"] = [k for k in "PET" if qualifies[k]] if reason is None else []
        out.append(s)
    return out


def _rank_key(s: dict, situation: str, last: int):
    return (-s["scores"][situation], -s["verses_ha"][str(last)], s["id"])


def adjacent(a: dict, b: dict) -> bool:
    return max(abs(a["ligne"] - b["ligne"]), abs(a["colonne"] - b["colonne"])) <= 1


def select_a(sectors: list[dict], last: int, budget: int = 5, order: str = "PETPE") -> tuple[list[dict], str | None]:
    """Rounds in the order P, E, T, P, E; at each round the best eligible sector of the round's situation that is neither
    chosen nor adjacent (Chebyshev ≤ 1) to a chosen one. Returns the choices (with their round's situation) and, when fewer
    than `budget` could be chosen, the reason."""
    chosen: list[dict] = []
    skipped = []
    for situation in order[:budget]:
        cands = sorted((s for s in sectors if situation in s["situations"] and all(s["id"] != c["id"] and not adjacent(s, c) for c in chosen)),
                       key=lambda s: _rank_key(s, situation, last))
        if not cands:
            skipped.append(situation)
            continue
        chosen.append({**cands[0], "situation_retenue": situation})
    reason = None
    if len(chosen) < budget:
        reason = "aucun secteur admissible et non contigu pour " + ", ".join(SITUATIONS[k] for k in skipped)
    return chosen, reason


def select_b(sectors: list[dict], last: int, budget: int = 5) -> list[dict]:
    eligible = [s for s in sectors if s["eligible"]]
    return sorted(eligible, key=lambda s: (-s["verses_ha"][str(last)], s["id"]))[:budget]


def metrics(selection: list[dict], last: int, step_m: int) -> dict:
    covered = sorted({k for s in selection for k in s["situations"]})
    pairs = sum(adjacent(a, b) for i, a in enumerate(selection) for b in selection[i + 1:])
    nn = []
    for a in selection:
        d = [step_m / 1000 * float(np.hypot(a["ligne"] - b["ligne"], a["colonne"] - b["colonne"])) for b in selection if b is not a]
        if d:
            nn.append(min(d))
    return {"situations_couvertes": len(covered), "situations": covered, "paires_contigues": pairs,
            "distance_plus_proche_voisin_km": round(float(np.mean(nn)), 2) if nn else None,
            "verses_dernier_ete_ha": round(sum(s["verses_ha"][str(last)] for s in selection), 1),
            "score_P_ha": round(sum(s["scores"]["P"] for s in selection), 1),
            "score_E_ha": round(sum(s["scores"]["E"] for s in selection), 1),
            "score_T_ha": round(sum(s["scores"]["T"] for s in selection), 1)}


def random_baseline(sectors: list[dict], last: int, step_m: int, draws: int = 10_000, seed: int = 20261128, budget: int = 5) -> dict:
    eligible = [s for s in sectors if s["eligible"]]
    rng = np.random.default_rng(seed)
    rows = [metrics([eligible[j] for j in rng.choice(len(eligible), budget, replace=False)], last, step_m) for _ in range(draws)]

    def summary(key):
        v = np.array([r[key] for r in rows], float)
        return {"mediane": float(np.median(v)), "q1": float(np.percentile(v, 25)), "q3": float(np.percentile(v, 75)),
                "min": float(v.min()), "max": float(v.max())}
    return {"tirages": draws, "graine": seed, "admissibles": len(eligible),
            **{k: summary(k) for k in ("situations_couvertes", "paires_contigues", "verses_dernier_ete_ha", "score_P_ha", "score_E_ha", "score_T_ha")},
            "part_trois_situations": float(np.mean([r["situations_couvertes"] == 3 for r in rows])),
            "part_au_moins_une_paire_contigue": float(np.mean([r["paires_contigues"] > 0 for r in rows]))}
