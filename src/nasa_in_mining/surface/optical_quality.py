"""Optical quality policies, product / acquisition / pair statuses and group bounds (protocol 1.3.0, optical_inventory).

Pure functions, no network: the inventory script measures, this module decides, the tests exercise every branch.
A quality measured on one product is never copied to another product; unknown is never rejected; fill is never clear.
"""
from __future__ import annotations

import itertools

import numpy as np

POLICY_HLS = "hls_fmask_v1"
POLICY_LANDSAT = "landsat_qa_pixel_v1"
POLICY_S2 = "sentinel2_scl_v1"
MIN_CLEAR_STUDY, MIN_CLEAR_CONTROL, MIN_COVERAGE = 0.90, 0.80, 0.99

ACCEPTED, REJ_QUALITY, REJ_COVERAGE = "accepted", "rejected_quality", "rejected_coverage"
UNK_NOT_READ, UNK_REFUSED, UNK_ERROR = "unknown_not_read", "unknown_access_refused", "unknown_read_error"
PRODUCT_STATUSES = (ACCEPTED, REJ_QUALITY, REJ_COVERAGE, UNK_NOT_READ, UNK_REFUSED, UNK_ERROR)
A_CONFIRMED, A_REJECTED, A_CONFLICT, A_UNKNOWN = "accepted_confirmed", "rejected", "conflict", "unknown"


def hls_masks(fmask: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(valid, clear) for an HLS Fmask array. Bits: 1 cloud, 2 adjacent, 3 shadow, 4 snow/ice excluded, aerosol 7-6 == 11 excluded; 255 = fill."""
    a = np.asarray(fmask).astype(np.uint8)
    valid = a != 255
    clear = valid & ((a & 0b00011110) == 0) & ((a >> 6) != 3)
    return valid, clear


def landsat_masks(qa: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(valid, clear) for a Landsat C2 L2 QA_PIXEL array: bit 0 fill; bits 1 (dilated cloud), 2 cirrus, 3 cloud, 4 shadow, 5 snow excluded."""
    a = np.asarray(qa).astype(np.uint16)
    valid = (a & 1) == 0
    clear = valid & ((a & 0b111110) == 0)
    return valid, clear


def scl_masks(scl: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    a = np.asarray(scl)
    return a != 0, np.isin(a, (4, 5, 6))


MASKS = {POLICY_HLS: hls_masks, POLICY_LANDSAT: landsat_masks, POLICY_S2: scl_masks}


def region_fractions(valid: np.ndarray, clear: np.ndarray, region: np.ndarray) -> dict:
    """Clear / valid fractions of one region; fill counts as missing, so clear <= valid <= 1 over ALL pixels of the region."""
    n = int(region.sum())
    if n == 0:
        return {"n_pixels": 0, "clear": None, "valid": None}
    return {"n_pixels": n, "clear": float(clear[region].sum() / n), "valid": float(valid[region].sum() / n)}


def classify(study: dict, control: dict) -> tuple[str, str]:
    """(status, reason) of one measured product from its region fractions."""
    if study["clear"] is None or control["clear"] is None:
        return REJ_COVERAGE, "a region has no pixel in the QA window"
    if study["valid"] < MIN_COVERAGE or control["valid"] < MIN_COVERAGE:
        return REJ_COVERAGE, f"coverage (non-fill) {study['valid']:.2f} study / {control['valid']:.2f} control < {MIN_COVERAGE}"
    if study["clear"] < MIN_CLEAR_STUDY or control["clear"] < MIN_CLEAR_CONTROL:
        return REJ_QUALITY, f"clear {study['clear']:.2f} study (>= {MIN_CLEAR_STUDY}) / {control['clear']:.2f} control (>= {MIN_CLEAR_CONTROL})"
    return ACCEPTED, "nominal thresholds met"


def access_status(exc: BaseException) -> str:
    """A refusal (authorisation, requester-pays) is not a read error and never a quality rejection."""
    txt = f"{type(exc).__name__} {exc}".lower()
    if isinstance(exc, PermissionError) or any(k in txt for k in ("401", "403", "access denied", "forbidden", "requester", "unauthor", "refused the configured credential", "access is denied")):
        return UNK_REFUSED
    return UNK_ERROR


def acquisition_status(product_statuses: list[str]) -> str:
    """Status of one PHYSICAL acquisition from its products (protocol 1.3.1). Each product keeps its own status.

    A product that does not cover the regions (rejected_coverage) says nothing about the acquisition over them and is ignored,
    unless no product covers them, in which case the acquisition is rejected.
    """
    s = [x for x in product_statuses if x != REJ_COVERAGE]
    if not s:
        return A_REJECTED if product_statuses else A_UNKNOWN
    acc, rej = ACCEPTED in s, REJ_QUALITY in s
    unk = any(x in (UNK_NOT_READ, UNK_REFUSED, UNK_ERROR) for x in s)
    if acc:
        return A_CONFLICT if rej else A_CONFIRMED
    if rej and not unk:
        return A_REJECTED
    return A_UNKNOWN          # nothing measured, or a rejection by one product while another product of the acquisition is unknown


def pair_class(before: str, after: str) -> str:
    """'confirmed' (both accepted), 'rejected' (one rejected), else 'possible' (unknown / conflict involved)."""
    if A_REJECTED in (before, after):
        return "rejected"
    if before == A_CONFIRMED and after == A_CONFIRMED:
        return "confirmed"
    return "possible"


def max_groups(options: dict[str, list[frozenset]]) -> dict:
    """Largest number of windows, each with one chosen acquisition set, with pairwise disjoint acquisitions. Deterministic."""
    ws = sorted(k for k, v in options.items() if v)
    for r in range(len(ws), 0, -1):
        for comb in itertools.combinations(ws, r):
            for choice in itertools.product(*[sorted(options[k], key=sorted) for k in comb]):
                flat = [a for c in choice for a in c]
                if len(flat) == len(set(flat)):
                    return {"max_independent_groups": r, "windows": list(comb), "example": [sorted(c) for c in choice]}
    return {"max_independent_groups": 0, "windows": [], "example": []}


def bounds(pairs_by_window: dict[str, list[dict]], excluded_acquisitions: set[str]) -> dict:
    """Three non-increasing bounds. pairs: {'acq': (a, b), 'class': 'confirmed'|'possible'|'rejected'}.

    catalogue_availability counts every pair whatever its quality; possible_with_unknowns drops rejected ones; confirmed keeps confirmed ones.
    Pairs touching an excluded (development) acquisition are never used.
    """
    def opts(keep):
        return {w: [frozenset(p["acq"]) for p in ps if keep(p["class"]) and not (set(p["acq"]) & excluded_acquisitions)] for w, ps in pairs_by_window.items()}
    cat = max_groups(opts(lambda c: True))
    pos = max_groups(opts(lambda c: c in ("confirmed", "possible")))
    con = max_groups(opts(lambda c: c == "confirmed"))
    assert con["max_independent_groups"] <= pos["max_independent_groups"] <= cat["max_independent_groups"]
    return {"catalogue_availability": cat, "possible_with_unknowns": pos, "confirmed": con}


# ---------------------------------------------------------------- chips: stored QA crops and offline recomputation
def zone_masks(chip_path, zones_geojson: dict) -> dict:
    """Study / control masks on the grid of a stored QA chip (zones are WGS84 GeoJSON features with ids 'study' and 'control')."""
    import rasterio
    from pyproj import Transformer
    from rasterio.features import geometry_mask
    from shapely.geometry import mapping, shape
    from shapely.ops import transform as stransform

    geoms = {f["id"]: shape(f["geometry"]) for f in zones_geojson["features"]}
    with rasterio.open(chip_path) as src:
        fwd = Transformer.from_crs(4326, src.crs, always_xy=True).transform
        shp, tr = (src.height, src.width), src.transform
    return {k: geometry_mask([mapping(stransform(fwd, geoms[k]))], out_shape=shp, transform=tr, invert=True) for k in ("study", "control")}


def fractions_from_chip(chip_path, policy: str, zones_geojson: dict) -> dict:
    """Recompute the per-region fractions from a stored QA crop alone (no network): the reproducibility contract of the inventory."""
    import rasterio
    with rasterio.open(chip_path) as src:
        arr = src.read(1)
    valid, clear = MASKS[policy](arr)
    m = zone_masks(chip_path, zones_geojson)
    return {"study": region_fractions(valid, clear, m["study"]), "control": region_fractions(valid, clear, m["control"])}


def write_chip(path, arr: np.ndarray, crs, transform, tags: dict) -> None:
    import rasterio
    path.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(path, "w", driver="GTiff", height=arr.shape[0], width=arr.shape[1], count=1, dtype=arr.dtype, crs=crs, transform=transform,
                       compress="deflate", predictor=1, tiled=False) as dst:
        dst.write(arr, 1)
        dst.update_tags(**{k: str(v) for k, v in tags.items()})


HLS_BITS = {"cloud": 1, "adjacent_cloud_shadow": 2, "cloud_shadow": 3, "snow_ice": 4, "water_not_excluded": 5}
LANDSAT_BITS = {"fill": 0, "dilated_cloud": 1, "cirrus": 2, "cloud": 3, "cloud_shadow": 4, "snow": 5, "water_not_excluded": 7}


def bit_fractions(policy: str, arr: np.ndarray, region: np.ndarray) -> dict:
    """Share of the region flagged by each bit (diagnostic: why a product is rejected, why two products of one acquisition disagree)."""
    n = int(region.sum())
    if n == 0:
        return {}
    a = np.asarray(arr)
    if policy == POLICY_HLS:
        out = {k: float((((a >> b) & 1) == 1)[region].sum() / n) for k, b in HLS_BITS.items()}
        out["aerosol_high"] = float(((a >> 6) == 3)[region].sum() / n)
        out["fill_255"] = float((a == 255)[region].sum() / n)
        return out
    if policy == POLICY_LANDSAT:
        return {k: float((((a >> b) & 1) == 1)[region].sum() / n) for k, b in LANDSAT_BITS.items()}
    return {}


def bits_from_chip(chip_path, policy: str, zones_geojson: dict) -> dict:
    import rasterio
    with rasterio.open(chip_path) as src:
        arr = src.read(1)
    m = zone_masks(chip_path, zones_geojson)
    return {z: bit_fractions(policy, arr, m[z]) for z in ("study", "control")}
