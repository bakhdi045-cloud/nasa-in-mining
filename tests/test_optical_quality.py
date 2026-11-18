"""Optical quality policies, statuses and bounds (protocol 1.3.0). SYNTHETIC arrays with known answers."""
from tests import support as s  # noqa: F401  (sets the isolated configuration first)

import unittest

import numpy as np

from nasa_in_mining.surface import optical_quality as oq


class Masks(unittest.TestCase):
    def test_hls_fmask_bits(self):
        a = np.array([0, 0b10, 0b100, 0b1000, 0b10000, 0b100000, 0b01000000, 0b10000000, 0b11000000, 255], dtype=np.uint8)
        valid, clear = oq.hls_masks(a)
        # clear: 0, water (bit 5), aerosol low (01) and medium (10); rejected: cloud, adjacent, shadow, snow, high aerosol; fill
        self.assertEqual(clear.tolist(), [True, False, False, False, False, True, True, True, False, False])
        self.assertEqual(valid.tolist(), [True] * 9 + [False])

    def test_landsat_qa_bits(self):
        a = np.array([0, 1, 1 << 1, 1 << 2, 1 << 3, 1 << 4, 1 << 5, 1 << 6, 1 << 7], dtype=np.uint16)
        valid, clear = oq.landsat_masks(a)
        self.assertEqual(clear.tolist(), [True, False, False, False, False, False, False, True, True])   # bit 6 (clear flag) and 7 (water) are not exclusions
        self.assertEqual(valid.tolist(), [True, False] + [True] * 7)

    def test_scl(self):
        valid, clear = oq.scl_masks(np.array([0, 3, 4, 5, 6, 8, 9, 10, 11]))
        self.assertEqual(clear.tolist(), [False, False, True, True, True, False, False, False, False])
        self.assertEqual(valid.tolist(), [False] + [True] * 8)


class Chips(unittest.TestCase):
    """Fractions are recomputed from a stored QA crop alone, with the same result as at measurement time."""

    def test_roundtrip_from_a_stored_crop(self):
        import tempfile
        from pathlib import Path
        import rasterio
        from rasterio.transform import from_origin
        from pyproj import Transformer
        tr = from_origin(500000.0, 3600000.0, 30.0, 30.0)
        arr = np.zeros((40, 40), np.uint8)
        arr[:, 20:] = 0b10                      # right half: cloud
        arr[0, 0] = 255                         # one fill pixel
        # a study square in the left half and a control square straddling the cloud, built in WGS84 from UTM 29N coordinates
        inv = Transformer.from_crs(32629, 4326, always_xy=True).transform
        def poly(x0, y0, x1, y1):
            ring = [inv(x, y) for x, y in [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]]
            return {"type": "Polygon", "coordinates": [[list(p) for p in ring]]}
        zones = {"features": [{"id": "study", "geometry": poly(500150, 3599850, 500450, 3599550)},        # columns 5-14, rows 5-14
                              {"id": "control", "geometry": poly(500450, 3599850, 500750, 3599550)}]}      # columns 15-24: half cloud
        with tempfile.TemporaryDirectory() as d:
            chip = Path(d) / "c.tif"
            oq.write_chip(chip, arr, rasterio.crs.CRS.from_epsg(32629), tr, {"product_id": "x"})
            fr = oq.fractions_from_chip(chip, oq.POLICY_HLS, zones)
            bits = oq.bits_from_chip(chip, oq.POLICY_HLS, zones)
        self.assertEqual(fr["study"]["clear"], 1.0)
        self.assertAlmostEqual(fr["control"]["clear"], 0.5, places=1)
        self.assertEqual(fr["study"]["valid"], 1.0)
        self.assertAlmostEqual(bits["control"]["cloud"], 0.5, places=1)
        self.assertEqual(bits["study"]["cloud"], 0.0)


class Classify(unittest.TestCase):
    def fr(self, clear, valid=1.0):
        return {"n_pixels": 100, "clear": clear, "valid": valid}

    def test_thresholds_are_nominal_and_not_relaxed(self):
        self.assertEqual(oq.classify(self.fr(0.90), self.fr(0.80))[0], oq.ACCEPTED)
        self.assertEqual(oq.classify(self.fr(0.899), self.fr(0.80))[0], oq.REJ_QUALITY)
        self.assertEqual(oq.classify(self.fr(0.95), self.fr(0.79))[0], oq.REJ_QUALITY)

    def test_fill_is_coverage_not_quality(self):
        self.assertEqual(oq.classify(self.fr(0.5, 0.5), self.fr(0.5, 0.5))[0], oq.REJ_COVERAGE)

    def test_fractions_count_fill_as_missing(self):
        valid, clear = oq.hls_masks(np.array([[0, 0, 255, 2]], dtype=np.uint8))
        f = oq.region_fractions(valid, clear, np.ones((1, 4), bool))
        self.assertEqual((f["clear"], f["valid"]), (0.5, 0.75))

    def test_access_refusal_is_not_a_read_error_nor_a_rejection(self):
        self.assertEqual(oq.access_status(PermissionError("Earthdata refused the configured credential")), oq.UNK_REFUSED)
        self.assertEqual(oq.access_status(OSError("range read failed (HTTP 403)")), oq.UNK_REFUSED)
        self.assertEqual(oq.access_status(TimeoutError("timed out")), oq.UNK_ERROR)
        self.assertNotIn(oq.UNK_REFUSED, (oq.REJ_QUALITY, oq.REJ_COVERAGE))


class Statuses(unittest.TestCase):
    def test_acquisition_status_never_copies_a_quality_across_products(self):
        self.assertEqual(oq.acquisition_status([oq.ACCEPTED]), oq.A_CONFIRMED)
        self.assertEqual(oq.acquisition_status([oq.REJ_QUALITY]), oq.A_REJECTED)
        self.assertEqual(oq.acquisition_status([oq.UNK_NOT_READ]), oq.A_UNKNOWN)
        self.assertEqual(oq.acquisition_status([oq.ACCEPTED, oq.UNK_REFUSED]), oq.A_CONFIRMED)      # one measured product supports the acquisition
        self.assertEqual(oq.acquisition_status([oq.ACCEPTED, oq.REJ_QUALITY]), oq.A_CONFLICT)       # disagreement is not confirmed
        self.assertEqual(oq.acquisition_status([oq.REJ_QUALITY, oq.UNK_REFUSED]), oq.A_UNKNOWN)     # one rejection with an unread sibling does not prove unusable
        self.assertEqual(oq.acquisition_status([oq.REJ_QUALITY, oq.REJ_COVERAGE]), oq.A_REJECTED)

    def test_a_product_that_does_not_cover_the_regions_is_not_evidence(self):
        self.assertEqual(oq.acquisition_status([oq.ACCEPTED, oq.REJ_COVERAGE]), oq.A_CONFIRMED)         # other tile / other WRS row
        self.assertEqual(oq.acquisition_status([oq.REJ_COVERAGE]), oq.A_REJECTED)                       # nothing covers the regions
        self.assertEqual(oq.acquisition_status([oq.REJ_COVERAGE, oq.UNK_REFUSED]), oq.A_UNKNOWN)
        self.assertEqual(oq.acquisition_status([oq.ACCEPTED, oq.REJ_QUALITY, oq.REJ_COVERAGE]), oq.A_CONFLICT)

    def test_pair_class(self):
        self.assertEqual(oq.pair_class(oq.A_CONFIRMED, oq.A_CONFIRMED), "confirmed")
        self.assertEqual(oq.pair_class(oq.A_CONFIRMED, oq.A_UNKNOWN), "possible")
        self.assertEqual(oq.pair_class(oq.A_CONFLICT, oq.A_CONFIRMED), "possible")
        self.assertEqual(oq.pair_class(oq.A_REJECTED, oq.A_CONFIRMED), "rejected")


class Bounds(unittest.TestCase):
    def test_bounds_separate_confirmed_possible_and_catalogue(self):
        pairs = {
            "W1": [{"acq": ("a1", "a2"), "class": "confirmed"}],
            "W2": [{"acq": ("b1", "b2"), "class": "possible"}],
            "W3": [{"acq": ("c1", "c2"), "class": "rejected"}],
            "W4": [{"acq": ("a2", "d2"), "class": "confirmed"}],            # shares a2 with W1: not independent
        }
        b = oq.bounds(pairs, set())
        self.assertEqual(b["confirmed"]["max_independent_groups"], 1)
        self.assertEqual(b["possible_with_unknowns"]["max_independent_groups"], 2)
        self.assertEqual(b["catalogue_availability"]["max_independent_groups"], 3)

    def test_development_acquisitions_are_never_used(self):
        pairs = {"W1": [{"acq": ("a1", "a2"), "class": "confirmed"}]}
        self.assertEqual(oq.bounds(pairs, {"a2"})["confirmed"]["max_independent_groups"], 0)

    def test_shared_acquisition_counts_once(self):
        pairs = {"W1": [{"acq": ("a1", "a2"), "class": "confirmed"}], "W2": [{"acq": ("a2", "a3"), "class": "confirmed"}]}
        self.assertEqual(oq.bounds(pairs, set())["confirmed"]["max_independent_groups"], 1)

    def test_three_independent_confirmed_groups_are_counted(self):
        pairs = {f"W{i}": [{"acq": (f"x{i}", f"y{i}"), "class": "confirmed"}] for i in range(3)}
        self.assertEqual(oq.bounds(pairs, set())["confirmed"]["max_independent_groups"], 3)

    def test_unknown_is_not_counted_as_confirmed(self):
        pairs = {f"W{i}": [{"acq": (f"x{i}", f"y{i}"), "class": "possible"}] for i in range(3)}
        b = oq.bounds(pairs, set())
        self.assertEqual((b["confirmed"]["max_independent_groups"], b["possible_with_unknowns"]["max_independent_groups"]), (0, 3))


if __name__ == "__main__":
    unittest.main()


class PublishedTextsMatchTheInventory(unittest.TestCase):
    """The limit published with the study quotes the inventory's bounds: a typed number cannot drift from inventory.json."""

    def test_limit_text_quotes_the_recorded_bounds(self):
        import json
        import re
        from pathlib import Path
        from nasa_in_mining.surface import report
        root = Path(__file__).resolve().parents[1]
        inv = json.loads((root / "cases" / "benguerir-surface-study" / "optical_inventory" / "inventory.json").read_text(encoding="utf-8"))
        b = {k: v["max_independent_groups"] for k, v in inv["result"]["bounds"].items()}
        fr = report.LIMITS_FR["limit.reference_inventory"]
        self.assertIn(f"au catalogue {b['catalogue_availability']}, possibles {b['possible_with_unknowns']}, confirmés {b['confirmed']}", fr)
        dic = (root / "web" / "src" / "study" / "studyDict.ts").read_text(encoding="utf-8")
        en = next(l for l in dic.splitlines() if '"limit.reference_inventory": "Optical inventory' in l)
        self.assertIn(f"catalogue {b['catalogue_availability']}, possible {b['possible_with_unknowns']}, confirmed {b['confirmed']}", en)
