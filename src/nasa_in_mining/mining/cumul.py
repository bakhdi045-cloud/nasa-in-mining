"""Cumulative mined footprint with a two-summer confirmation (amendment 1.0.4 of the Benguerir surface monitoring).

A pixel enters the footprint in summer y when it is classified as mined (classes 2 or 3) in y and also at the next summer
in which it is observed. Single-summer detections, most of them classification errors, therefore never enter the
cumulative footprint. The last summer cannot be confirmed yet: its first detections are reported apart.
"""
from __future__ import annotations

import numpy as np

MINED = (2, 3)


def confirmed_opening(classes: dict[int, np.ndarray], observed: dict[int, np.ndarray]) -> np.ndarray:
    """Year of confirmed opening per pixel (0 = never confirmed)."""
    years = sorted(classes)
    shape = classes[years[0]].shape
    known = np.zeros(shape, bool)          # an observation exists in a later summer
    later_mined = np.zeros(shape, bool)    # status at the nearest later observed summer
    confirmed = {}
    for y in reversed(years):
        mined = observed[y] & np.isin(classes[y], MINED)
        confirmed[y] = mined & known & later_mined
        later_mined = np.where(observed[y], mined, later_mined)
        known |= observed[y]
    opening = np.zeros(shape, "uint16")
    for y in years:
        opening[(opening == 0) & confirmed[y]] = y
    return opening


def first_detection_last_summer(classes: dict[int, np.ndarray], observed: dict[int, np.ndarray]) -> np.ndarray:
    """Pixels classified as mined for the first time in the last summer: opening still to be confirmed."""
    years = sorted(classes)
    before = np.zeros(classes[years[0]].shape, bool)
    for y in years[:-1]:
        before |= observed[y] & np.isin(classes[y], MINED)
    last = years[-1]
    return observed[last] & np.isin(classes[last], MINED) & ~before
