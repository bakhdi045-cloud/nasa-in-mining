"""Independent reference protocol: eligible sampling frame, blind annotation packet and evaluation with explicit refusals.

Purpose: evaluate whether flagged backscatter changes correspond to a *visible* surface change on dated optical imagery
(or site observations), at a unit larger than the effective resolution, with the reviewer blind to radar.

What is evaluated (and what is not)
- Universe: 60 m x 60 m blocks (3 x 3 analysis cells) lying wholly in the study perimeter or wholly in the held-out
  evaluation part of the control, observed on both radar dates and clear on both optical dates, and homogeneous
  (all valid cells flagged / none flagged). Blocks that mix flagged and unflagged cells, touch the calibration part of
  the control (or its 20 m margin), or are only partly observed are excluded and counted. Metrics are therefore about
  these homogeneous eligible units: they are not a recall over the whole mine.
- Lots: strict (optical dates within 3 days of the radar acquisitions) and exploratory (within 8 days) lots, and
  reserve / development roles, are kept apart down to the metrics. The quantity annotated is "visible change between the
  two optical dates"; the radar window is shorter than the optical interval, so a visible change is not proof that it
  happened inside the radar window. Offsets are recorded per window.
- Dependence: windows whose optical pairs share a scene form one group (union-find over scenes). A site (a block
  position) appears at most once per lot; its occurrence is chosen by a seeded hash. Groups are the resampling unit of
  the intervals.
- Sampling: drawn once from a recorded seed before any annotation, stratified by (lot, group, stratum), with the
  inclusion probability recorded.

Nothing here simulates a review: annotations come from a file filled by a person (`source: human`) who declares being
blind to radar. The software cannot verify those declarations; it checks their form and consistency.
"""
from __future__ import annotations

from datetime import date, datetime
import hashlib
import hmac

import numpy as np

from ..mining.contract import MIN_REFERENCE_GROUPS, MIN_REFERENCE_UNITS_PER_CLASS, ReferenceEvidence

STRATA = ("flagged_study", "unflagged_study", "flagged_control", "unflagged_control", "not_observable")
LABELS = ("change_visible", "no_change_visible", "indeterminate")
SOURCES = ("human", "agent", "automated")
UNIT_CELLS = 3          # 3 x 3 analysis cells = 60 m
ANNOTATION_COLUMNS = ("unit_id", "label", "source", "annotator", "blind_to_radar", "annotated_utc", "notes")
META_REQUIRED = ("reference_id", "reviewer", "reviewer_independent", "annotators", "blind_attestation", "method", "rights", "source",
                 "date_start", "date_end")


# ------------------------------------------------------------------------------------------------ frame and sampling
def _block_sum(a: np.ndarray, k: int) -> np.ndarray:
    h, w = (a.shape[0] // k) * k, (a.shape[1] // k) * k
    return a[:h, :w].reshape(h // k, k, w // k, k).sum(axis=(1, 3))


def frame(flagged: np.ndarray, valid: np.ndarray, study: np.ndarray, control_eval: np.ndarray, k: int = UNIT_CELLS) -> tuple[dict, dict]:
    """Classify every k x k block lying wholly in `study` or wholly in `control_eval` into a stratum.

    `control_eval` must already exclude the calibration half of the control and a margin around it: a control unit that
    touches calibration cells is not eligible. flagged / valid: bool maps already restricted to the cells clear on both
    optical dates. Returns ({stratum: array of (row, col) block indices}, counters of what was excluded and why).
    """
    n = k * k
    v = _block_sum(valid.astype("int32"), k)
    f = _block_sum((flagged & valid).astype("int32"), k)
    ins = _block_sum(study.astype("int32"), k) == n
    inc = _block_sum(control_eval.astype("int32"), k) == n
    out, counters = {}, {}
    for region, inside in (("study", ins), ("control", inc)):
        fl = inside & (v >= n // 2 + 1) & (f * 2 >= v) & (f > 0)
        un = inside & (v == n) & (f == 0)
        out[f"flagged_{region}"] = np.argwhere(fl)
        out[f"unflagged_{region}"] = np.argwhere(un)
        counters[f"{region}_blocks_inside"] = int(inside.sum())
        counters[f"{region}_blocks_mixed_or_partly_observed"] = int((inside & ~fl & ~un & (v * 3 >= n)).sum())
    out["not_observable"] = np.argwhere((ins | inc) & (v * 3 < n))
    counters["blocks_not_observable"] = int(len(out["not_observable"]))
    return out, counters


def dependence_groups(window_scenes: dict[str, tuple[str, str]]) -> dict[str, str]:
    """Group windows whose optical pairs share at least one scene (union-find over scene items); stable ids G1, G2, ..."""
    parent: dict[str, str] = {}

    def find(a):
        parent.setdefault(a, a)
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for b, a in window_scenes.values():
        parent[find(b)] = find(a)
    roots = sorted({find(b) for b, _ in window_scenes.values()})
    label = {r: f"G{i}" for i, r in enumerate(roots, 1)}
    return {w: label[find(b)] for w, (b, _) in window_scenes.items()}


def _h(*parts) -> int:
    return int(hashlib.sha256("|".join(str(p) for p in parts).encode()).hexdigest()[:12], 16)


def draw(candidates: list[dict], per_stratum: int, seed: int) -> tuple[list[dict], list[dict]]:
    """Site-unique frame per lot, then stratified draw without replacement within (lot, group, stratum).

    candidates: {lot, window_id, group, stratum, block_row, block_col, ...}. A site (lot, row, col) keeps ONE occurrence
    (the smallest seeded hash among its windows), so that repeated places never count twice. Returns (units, cells)
    where each cell records (lot, group, stratum, frame size, sampled) and each unit its inclusion probability.
    """
    best: dict[tuple, dict] = {}
    for c in candidates:
        key = (c["lot"], c["block_row"], c["block_col"])
        h = _h(seed, "site", key, c["window_id"])
        if key not in best or h < best[key][0]:
            best[key] = (h, c)
    frame_: dict[tuple, list[dict]] = {}
    for _, c in best.values():
        frame_.setdefault((c["lot"], c["group"], c["stratum"]), []).append(c)
    groups_per = {}
    for (lot, group, stratum) in frame_:
        groups_per.setdefault((lot, stratum), set()).add(group)
    units, cells = [], []
    for key in sorted(frame_):
        lot, group, stratum = key
        pool = sorted(frame_[key], key=lambda c: (c["block_row"], c["block_col"]))
        n = len(pool)
        quota = max(1, int(np.ceil(per_stratum / len(groups_per[(lot, stratum)]))))
        take = min(quota, n)
        order = sorted(range(n), key=lambda i: _h(seed, "draw", key, pool[i]["block_row"], pool[i]["block_col"]))[:take]
        cells.append({"lot": lot, "group": group, "stratum": stratum, "frame_size": n, "sampled": take})
        for i in sorted(order):
            c = pool[i]
            units.append({**c, "internal_id": f"{lot}:{group}:{stratum}:{c['block_row']}_{c['block_col']}",
                          "inclusion_probability": take / n, "stratum_frame_size": n})
    return units, cells


def opaque_ids(units: list[dict], seed: int) -> list[dict]:
    """Opaque stable public ids and an order independent of the strata. The id is a keyed hash of the internal id:
    it carries no stratum, window, lot or score and cannot be decoded without the analyst table (which holds the key)."""
    key = f"opaque-{seed}".encode()
    used, out = set(), []
    for u in units:
        digest = hmac.new(key, u["internal_id"].encode(), hashlib.sha256).hexdigest()
        n = 10
        while digest[:n] in used:
            n += 2
        used.add(digest[:n])
        out.append({**u, "public_id": "U" + digest[:n]})
    return sorted(out, key=lambda u: _h(seed, "order", u["public_id"]))


# ------------------------------------------------------------------------------------------------ input validation
def _iso(v) -> bool:
    try:
        s = str(v).strip()
        (datetime.fromisoformat(s.replace("Z", "+00:00")) if "T" in s else date.fromisoformat(s))
        return True
    except ValueError:
        return False


def validate_meta(meta: dict) -> list[str]:
    """Errors in the metadata declared with an annotation file. Types are strict: "false" is not False."""
    err = []
    for k in META_REQUIRED:
        if k not in meta or meta[k] in (None, "", []):
            err.append(f"meta.{k}: missing")
    for k in ("reviewer_independent", "blind_attestation"):
        if k in meta and not isinstance(meta[k], bool):
            err.append(f"meta.{k}: must be a JSON boolean, got {type(meta[k]).__name__}")
        elif meta.get(k) is False:
            err.append(f"meta.{k}: declared false")
    for k in ("reference_id", "reviewer", "method", "rights", "source"):
        if k in meta and meta[k] not in (None, "") and not isinstance(meta[k], str):
            err.append(f"meta.{k}: must be a string")
    if "annotators" in meta and (not isinstance(meta["annotators"], list) or not all(isinstance(a, str) and a.strip() for a in meta["annotators"])):
        err.append("meta.annotators: must be a non-empty list of names")
    for k in ("date_start", "date_end"):
        if k in meta and meta[k] not in (None, "") and not _iso(meta[k]):
            err.append(f"meta.{k}: not an ISO date")
    if not err and str(meta["date_start"])[:10] > str(meta["date_end"])[:10]:
        err.append("meta: date_start after date_end")
    return err


def parse_annotations(rows: list[dict], unit_ids: set[str], annotators: list[str] | None = None) -> tuple[list[dict], list[str]]:
    """Strictly typed annotations and the list of errors (an error makes the whole file unusable for evaluation)."""
    err, clean, seen = [], [], set()
    for i, r in enumerate(rows, 2):
        uid = (r.get("unit_id") or "").strip()
        if uid not in unit_ids:
            err.append(f"line {i}: unknown unit_id {uid!r}")
            continue
        if uid in seen:
            err.append(f"line {i}: duplicate annotation of {uid}")
            continue
        seen.add(uid)
        label, src = (r.get("label") or "").strip(), (r.get("source") or "").strip()
        blind = str(r.get("blind_to_radar", "")).strip().lower()
        if label not in LABELS:
            err.append(f"line {i}: label {label!r} not in {LABELS}")
        if src not in SOURCES:
            err.append(f"line {i}: source {src!r} not in {SOURCES}")
        if blind not in ("true", "false"):
            err.append(f"line {i}: blind_to_radar must be true or false, got {blind!r}")
        if not (r.get("annotator") or "").strip():
            err.append(f"line {i}: annotator missing")
        elif src == "human" and annotators is not None and r["annotator"].strip() not in annotators:
            err.append(f"line {i}: annotator {r['annotator']!r} is not declared in the metadata")
        if not _iso(r.get("annotated_utc", "")):
            err.append(f"line {i}: annotated_utc is not an ISO date")
        clean.append({"unit_id": uid, "label": label, "source": src, "annotator": (r.get("annotator") or "").strip(),
                      "blind_to_radar": blind == "true", "annotated_utc": r.get("annotated_utc")})
    return clean, err


# ------------------------------------------------------------------------------------------------ evaluation
def evaluate(units: list[dict], annotations: list[dict], min_per_class: int = MIN_REFERENCE_UNITS_PER_CLASS,
             min_groups: int = MIN_REFERENCE_GROUPS, reps: int = 2000, seed: int = 0) -> dict:
    """Weighted evaluation inside ONE lot. `units` carry public_id, stratum, group, inclusion_probability, stratum_frame_size.

    Only `source == "human"` annotations declared blind to the radar count. Refuses (`insufficient_reference`) when a
    class has too few determinate units or when too few independent groups contribute to the radar-evaluable metrics
    (a group holding only `not_observable` units does not count).
    """
    by_id = {u["public_id"]: u for u in units}
    ann = {}
    ignored = {"unknown_unit": 0, "not_human": 0, "not_blind": 0, "bad_label": 0}
    for a in annotations:
        u = by_id.get(a.get("unit_id"))
        if u is None:
            ignored["unknown_unit"] += 1
        elif a.get("label") not in LABELS:
            ignored["bad_label"] += 1
        elif a.get("source") != "human":
            ignored["not_human"] += 1
        elif a.get("blind_to_radar") is not True:
            ignored["not_blind"] += 1
        else:
            ann[a["unit_id"]] = a

    def cls(i):
        s = by_id[i]["stratum"]
        return "flagged" if s.startswith("flagged") else "unflagged" if s.startswith("unflagged") else None
    res: dict = {"n_annotated_counted": len(ann), "ignored": ignored,
                 "n_indeterminate": sum(1 for a in ann.values() if a["label"] == "indeterminate")}
    evaluable = {i: a for i, a in ann.items() if cls(i)}            # units whose radar status is flagged / unflagged
    det = {i: a for i, a in evaluable.items() if a["label"] != "indeterminate"}
    f_ids = [i for i in det if cls(i) == "flagged"]
    u_ids = [i for i in det if cls(i) == "unflagged"]
    groups = {by_id[i]["group"] for i in det}                         # groups that actually carry metric units
    res.update(n_flagged_determinate=len(f_ids), n_unflagged_determinate=len(u_ids), n_groups=len(groups),
               n_not_observable_annotated=len(ann) - len(evaluable))
    missing = []
    if len(f_ids) < min_per_class:
        missing.append(f"flagged_determinate_units>={min_per_class} (have {len(f_ids)})")
    if len(u_ids) < min_per_class:
        missing.append(f"unflagged_determinate_units>={min_per_class} (have {len(u_ids)})")
    if len(groups) < min_groups:
        missing.append(f"independent_groups_with_metric_units>={min_groups} (have {len(groups)})")
    if missing:
        return {**res, "status": "insufficient_reference", "missing": missing, "metrics": None}

    f_all = {i for i in evaluable if cls(i) == "flagged"}
    u_all = {i for i in evaluable if cls(i) == "unflagged"}

    def est(ids_):
        w = np.array([1.0 / by_id[i]["inclusion_probability"] for i in ids_])
        y = np.array([1.0 if det[i]["label"] == "change_visible" else 0.0 for i in ids_])
        return float((w * y).sum() / w.sum())

    def bounds(ids_all):
        pool = sorted(ids_all)
        w = np.array([1.0 / by_id[i]["inclusion_probability"] for i in pool])
        y = np.array([1.0 if evaluable[i]["label"] == "change_visible" else 0.0 for i in pool])
        ind = np.array([1.0 if evaluable[i]["label"] == "indeterminate" else 0.0 for i in pool])
        return [float((w * y).sum() / w.sum()), float((w * (y + ind)).sum() / w.sum())]
    p_f, p_u = est(f_ids), est(u_ids)
    cells = lambda ids_: {(by_id[i]["group"], by_id[i]["stratum"]): by_id[i]["stratum_frame_size"] for i in ids_}   # noqa: E731
    nf, nu = sum(cells(f_ids).values()), sum(cells(u_ids).values())
    tp, fn = nf * p_f, nu * p_u
    metrics = {"precision_of_flagged_units": p_f, "visible_change_rate_in_unflagged_units": p_u,
               "visible_change_share_in_flagged_among_eligible_units": tp / (tp + fn) if (tp + fn) else None,
               "bounds_if_indeterminate_counted": {"precision_of_flagged_units": bounds(f_all), "visible_change_rate_in_unflagged_units": bounds(u_all)},
               "eligible_units_flagged": int(nf), "eligible_units_unflagged": int(nu)}
    rng = np.random.default_rng(seed)
    gl = sorted(groups)
    by_group = {g: [i for i in det if by_id[i]["group"] == g] for g in gl}
    draws = []
    for _ in range(reps):
        pick = rng.choice(len(gl), size=len(gl), replace=True)
        ids_ = [i for k in pick for i in by_group[gl[k]]]
        fi, ui = [i for i in ids_ if cls(i) == "flagged"], [i for i in ids_ if cls(i) == "unflagged"]
        if fi and ui:
            draws.append((est(fi), est(ui)))
    ci = None
    if len(draws) > 0.9 * reps:
        d = np.array(draws)
        ci = {"precision_of_flagged_units": [float(np.quantile(d[:, 0], 0.025)), float(np.quantile(d[:, 0], 0.975))],
              "visible_change_rate_in_unflagged_units": [float(np.quantile(d[:, 1], 0.025)), float(np.quantile(d[:, 1], 0.975))],
              "resampled_unit": "dependence group (windows sharing optical scenes)", "n_groups": len(gl),
              "note": "few groups: the interval is wide and fragile; it covers sampling only, not annotation error"}
    indet = res["n_indeterminate"]
    return {**res, "status": "evaluated", "missing": [], "metrics": metrics, "intervals": ci,
            "indeterminate_rate": indet / len(ann) if ann else None,
            "scope": f"visible surface change between the two optical dates, on {len(det)} determinate homogeneous 60 m units "
                     f"({len(f_ids)} flagged, {len(u_ids)} unflagged, {indet} indeterminate) from {len(groups)} dependence groups; "
                     f"weights = 1 / inclusion probability; not a recall over the whole mine, not an operational attribution, "
                     f"not a validation of the perimeter"}


def to_reference_evidence(result: dict, meta: dict, units: list[dict], observable: str, geometry_ref: str) -> ReferenceEvidence | None:
    """Structured reference from an evaluation and strictly validated metadata (raises on invalid metadata)."""
    if result.get("status") != "evaluated":
        return None
    errors = validate_meta(meta)
    if errors:
        raise ValueError("; ".join(errors))
    m = result["metrics"]
    return ReferenceEvidence(
        id=meta["reference_id"], kind="dated_imagery_annotation", observable=observable, source=meta["source"], reviewer=meta["reviewer"],
        reviewer_independent=meta["reviewer_independent"], blind_to_radar=meta["blind_attestation"], method=meta["method"],
        rights=meta["rights"], date_start=str(meta["date_start"]), date_end=str(meta["date_end"]), geometry_ref=geometry_ref,
        n_units_flagged=result["n_flagged_determinate"], n_units_unflagged=result["n_unflagged_determinate"],
        n_units_indeterminate=result["n_indeterminate"], n_independent_groups=result["n_groups"],
        sampling_probabilities_recorded=all("inclusion_probability" in u for u in units),
        evaluation={"precision_of_flagged_units": m["precision_of_flagged_units"],
                    "visible_change_rate_in_unflagged_units": m["visible_change_rate_in_unflagged_units"]}, limits=[result["scope"]])
