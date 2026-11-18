"""Surface-change study: backscatter change, quality bits, temporal reference, references protocol, pipeline.
All data here are SYNTHETIC with known answers."""
from tests import support as s  # noqa: F401  (sets the isolated configuration first)

import json
import math
import re
import zipfile
from pathlib import Path
import shutil
import tempfile
import unittest

import numpy as np
from pydantic import ValidationError

from nasa_in_mining.access import gcov_subset
from nasa_in_mining.mining import stats
from nasa_in_mining.mining.contract import ReferenceEvidence
from nasa_in_mining.surface import backscatter as bs
from nasa_in_mining.surface import boundary, references as refs, study, temporal
from nasa_in_mining.surface.contract import SurfaceStudy
from nasa_in_mining.surface.packet import leak_report as packet_leaks
from tests import surface_fixtures as sf


def hashlib_sha(path):
    import hashlib
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

fx300 = 300      # side of the synthetic analysis grid

ROOT = Path(__file__).resolve().parents[1]


class StudyContract(unittest.TestCase):
    def test_schema_file_is_in_sync(self):
        recorded = json.loads((ROOT / "contract" / "surface_study.schema.json").read_text(encoding="utf-8"))
        self.assertEqual(recorded, SurfaceStudy.model_json_schema(),
                         "regenerate with: python -m nasa_in_mining contract-schema --kind study --out contract/surface_study.schema.json")


class Backscatter(unittest.TestCase):
    def test_delta_db_known_values(self):
        before = np.array([[1.0, 1.0, 0.5]], "float32")
        after = np.array([[2.0, 0.5, 0.5]], "float32")
        d = bs.delta_db(before, after, np.ones((1, 3), bool))
        np.testing.assert_allclose(d[0], [3.0103, -3.0103, 0.0], atol=1e-3)

    def test_delta_requires_positive_finite_valid_values(self):
        before = np.array([[1.0, 0.0, -1.0, np.nan, 1.0]], "float32")
        after = np.array([[2.0, 2.0, 2.0, 2.0, 2.0]], "float32")
        valid = np.array([[True, True, True, True, False]])
        d = bs.delta_db(before, after, valid)
        self.assertTrue(np.isfinite(d[0, 0]))
        self.assertTrue(np.isnan(d[0, 1:]).all())       # zero, negative, NaN and invalid are never a number

    def test_zone_aggregate_is_linear_power_not_mean_of_db(self):
        before = np.array([[1.0, 1.0]], "float32")
        after = np.array([[1.0, 100.0]], "float32")
        r = bs.zone_delta_db(before, after, np.ones((1, 2), bool), np.ones((1, 2), bool))
        self.assertAlmostEqual(r["aggregate_db"], 10 * math.log10(50.5), places=6)   # mean in linear power first
        self.assertNotAlmostEqual(r["aggregate_db"], 10.0, places=1)                  # mean of the dB values would be 10

    def test_reason_bits_and_aggregation(self):
        power = np.full((4, 4), 0.05, "float32")
        mask = np.ones((4, 4), "uint8")
        exc = np.zeros((4, 4), "uint8")
        mask[0, 0] = 255
        mask[0, 1] = 0
        exc[1, 0] = 2
        power[1, 1] = np.nan
        bits = bs.sample_reasons(power, mask, exc)
        self.assertEqual(bits[0, 0], bs.REASONS["outside_acquisition"])
        self.assertEqual(bits[0, 1], bs.REASONS["not_fully_focused"])
        self.assertEqual(bits[1, 0], bs.REASONS["instrument_anomaly"])
        self.assertEqual(bits[1, 1], bs.REASONS["invalid_value"])
        cell, cbits, n = bs.aggregate_power(power, bits, 2, 0.75)
        self.assertTrue(np.isnan(cell[0, 0]))                                  # 0 valid of 4
        self.assertEqual(cbits[0, 0] & bs.REASONS["insufficient_subpixel_coverage"], 0)   # no valid sample at all
        self.assertTrue(cbits[0, 0] & bs.REASONS["outside_acquisition"])
        self.assertEqual(cbits[1, 1], 0)
        self.assertAlmostEqual(float(cell[1, 1]), 0.05, places=6)
        power2 = power.copy()
        bits2 = bs.sample_reasons(power2, np.ones((4, 4), "uint8"), np.zeros((4, 4), "uint8"))
        bits2[2, 2] = bs.REASONS["invalid_value"]                              # 3 valid of 4 = 0.75: still observed
        self.assertEqual(bs.aggregate_power(power2, bits2, 2, 0.75)[1][1, 1], 0)
        bits2[2, 3] = bs.REASONS["invalid_value"]                              # 2 valid: insufficient coverage
        self.assertTrue(bs.aggregate_power(power2, bits2, 2, 0.75)[1][1, 1] & bs.REASONS["insufficient_subpixel_coverage"])

    def test_validity_bits_of_the_p05036_exception_mask_are_not_anomalies(self):
        power = np.full((2, 2), 0.05, "float32")
        mask = np.ones((2, 2), "uint8")
        exc = np.full((2, 2), 768, "uint16")                      # HH (256) and HV (512) fully focused, no exception code
        self.assertTrue((bs.sample_reasons(power, mask, exc, 256) == 0).all())
        self.assertTrue((bs.sample_reasons(power, mask, exc, 512) == 0).all())
        exc[0, 0] = 512                                            # HH validity bit cleared: partially focused for HH only
        self.assertEqual(bs.sample_reasons(power, mask, exc, 256)[0, 0], bs.REASONS["not_fully_focused"])
        self.assertEqual(bs.sample_reasons(power, mask, exc, 512)[0, 0], 0)
        exc[1, 1] = 768 + 2                                        # a real exception code in the low byte
        self.assertEqual(bs.sample_reasons(power, mask, exc, 256)[1, 1], bs.REASONS["instrument_anomaly"])
        # without the documented validity bits (P05023) any non-zero value is an anomaly, as before
        self.assertEqual(bs.sample_reasons(power, mask, np.full((2, 2), 2, "uint8"))[0, 0], bs.REASONS["instrument_anomaly"])

    def test_pair_aggregation_uses_the_samples_valid_on_both_dates(self):
        """The review's counter-example: an unchanged surface [[1, 1], [1, 100]] with a different sample masked on each date."""
        surf = np.array([[1.0, 1.0], [1.0, 100.0]])
        ok = np.zeros((2, 2), "uint16")
        masked_a, masked_b = ok.copy(), ok.copy()
        masked_a[0, 0] = bs.REASONS["invalid_value"]
        masked_b[1, 1] = bs.REASONS["invalid_value"]
        # previous behaviour (each date averaged over its own valid samples): a spurious change of 15.3 dB (+15.3 with the masks swapped)
        ca, _, _ = bs.aggregate_power(surf, masked_a, 2, 0.75)
        cb, _, _ = bs.aggregate_power(surf, masked_b, 2, 0.75)
        self.assertAlmostEqual(abs(float(10 * np.log10(cb[0, 0] / ca[0, 0]))), 15.315, places=2)
        # now: only 2 of 4 native samples are common, below the 3 of 4 required: the cell is not observed, with its reason
        a, b, bits, n = bs.aggregate_pair(surf, masked_a, surf, masked_b, 2, 0.75)
        self.assertTrue(np.isnan(a[0, 0]) and np.isnan(b[0, 0]))
        self.assertEqual(int(n[0, 0]), 2)
        self.assertTrue(bits[0, 0] & bs.REASONS["insufficient_subpixel_coverage"])
        self.assertTrue(np.isnan(bs.delta_db(a, b, bits == 0)).all())
        # 3 of 4 common: both dates averaged over the same 3 samples, an unchanged surface gives 0 dB
        masked_c = ok.copy()
        masked_c[1, 1] = bs.REASONS["invalid_value"]
        a, b, bits, n = bs.aggregate_pair(surf, ok, surf, masked_c, 2, 0.75)
        self.assertEqual(int(n[0, 0]), 3)
        self.assertEqual(int(bits[0, 0]), 0)
        self.assertAlmostEqual(float(bs.delta_db(a, b, bits == 0)[0, 0]), 0.0, places=6)
        # a real change on the common samples is still measured: second date twice as bright on the 3 common samples
        a, b, bits, _ = bs.aggregate_pair(surf, ok, np.where(masked_c == 0, surf * 2, surf), masked_c, 2, 0.75)
        self.assertAlmostEqual(float(bs.delta_db(a, b, bits == 0)[0, 0]), 3.0103, places=3)
        # the same rules hold for a second channel with its own mask (HV)
        a, b, bits, n = bs.aggregate_pair(surf * 0.2, masked_a, surf * 0.2, masked_b, 2, 0.75)
        self.assertTrue(np.isnan(a[0, 0]))

    def test_noise_floor_is_a_reason_not_a_zero(self):
        p = np.array([[0.001, 0.05]], "float32")
        nebs = np.full((1, 2), 0.0008, "float32")
        bits = bs.mark_noise(p, np.zeros((1, 2), "uint16"), nebs, 2.0)
        self.assertTrue(bits[0, 0] & bs.REASONS["near_noise_floor"])
        self.assertEqual(bits[0, 1], 0)

    def test_expected_speckle_sigma(self):
        self.assertAlmostEqual(bs.expected_speckle_sigma_db(1.0), 10 / math.log(10) * math.sqrt(2), places=9)


class GcovWindow(unittest.TestCase):
    def test_window_edges_are_on_the_20m_grid(self):
        x = 422645.0 + 10.0 * np.arange(200)          # centres at 5 mod 10 -> edges at multiples of 10
        y = 3787915.0 - 10.0 * np.arange(200)
        sl = gcov_subset.aligned_window(x, y, (422700.0, 3786500.0, 423300.0, 3787000.0))
        r, c = sl
        self.assertEqual((x[c.start] - 5) % 20, 0)
        self.assertEqual((y[r.start] + 5) % 20, 0)
        self.assertEqual((c.stop - c.start) % 2, 0)
        self.assertEqual((r.stop - r.start) % 2, 0)


class TemporalReference(unittest.TestCase):
    def test_disjoint_baseline_excludes_shared_acquisitions(self):
        pairs = [("a", "b"), ("b", "c"), ("c", "d"), ("d", "e"), ("e", "f")]
        self.assertEqual(temporal.disjoint_baseline(("c", "d"), pairs), [("a", "b"), ("e", "f")])

    def test_mutually_disjoint_selection_is_deterministic_value_free_and_pairwise_disjoint(self):
        from datetime import date, timedelta
        ids = list("abcdefghi")
        pairs = {(ids[i], ids[i + 1]): (date(2026, 1, 1) + timedelta(days=12 * i)).isoformat() for i in range(8)}
        target = ("e", "f")
        got = temporal.select_mutually_disjoint(target, pairs[target], pairs)
        flat = [x for p in got for x in p]
        self.assertEqual(len(flat), len(set(flat)))                       # no two reference pairs share an acquisition
        self.assertTrue(set(flat).isdisjoint(target))
        self.assertEqual(len(got), 3)
        reversed_ = dict(reversed(list(pairs.items())))
        self.assertEqual(got, temporal.select_mutually_disjoint(target, pairs[target], reversed_))     # no dependence on input order
        past = temporal.select_mutually_disjoint(target, pairs[target], pairs, past_only=True)
        self.assertTrue(all(pairs[p] < pairs[target] for p in past))
        # 4 pairs share no acquisition with the target but only 2 are mutually disjoint: the old count overstated the references
        short = {(ids[i], ids[i + 1]): (date(2026, 1, 1) + timedelta(days=12 * i)).isoformat() for i in range(6)}
        t2 = ("c", "d")
        self.assertEqual(len(temporal.disjoint_baseline(t2, list(short))), 3)
        self.assertEqual(len(temporal.select_mutually_disjoint(t2, short[t2], short)), 2)

    def test_baseline_median_needs_enough_pairs_per_cell(self):
        stack = [np.array([[1.0, np.nan]]), np.array([[3.0, np.nan]]), np.array([[5.0, 1.0]])]
        m = temporal.baseline_median(stack, 3)
        self.assertEqual(m[0, 0], 3.0)
        self.assertTrue(np.isnan(m[0, 1]))

    def test_known_change_is_flagged_and_control_rate_is_measured(self):
        rng = np.random.default_rng(1)
        shape = (200, 200)
        delta = rng.normal(0, 0.5, shape)
        base = np.zeros(shape)
        study_m = np.zeros(shape, bool)
        study_m[:, :100] = True
        control = ~study_m
        delta[50:60, 20:30] -= 4.0                                  # 100 cells, 8 sigma darker
        calib = stats.checkerboard(shape, 20)
        res = temporal.flag_residual(delta.astype("float32"), base.astype("float32"), control, calib, 3.0, 500)
        self.assertEqual(res["status"], "ok")
        self.assertAlmostEqual(res["sigma_db"], 0.5, delta=0.05)
        self.assertGreaterEqual(int((res["flagged"] & (res["direction"] == -1))[50:60, 20:30].sum()), 98)
        self.assertLess(res["evaluation_rate"], 0.01)               # ~0.27 % expected for a Gaussian at 3 sigma
        self.assertEqual(int((res["direction"] == 1)[50:60, 20:30].sum()), 0)

    def test_too_small_control_is_refused(self):
        shape = (20, 20)
        c = np.zeros(shape, bool)
        c[:5] = True
        res = temporal.flag_residual(np.zeros(shape, "float32"), np.zeros(shape, "float32"), c, stats.checkerboard(shape, 2), 3.0, 500)
        self.assertEqual(res["status"], "insufficient_control")


class ReferenceProtocol(unittest.TestCase):
    """SYNTHETIC units and annotations with known answers."""

    def _units(self, n_groups=4, per=40, extra_not_observable_group=False):
        units = []
        for g in range(n_groups):
            for stratum, pi in (("flagged_study", 0.5), ("unflagged_study", 0.1)):
                for i in range(per):
                    units.append({"public_id": f"U{g}{stratum[:2]}{i:03d}", "window_id": f"w{g}", "stratum": stratum, "group": f"g{g}",
                                  "inclusion_probability": pi, "stratum_frame_size": int(per / pi)})
        if extra_not_observable_group:
            units.append({"public_id": "Unobs0", "window_id": "wX", "stratum": "not_observable", "group": "gX",
                          "inclusion_probability": 1.0, "stratum_frame_size": 1})
        return units

    def _ann(self, units, p_f, p_u, source="human", blind=True):
        out = []
        for i, u in enumerate(units):
            p = p_f if u["stratum"].startswith("flagged") else p_u
            lab = "change_visible" if (i * 0.6180339) % 1 < p else "no_change_visible"
            out.append({"unit_id": u["public_id"], "label": lab, "source": source, "blind_to_radar": blind})
        return out

    def test_frame_excludes_calibration_touching_and_minority_flagged_blocks(self):
        shape = (30, 30)
        flagged = np.zeros(shape, bool)
        flagged[0:6, 0:6] = True
        flagged[12:14, 3:5] = True                                       # 4 of 9 cells: a mixed block
        valid = np.ones(shape, bool)
        valid[9:12, 9:12] = False
        study_m = np.zeros(shape, bool)
        study_m[:, :18] = True
        control = ~study_m
        calib = stats.checkerboard(shape, 6)
        ctrl_eval = control & ~calib
        fr, counters, vmap, fmap = refs.frame(flagged, valid, study_m, ctrl_eval)
        self.assertEqual(len(fr["flagged_study"]), 4)                    # 6 x 6 cells = 2 x 2 blocks of 3 x 3
        self.assertGreater(counters["study_excluded_minority_flagged"], 0)       # the 4-of-9 block is excluded and counted
        self.assertGreater(len(fr["not_observable"]), 0)
        for s_ in ("flagged_control", "unflagged_control", "not_observable"):
            for r, c in fr[s_]:
                blk = np.zeros(shape, bool)
                blk[r * 3:r * 3 + 3, c * 3:c * 3 + 3] = True
                if s_ != "not_observable" or (blk & control).any():
                    self.assertFalse((blk & calib & control).any(), f"{s_} block {(r, c)} touches calibration")
        for r, c in np.vstack([fr["unflagged_control"], fr["flagged_control"]]) if len(fr["unflagged_control"]) else []:
            blk = np.zeros(shape, bool)
            blk[r * 3:r * 3 + 3, c * 3:c * 3 + 3] = True
            self.assertTrue((blk <= ctrl_eval).all())                    # entirely in the evaluation part

    def test_dependence_groups_follow_shared_scenes_not_identical_pairs(self):
        g = refs.dependence_groups({"w1": ("A", "B"), "w2": ("B", "C"), "w3": ("D", "E"), "w4": ("A", "B")})
        self.assertEqual(g["w1"], g["w2"])                               # w2 shares scene B with w1 although its pair is different
        self.assertEqual(g["w1"], g["w4"])
        self.assertNotEqual(g["w1"], g["w3"])

    def test_site_appears_once_per_lot_and_draw_is_reproducible(self):
        cands = []
        for w, grp in (("w1", "G1"), ("w2", "G1"), ("w3", "G2")):
            for r in range(10):
                cands.append({"lot": "strict_reserve", "mode": "strict", "role": "reserve", "window_id": w, "group": grp,
                              "stratum": "unflagged_study", "block_row": r, "block_col": 0})
        units, cells = refs.draw(cands, 8, seed=5)
        sites = [(u["lot"], u["block_row"], u["block_col"]) for u in units]
        self.assertEqual(len(sites), len(set(sites)))                    # a repeated place never counts twice
        self.assertEqual(sum(c["frame_size"] for c in cells), 10)        # 30 occurrences, 10 sites
        again, _ = refs.draw(cands, 8, seed=5)
        self.assertEqual([u["internal_id"] for u in units], [u["internal_id"] for u in again])
        for u in units:
            n_g = sum(1 for v in units if v["group"] == u["group"])
            self.assertAlmostEqual(u["inclusion_probability"], n_g / u["stratum_frame_size"], places=9)

    def test_public_ids_depend_on_the_whole_identity_and_do_not_carry_or_sort_by_stratum(self):
        units = [{"internal_id": f"strict_reserve:G1:{st}:{i}_0", "stratum": st, "lot": "strict_reserve", "date": "2026-08-13"}
                 for st in ("flagged_study", "unflagged_study", "flagged_control") for i in range(30)]
        ident = lambda u: refs.canonical({"i": u["internal_id"], "date": u["date"], "scene": "S2C_A"})   # noqa: E731
        pub = refs.public_ids(units, ident, seed=9)
        ids = [u["public_id"] for u in pub]
        self.assertEqual(len(set(ids)), len(ids))
        self.assertTrue(all(re.fullmatch(r"U[0-9a-f]{10,}", i) for i in ids))
        for tok in ("flag", "study", "control", "strict"):
            self.assertFalse(any(tok in i for i in ids))
        order = [u["stratum"] for u in pub]
        self.assertGreater(1 + sum(1 for a_, b_ in zip(order, order[1:]) if a_ != b_), 20)   # shuffled: strata interleaved
        again = refs.public_ids(units, ident, seed=9)
        self.assertEqual(ids, [u["public_id"] for u in again])                               # same identity, same ids
        moved = refs.public_ids([{**u, "date": "2026-08-14"} for u in units], ident, seed=9)  # only a date changes ...
        self.assertTrue(set(ids).isdisjoint(u["public_id"] for u in moved))                  # ... every id changes

    def test_without_annotations_nothing_is_evaluated(self):
        r = refs.evaluate(self._units(), [])
        self.assertEqual(r["status"], "insufficient_reference")
        self.assertIsNone(r["metrics"])

    def test_agent_or_unblinded_annotations_never_count(self):
        units = self._units()
        for src, blind in (("agent", True), ("automated", True), ("human", False)):
            r = refs.evaluate(units, self._ann(units, 0.8, 0.1, source=src, blind=blind))
            self.assertEqual(r["status"], "insufficient_reference", (src, blind))
            self.assertEqual(r["n_annotated_counted"], 0)

    def test_groups_must_carry_metric_units_not_only_not_observable_ones(self):
        units = self._units(n_groups=2, extra_not_observable_group=True)
        ann = self._ann(units, 0.8, 0.1)
        ann.append({"unit_id": "Unobs0", "label": "no_change_visible", "source": "human", "blind_to_radar": True})
        r = refs.evaluate(units, ann)
        self.assertEqual(r["n_groups"], 2)                               # the third group holds only a not_observable unit
        self.assertEqual(r["status"], "insufficient_reference")
        self.assertTrue(any("independent_groups_with_metric_units" in m for m in r["missing"]))

    def test_too_few_independent_groups_is_refused(self):
        units = self._units(n_groups=2)
        r = refs.evaluate(units, self._ann(units, 0.8, 0.1))
        self.assertEqual(r["status"], "insufficient_reference")

    def test_weighted_evaluation_known_answer_and_scope(self):
        units = self._units()
        r = refs.evaluate(units, self._ann(units, 0.8, 0.1), reps=200)
        self.assertEqual(r["status"], "evaluated")
        m = r["metrics"]
        self.assertAlmostEqual(m["precision_of_flagged_units"], 0.8, delta=0.08)
        self.assertAlmostEqual(m["visible_change_rate_in_unflagged_units"], 0.1, delta=0.06)
        self.assertNotIn("recall", m)                                    # no recall over the whole mine is claimed
        self.assertIn("not a recall over the whole mine", r["scope"])
        self.assertIn("dependence group", r["intervals"]["resampled_unit"])
        lo, hi = m["bounds_if_indeterminate_or_unanswered_counted"]["precision_of_flagged_units"]
        self.assertLessEqual(lo, m["precision_of_flagged_units"] + 1e-9)
        self.assertGreaterEqual(hi, m["precision_of_flagged_units"] - 1e-9)

    def test_indeterminate_units_widen_the_bounds(self):
        units = self._units()
        ann = self._ann(units, 0.8, 0.1)
        for a_ in ann[::5]:
            a_["label"] = "indeterminate"
        r = refs.evaluate(units, ann, reps=100)
        lo, hi = r["metrics"]["bounds_if_indeterminate_or_unanswered_counted"]["precision_of_flagged_units"]
        self.assertGreater(hi - lo, 0.05)
        self.assertGreater(r["indeterminate_rate"], 0.15)

    def test_metadata_types_are_strict(self):
        good = {"packet_id": "PK-1", "packet_manifest_sha256": "0" * 64, "reference_id": "R", "reviewer": "x", "reviewer_independent": True, "annotators": ["x"], "blind_attestation": True, "method": "m",
                "rights": "r", "source": "s", "date_start": "2026-01-01", "date_end": "2026-01-02"}
        self.assertEqual(refs.validate_meta(good), [])
        for bad in ({"reviewer_independent": "false"}, {"reviewer_independent": "true"}, {"reviewer_independent": 1}, {"blind_attestation": "yes"},
                    {"reviewer_independent": False}, {"annotators": []}, {"date_end": "2025-01-01"}, {"date_start": "yesterday"}, {"method": None}):
            self.assertTrue(refs.validate_meta({**good, **bad}), bad)    # a string or a number is never read as a boolean
        units = self._units()
        res = refs.evaluate(units, self._ann(units, 0.8, 0.1), reps=50)
        with self.assertRaises(ValueError):
            refs.to_reference_evidence(res, {**good, "reviewer_independent": "false"}, units, "x", "g.geojson")
        self.assertTrue(refs.to_reference_evidence(res, good, units, "x", "g.geojson").effective())      # fixture only

    def test_annotation_file_errors_make_the_file_unusable(self):
        fp = {"U1": "aaaaaaaaaaaa", "U2": "bbbbbbbbbbbb"}
        base = {"packet_id": "PK-1", "unit_fingerprint": "aaaaaaaaaaaa", "source": "human", "annotator": "a", "blind_to_radar": "true", "annotated_utc": "2026-01-01"}
        rows = [{**base, "unit_id": "U1", "label": "change_visible"},
                {**base, "unit_id": "U1", "label": "no_change_visible"},
                {**base, "unit_id": "U9", "label": "change_visible"},
                {**base, "unit_id": "U2", "unit_fingerprint": "bbbbbbbbbbbb", "label": "maybe", "source": "robot", "annotator": "", "blind_to_radar": "perhaps", "annotated_utc": "soon"}]
        _, err = refs.parse_annotations(rows, fp, "PK-1", ["a"])
        text = " | ".join(err)
        for needle in ("duplicate", "unknown unit_id", "label", "source", "blind_to_radar", "annotator missing", "ISO"):
            self.assertIn(needle, text)
        _, err2 = refs.parse_annotations([{**rows[0], "annotator": "stranger"}], fp, "PK-1", ["a"])
        self.assertTrue(any("not declared" in e for e in err2))

    def test_answers_of_another_packet_or_with_a_changed_unit_fingerprint_are_refused(self):
        fp = {"U1": "aaaaaaaaaaaa"}
        row = {"packet_id": "PK-1", "unit_id": "U1", "unit_fingerprint": "aaaaaaaaaaaa", "label": "change_visible", "source": "human", "annotator": "a",
               "blind_to_radar": "true", "annotated_utc": "2026-01-01"}
        ok, err = refs.parse_annotations([row], fp, "PK-1", ["a"])
        self.assertEqual((len(ok), err), (1, []))
        _, e1 = refs.parse_annotations([{**row, "packet_id": "PK-OLD"}], fp, "PK-1", ["a"])
        self.assertTrue(any("is not the packet" in e for e in e1))
        _, e2 = refs.parse_annotations([{**row, "unit_fingerprint": "cccccccccccc"}], fp, "PK-1", ["a"])
        self.assertTrue(any("scene, date or image changed" in e for e in e2))
        _, e3 = refs.parse_annotations([{**row, "packet_id": ""}], fp, "PK-1", ["a"])
        self.assertTrue(e3)


class UnitRule(unittest.TestCase):
    """The nominal majority rule at its limits (SYNTHETIC 3 x 3 blocks)."""

    def _classify(self, n_valid, n_flagged):
        valid = np.zeros((3, 3), bool)
        flagged = np.zeros((3, 3), bool)
        valid.flat[:n_valid] = True
        flagged.flat[:n_flagged] = True                                  # flagged cells are the first valid cells
        full = np.ones((3, 3), bool)
        fr, counters, v, f = refs.frame(flagged & valid, valid, full, np.zeros((3, 3), bool))
        names = [s_ for s_ in ("flagged_study", "unflagged_study", "not_observable") if len(fr[s_])]   # "flagged", "unflagged", "not"
        return (names[0].split("_")[0] if names else "excluded"), counters, int(v[0, 0]), int(f[0, 0])

    def test_validity_thresholds_4_5_and_9_of_9(self):
        self.assertEqual(self._classify(4, 4)[0], "excluded")            # 4/9 valid: too few valid cells to be flagged
        self.assertEqual(self._classify(5, 5)[0], "flagged")             # 5/9 valid, all flagged
        self.assertEqual(self._classify(9, 9)[0], "flagged")
        self.assertEqual(self._classify(9, 0)[0], "unflagged")           # fully observed, nothing flagged
        self.assertEqual(self._classify(8, 0)[0], "excluded")            # unflagged but partly observed
        self.assertEqual(self._classify(2, 0)[0], "not")      # fewer than 3 valid cells
        self.assertEqual(self._classify(3, 0)[0], "excluded")

    def test_majority_reached_or_not_and_mixed_blocks(self):
        self.assertEqual(self._classify(9, 5)[0], "flagged")             # 5 of 9: majority reached (mixed)
        self.assertEqual(self._classify(9, 4)[0], "excluded")            # 4 of 9: majority not reached
        self.assertEqual(self._classify(6, 3)[0], "flagged")             # exactly half of the valid cells counts
        self.assertEqual(self._classify(7, 3)[0], "excluded")            # 3 of 7 is below half
        cls, counters, nv, nf = self._classify(9, 5)
        self.assertEqual((nv, nf), (9, 5))
        self.assertEqual(counters["study_flagged_mixed"], 1)             # recorded as mixed, not as fully flagged
        cls, counters, nv, nf = self._classify(9, 9)
        self.assertEqual(counters["study_flagged_mixed"], 0)             # the fully flagged block is not mixed
        cls, counters, nv, nf = self._classify(5, 3)
        self.assertEqual((cls, counters["study_flagged_partly_observed"]), ("flagged", 1))   # partly observed flagged unit is identified

    def test_rule_text_does_not_claim_homogeneity(self):
        text = refs.UNIT_RULE_TEXT.lower()
        self.assertIn("mixed", text)
        self.assertNotIn("homogeneous", text)
        for path in ("references.py", "packet.py", "report.py"):
            src = (ROOT / "src" / "nasa_in_mining" / "surface" / path).read_text(encoding="utf-8").lower()
            self.assertNotIn("homogeneous 60 m", src)
            self.assertNotIn("homogeneous eligible", src)


class BoundaryDossier(unittest.TestCase):
    def test_review_states_need_evidence_and_default_is_pending(self):
        tmp = Path(tempfile.mkdtemp(prefix="boundary_"))
        zones = ROOT / "tests" / "_zones.json"
        zpath = tmp / "zones.geojson"
        zpath.write_text(json.dumps(sf.fx._zones()), encoding="utf-8")
        rev = boundary.build(zpath, tmp / "out", None, None, None)
        self.assertEqual(rev["state"], "historical_map")
        self.assertEqual(rev["review"]["status"], "pending_human_review")
        self.assertEqual(rev["classes"]["visible_excavations"], "not_identified")
        inp = tmp / "review.json"
        inp.write_text(json.dumps({"state": "remote_sensing_reviewed", "reviewer": "x"}), encoding="utf-8")
        with self.assertRaises(ValueError):                                # no imagery date, source, evidence
            boundary.build(zpath, tmp / "out2", None, None, inp)
        inp.write_text(json.dumps({"state": "operator_confirmed"}), encoding="utf-8")
        with self.assertRaises(ValueError):
            boundary.build(zpath, tmp / "out3", None, None, inp)


class NativeSupport(unittest.TestCase):
    def test_pipeline_does_not_invent_change_from_different_masked_samples(self):
        tmp = Path(tempfile.mkdtemp(prefix="surface_native_"))
        data = tmp / "data"
        sf.series(data, sf.DATES_8[:3], 44, 18, "ascending", hetero=True)
        case = sf.write_case(tmp / "cases" / "syn", [sf.BATCH_ASC])
        st = study.run(case, data, repo_root=tmp, run_id="N1", publish=False)
        import rasterio
        for w in st.windows:
            for pol in ("HH",):
                with rasterio.open(case / "runs" / "N1" / "rasters" / f"delta_db_{pol}_{w.window_id}.tif") as src:
                    d = np.ma.compressed(src.read(1, masked=True).astype("float64")) * src.scales[0]
                self.assertGreater(d.size, 10000)                                 # most cells remain observed
                self.assertLess(np.abs(d).max(), 3.5)                             # noise only (sigma ~0.6 dB), no +15 dB artefacts
        # the old per-date averaging WOULD have produced such artefacts on the same data
        from rasterio import open as ropen
        folders = sorted((data / "GCOV").iterdir())
        cells = []
        for fo in folders[:2]:
            with ropen(fo / "HHHH.tif") as a_, ropen(fo / "mask.tif") as m_:
                pw, mk = a_.read(1), m_.read(1)
            cells.append(bs.aggregate_power(pw, bs.sample_reasons(pw, mk, None), 2, 0.75)[0])
        old = bs.delta_db(cells[0], cells[1], np.isfinite(cells[0]) & np.isfinite(cells[1]))
        self.assertGreater(np.nanmax(np.abs(old)), 10.0)


class SurfacePipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="surface_case_"))
        cls.data = cls.tmp / "data"
        sf.series(cls.data, sf.DATES_8, 44, 18, "ascending", change_from=4, bad_date=7)      # 8th date: nothing focused
        sf.series(cls.data, sf.DATES_8[:7], 23, 72, "descending")                            # 7 dates: 6 pairs, at most 2 mutually disjoint
        sf.s2_scenes(cls.data, sf.optical_pairs(sf.DATES_8))                                 # strict optical pairs: three groups, no scene shared
        cls.case = sf.write_case(cls.tmp / "cases" / "syn", [sf.BATCH_ASC, sf.BATCH_DESC],
                                 development_windows=[["ascending", sf.DATES_8[8], sf.DATES_8[9]]])
        cls.study = study.run(cls.case, cls.data, repo_root=cls.tmp, run_id="T1")
        cls.folder = cls.case / "runs" / "T1"

    def win(self, direction, d0):
        return next(w for w in self.study.windows if w.direction == direction and w.before_date == d0)

    def test_contract_round_trip_and_verification(self):
        again = SurfaceStudy.model_validate_json((self.folder / "study.json").read_text(encoding="utf-8"))
        self.assertEqual(again.study_id, "synthetic-surface-test")
        self.assertTrue((self.folder / "VERIFIED").exists())
        self.assertEqual(study.verify_run(self.folder, again), [])
        self.assertTrue((self.case / "output" / "study.json").exists())          # published after verification

    def test_known_step_change_is_measured_and_flagged(self):
        w = self.win("ascending", sf.DATES_8[3])                                 # (d3, d4): the darkening happens here
        hh = next(p for p in w.pols if p.pol == "HH")
        self.assertEqual(hh.baseline.status, "ok")
        self.assertGreaterEqual(hh.baseline.n_pairs, 3)
        self.assertLess(hh.flags.darker_area_km2.value, 0.30)
        self.assertGreater(hh.flags.darker_area_km2.value, 0.22)                 # 0.25 km2 darkened by 3.98 dB
        self.assertLess(hh.flags.brighter_area_km2.value, 0.02)
        self.assertGreater(hh.flags.ratio.value, 5)
        quiet = self.win("ascending", sf.DATES_8[1])
        self.assertLess(next(p for p in quiet.pols if p.pol == "HH").flags.darker_area_km2.value, 0.05)
        agg = next(z for z in hh.zones if z.zone_id == "study").aggregate_db.value
        expected = 10 * math.log10((0.9375 + 0.0625 * 0.4))                       # 6.25 % of the study area darkened
        self.assertAlmostEqual(agg, expected, delta=0.05)

    def test_insufficient_baseline_is_stated_not_zero_and_the_previous_rule_is_a_named_comparison(self):
        w = self.win("descending", sf.DATES_8[0])
        hh = next(p for p in w.pols if p.pol == "HH")
        # 4 reference pairs share no acquisition with the target, but only 2 are mutually disjoint: the primary reference refuses
        self.assertEqual(hh.baseline.status, "insufficient_baseline")
        self.assertEqual(hh.baseline.method, "mutually_disjoint")
        self.assertEqual(hh.baseline.n_pairs, 2)
        self.assertIsNone(hh.flags)
        self.assertIsNotNone(hh.study_minus_control_db.value)                    # the descriptive change is still given
        v1 = next(a for a in hh.alternatives if a.method == "v1_shared_among_references")
        self.assertEqual((v1.baseline.status, v1.baseline.n_pairs), ("ok", 4))   # the old rule would have flagged it
        self.assertIsNotNone(v1.flags)
        c = next(c for c in self.study.conclusions if c.zone_id == "study")
        self.assertEqual(c.radar_variation, "measured")                          # from the ascending windows

    def test_primary_reference_pairs_share_no_acquisition_with_each_other(self):
        for w in self.study.windows:
            for p in w.pols:
                if p.pol == "HH" and p.baseline.status == "ok":
                    acq = []
                    for pid in p.baseline.pair_ids:
                        ref = next(x for x in self.study.windows if x.window_id == pid)
                        acq += [ref.before_id, ref.after_id]
                    self.assertEqual(len(acq), len(set(acq)), w.window_id)
                    self.assertGreaterEqual(p.baseline.n_pairs, 3)
                    self.assertTrue({w.before_id, w.after_id}.isdisjoint(acq))

    def test_past_only_variant_needs_enough_earlier_pairs(self):
        early = self.win("ascending", sf.DATES_8[3])
        hh = next(p for p in early.pols if p.pol == "HH")
        past = next(a for a in hh.alternatives if a.method == "past_only_mutually_disjoint")
        self.assertEqual(past.baseline.status, "insufficient_baseline")          # only (d0,d1) or (d1,d2) precede: not three

    def test_rejected_date_keeps_its_quality_layer_and_its_reasons(self):
        bad = next(a for a in self.study.acquisitions if a.status == "rejected")
        self.assertIn("not_fully_focused", bad.reasons)
        for d0 in (sf.DATES_8[6], sf.DATES_8[7]):
            w = self.win("ascending", d0)
            self.assertEqual(w.status, "rejected")
            self.assertTrue(w.quality_layer_id)
            self.assertTrue((self.folder / next(l.url for l in self.study.layers if l.id == w.quality_layer_id)).exists())
            self.assertTrue(all(p.status == "unavailable" and p.flags is None for p in w.pols))
        import rasterio
        with rasterio.open(self.folder / "rasters" / f"quality_HH_{self.win('ascending', sf.DATES_8[6]).window_id}.tif") as src:
            q = src.read(1)
        self.assertTrue((q != 0).mean() > 0.99)                                  # every cell carries a reason, none is "stable"

    def test_quality_bits_agree_with_the_statistics_mask(self):
        w = self.win("ascending", sf.DATES_8[3])
        import rasterio
        with rasterio.open(self.folder / "rasters" / f"quality_HH_{w.window_id}.tif") as src:
            q = src.read(1)
        with rasterio.open(self.folder / "rasters" / f"delta_db_HH_{w.window_id}.tif") as src:
            d = src.read(1, masked=True)
            self.assertEqual(src.scales[0], 0.05)
        self.assertTrue(((q == 0) == ~np.ma.getmaskarray(d)).all())              # same pixels in the layer and the numbers
        decoded = d.astype("float64") * 0.05                                      # the scale of the file gives dB
        self.assertLess(abs(float(np.ma.median(decoded[np.ma.getmaskarray(d) == 0]))), 1.0)   # a quiet window: small variations

    def test_hv_noise_exclusion_is_a_reason(self):
        w = self.win("ascending", sf.DATES_8[1])
        hv = next(p for p in w.pols if p.pol == "HV")
        self.assertEqual(next(z for z in hv.zones if z.zone_id == "study").observed_fraction.value, 1.0)   # NEBS far below the power

    def test_reference_state_is_pending_with_lots_kept_apart(self):
        ref = self.study.references
        self.assertEqual(ref.status, "awaiting_annotations")
        self.assertEqual(self.study.evidence.references, [])
        lots = {l.lot_id: l for l in ref.lots}
        self.assertIn("strict_reserve", lots)
        self.assertIn("strict_development", lots)                                # the (d8, d9) window is a development window
        self.assertTrue(lots["strict_reserve"].can_support_validation)
        self.assertFalse(lots["strict_development"].can_support_validation)
        self.assertEqual(lots["strict_reserve"].n_groups, 2)
        self.assertTrue(any("independent_groups" in m for m in lots["strict_reserve"].missing))   # 2 groups: below the minimum of 3
        self.assertIn("never delivered", ref.previous_packet_status)

    def test_annotator_package_is_non_empty_opaque_and_leak_free(self):
        ann = self.folder / "annotation" / "annotator"
        packet = json.loads((ann / "units.geojson").read_text(encoding="utf-8"))
        self.assertGreater(len(packet["features"]), 20)
        frame = json.loads((self.folder / "annotation" / "analyst" / "sampling_frame.json").read_text(encoding="utf-8"))
        strata = {u["stratum"] for u in frame["units"]}
        self.assertGreaterEqual(len(strata), 2)                                  # a real, non-empty packet with several strata
        self.assertEqual(packet_leaks(ann), [])
        ids = [f["id"] for f in packet["features"]]
        self.assertTrue(all(re.fullmatch(r"U[0-9a-f]{10,}", i) for i in ids))
        for f in (ann / "chips").iterdir():
            self.assertRegex(f.name, r"^U[0-9a-f]{10,}_[12]\.png$")             # chip names carry nothing but the opaque id
        form = (ann / "annotation_form.csv").read_text(encoding="utf-8")
        self.assertEqual([r.split(",")[1] for r in form.strip().splitlines()[1:]], ids)    # same shuffled order everywhere
        order = [next(u["stratum"] for u in frame["units"] if u["public_id"] == i) for i in ids]
        self.assertGreater(1 + sum(1 for a_, b_ in zip(order, order[1:]) if a_ != b_), 5)   # not grouped by stratum
        with zipfile.ZipFile(self.folder / "annotation" / "annotator_package.zip") as z:
            names = z.namelist()
        self.assertTrue(any(n.endswith("units.geojson") for n in names))
        self.assertFalse(any("analyst" in n for n in names))                     # the analyst table is never in the package

    def test_control_units_lie_wholly_outside_calibration_and_its_margin(self):
        from scipy import ndimage
        frame = json.loads((self.folder / "annotation" / "analyst" / "sampling_frame.json").read_text(encoding="utf-8"))
        calib = stats.checkerboard((fx300, fx300), 50)                           # 1 km blocks at 20 m
        near_calib = ndimage.binary_dilation(calib, iterations=1)
        controls = [u for u in frame["units"] if u["stratum"].endswith("_control")]
        studies = [u for u in frame["units"] if u["stratum"].endswith("_study")]
        self.assertGreater(len(controls), 0)
        for u in controls:
            r0, c0 = u["block_row"] * 3, u["block_col"] * 3
            self.assertFalse(near_calib[r0:r0 + 3, c0:c0 + 3].any(), u["internal_id"])
        self.assertGreater(len(studies), 0)

    def test_development_windows_and_strict_exploratory_are_separate_lots(self):
        frame = json.loads((self.folder / "annotation" / "analyst" / "sampling_frame.json").read_text(encoding="utf-8"))
        elig = json.loads((self.folder / "annotation" / "analyst" / "eligibility.json").read_text(encoding="utf-8"))
        dev = [r for r in elig if r.get("development_window")]
        self.assertEqual([r["lot"] for r in dev], ["strict_development"])
        reserve_units = [u for u in frame["units"] if u["lot"] == "strict_reserve"]
        self.assertTrue(all(u["window_id"] != dev[0]["window_id"] for u in reserve_units))
        self.assertFalse(any(u["lot"].endswith("_reserve") and u["role"] == "development" for u in frame["units"]))
        excluded = [r for r in elig if r["status"] == "excluded"]
        self.assertTrue(all(r["reason"] for r in elig))                          # every candidate has a stated reason
        self.assertGreater(len(excluded), 0)
        by_group = {}
        for r in elig:
            if r["status"] == "included":
                by_group.setdefault(r["group"], set()).add(r["optical_before"] + r["optical_after"])
        self.assertTrue(all(len(v) == 1 for v in by_group.values()))             # one optical pair per group here: no merged groups

    def _manifest(self, folder=None):
        return json.loads(((folder or self.folder) / "annotation" / "annotator" / "PACKET_MANIFEST.json").read_text(encoding="utf-8"))

    def _good_meta(self, man=None, folder=None):
        man = man or self._manifest(folder)
        f = (folder or self.folder) / "annotation" / "annotator" / "PACKET_MANIFEST.json"
        import hashlib
        return {"packet_id": man["packet_id"], "packet_manifest_sha256": hashlib.sha256(f.read_bytes()).hexdigest(), "reference_id": "RT", "reviewer": "t",
                "reviewer_independent": True, "annotators": ["t"], "blind_attestation": True, "method": "m", "rights": "r", "source": "s",
                "date_start": "2026-01-01", "date_end": "2026-01-02"}

    def _rows(self, man=None, label="change_visible", **over):
        man = man or self._manifest()
        return [{"packet_id": man["packet_id"], "unit_id": u["unit_id"], "unit_fingerprint": u["fingerprint"], "label": label, "source": "human", "annotator": "t",
                 "blind_to_radar": "true", "annotated_utc": "2026-11-17", **over} for u in man["units"]]

    def _run_with_annotations(self, meta, rows, run_id, data=None, packets=None, development=None):
        tmp = Path(tempfile.mkdtemp(prefix="surface_ann_"))
        dev = [["ascending", sf.DATES_8[8], sf.DATES_8[9]]] if development is None else development
        case = sf.write_case(tmp / "cases" / "syn", [sf.BATCH_ASC, sf.BATCH_DESC], development_windows=dev)
        ann = case / "annotations"
        ann.mkdir()
        (ann / "annotation_meta.json").write_text(json.dumps(meta), encoding="utf-8")
        cols = ["packet_id", "unit_id", "unit_fingerprint", "label", "source", "annotator", "blind_to_radar", "annotated_utc", "notes"]
        (ann / "annotations.csv").write_text(",".join(cols) + "\n" + "\n".join(",".join(str(r.get(c, "")) for c in cols) for r in rows) + "\n", encoding="utf-8")
        if packets:
            shutil.copytree(packets, case / "packets")
        return study.run(case, data or self.data, repo_root=tmp, run_id=run_id, publish=False)

    def test_a_non_empty_packet_imports_its_own_fixture_answers(self):
        """SYNTHETIC answers built from the packet itself: the import path accepts them (and still refuses to validate)."""
        man = self._manifest()
        rows = self._rows(man)
        rows += [{**rows[0], "source": "agent"}][:0]
        st = self._run_with_annotations(self._good_meta(man), rows, "A1")
        self.assertEqual(st.references.packet_id, man["packet_id"])               # rebuilt from the same inputs: same identity
        self.assertEqual(st.references.answers_packet_id, man["packet_id"])
        self.assertEqual(st.references.status, "annotated_insufficient")          # answers present, validation still refused (2 groups)
        self.assertEqual(st.evidence.references, [])
        self.assertTrue(all(l.status != "invalid_input" for l in st.references.lots))
        self.assertEqual(sum(l.n_annotated for l in st.references.lots), len(man["units"]))
        lot = next(l for l in st.references.lots if l.lot_id == "strict_reserve")
        self.assertNotEqual(lot.status, "evaluated")

    def test_packet_identity_is_reproducible_and_changes_with_scientific_content(self):
        man = self._manifest()
        again = study.run(sf.write_case(Path(tempfile.mkdtemp(prefix="surface_pid_")) / "cases" / "syn", [sf.BATCH_ASC, sf.BATCH_DESC],
                                        development_windows=[["ascending", sf.DATES_8[8], sf.DATES_8[9]]]),
                          self.data, repo_root=self.tmp, run_id="PID2", publish=False)
        self.assertEqual(again.references.packet_id, man["packet_id"])            # identical inputs: identical packet
        self.assertEqual(again.references.packet_manifest_sha256, self.study.references.packet_manifest_sha256)
        # only the optical images change (one scene brightened elsewhere): same lots/groups/strata/positions, new identity
        tmp = Path(tempfile.mkdtemp(prefix="surface_img_"))
        shutil.copytree(self.data, tmp / "data")
        scene = sorted((tmp / "data" / "S2").iterdir())[0]
        import rasterio
        with rasterio.open(scene / "stack.tif", "r+") as dst:
            arr = dst.read()
            arr[:, 100:200, 100:200] += 0.01                                      # the whole study square: every study chip changes
            dst.write(arr)
        prov = json.loads((scene / "provenance.json").read_text(encoding="utf-8"))
        prov["files"]["stack.tif"] = hashlib_sha(scene / "stack.tif")
        (scene / "provenance.json").write_text(json.dumps(prov), encoding="utf-8")
        case = sf.write_case(tmp / "cases" / "syn", [sf.BATCH_ASC, sf.BATCH_DESC], development_windows=[["ascending", sf.DATES_8[8], sf.DATES_8[9]]])
        changed = study.run(case, tmp / "data", repo_root=tmp, run_id="PID3", publish=False)
        # the radar assignment is untouched: strata, groups, lots are the same
        a = json.loads((self.folder / "annotation" / "analyst" / "sampling_frame.json").read_text(encoding="utf-8"))
        b = json.loads((case / "runs" / "PID3" / "annotation" / "analyst" / "sampling_frame.json").read_text(encoding="utf-8"))
        key = lambda u: (u["internal_id"], u["stratum"], u["group"], u["lot"])   # noqa: E731
        self.assertEqual(sorted(map(key, a["units"])), sorted(map(key, b["units"])))
        if changed.references.packet_id == man["packet_id"]:
            self.fail("an image changed but the packet identity did not")
        self.assertTrue({u["unit_id"] for u in man["units"]} != {u["unit_id"] for u in self._manifest(case / "runs" / "PID3")["units"]})

    def test_old_answers_fail_when_only_a_date_scene_or_image_changes(self):
        man = self._manifest()
        # (a) a changed OPTICAL DATE: same lot/group/stratum/position, scenes re-dated by one day (still bracketing the radar windows)
        tmp = Path(tempfile.mkdtemp(prefix="surface_date_"))
        shutil.copytree(self.data, tmp / "data")
        for scene in (tmp / "data" / "S2").iterdir():
            prov = json.loads((scene / "provenance.json").read_text(encoding="utf-8"))
            prov["datetime"] = prov["datetime"].replace("T10:30:00Z", "T10:31:00Z")        # one minute: the exact UTC time is part of the identity
            (scene / "provenance.json").write_text(json.dumps(prov), encoding="utf-8")
        st = self._run_with_annotations(self._good_meta(man), self._rows(man), "A4", data=tmp / "data")
        self.assertNotEqual(st.references.packet_id, man["packet_id"])
        self.assertTrue(all(l.status == "invalid_input" for l in st.references.lots))       # old answers: packet unknown / not frozen
        self.assertTrue(any("neither the packet of this run" in m for m in st.references.missing))
        self.assertEqual(st.evidence.references, [])
        # (b) frozen old packet + a forged row keeping the old unit id but the NEW fingerprint (or the old one on a changed image)
        frozen = Path(tempfile.mkdtemp(prefix="surface_frozen_")) / "packets"
        d = frozen / man["packet_id"]
        d.mkdir(parents=True)
        for n in ("PACKET_MANIFEST.json",):
            shutil.copy(self.folder / "annotation" / "annotator" / n, d / n)
        shutil.copy(self.folder / "annotation" / "analyst" / "ANALYST_MANIFEST.json", d / "ANALYST_MANIFEST.json")
        shutil.copy(self.folder / "annotation" / "annotator_package.zip", d / "annotator_package.zip")
        ok = self._run_with_annotations(self._good_meta(man), self._rows(man), "A5", data=tmp / "data", packets=frozen)
        self.assertEqual(ok.references.answers_packet_id, man["packet_id"])
        self.assertNotEqual(ok.references.packet_id, man["packet_id"])                     # evaluated against ITS frozen packet, not the new one
        self.assertTrue(all(l.status != "invalid_input" for l in ok.references.lots))
        forged = self._rows(man)
        forged[0]["unit_fingerprint"] = "0" * 12
        bad = self._run_with_annotations(self._good_meta(man), forged, "A6", data=tmp / "data", packets=frozen)
        self.assertTrue(all(l.status == "invalid_input" for l in bad.references.lots))
        self.assertTrue(any("scene, date or image changed" in m for m in bad.references.missing))
        # (c) an altered archive image breaks the frozen packet
        broken = Path(tempfile.mkdtemp(prefix="surface_broken_")) / "packets"
        shutil.copytree(frozen, broken)
        zp = broken / man["packet_id"] / "annotator_package.zip"
        with zipfile.ZipFile(zp) as z:
            members = {n: z.read(n) for n in z.namelist()}
        name = next(n for n in members if n.endswith("_1.png"))
        members[name] = members[name] + b"x"
        with zipfile.ZipFile(zp, "w") as z:
            for n, b in members.items():
                z.writestr(n, b)
        alt = self._run_with_annotations(self._good_meta(man), self._rows(man), "A7", data=tmp / "data", packets=broken)
        self.assertTrue(any("missing or altered" in m for m in alt.references.missing))

    def test_a_historical_packet_keeps_its_own_units_eligibility_and_identity_and_does_not_promote_the_current_study(self):
        """A frozen OLD packet with answers bound to it, and a NEW run whose eligibility differs (other development window):
        the historical evaluation is described by the historical packet alone; the current study is not promoted by it."""
        man = self._manifest()
        frozen = Path(tempfile.mkdtemp(prefix="surface_hist_")) / "packets"
        d = frozen / man["packet_id"]
        d.mkdir(parents=True)
        shutil.copy(self.folder / "annotation" / "annotator" / "PACKET_MANIFEST.json", d / "PACKET_MANIFEST.json")
        shutil.copy(self.folder / "annotation" / "analyst" / "ANALYST_MANIFEST.json", d / "ANALYST_MANIFEST.json")
        shutil.copy(self.folder / "annotation" / "annotator_package.zip", d / "annotator_package.zip")
        # the same answers evaluated in the run that produced the packet (reference description of the historical evaluation)
        own = self._run_with_annotations(self._good_meta(man), self._rows(man), "H1")
        # a NEW run: another development window changes roles, lots, groups and eligibility, hence the packet identity
        new = self._run_with_annotations(self._good_meta(man), self._rows(man), "H2", packets=frozen, development=[["ascending", sf.DATES_8[2], sf.DATES_8[3]]])
        self.assertNotEqual(new.references.packet_id, man["packet_id"])
        self.assertEqual(new.references.answers_packet_id, man["packet_id"])
        hist = {l.lot_id: l for l in new.references.lots if getattr(l, "scope", "current") == "historical"}
        cur = {l.lot_id: l for l in new.references.lots if getattr(l, "scope", "current") == "current"}
        ref_lots = {l.lot_id: l for l in own.references.lots}
        fields = ("n_windows", "n_groups", "n_sites", "n_units_sampled", "frame_sizes", "optical_offset_days", "composition", "n_annotated", "status", "mode", "role")
        keys = {k for k, l in ref_lots.items() if l.n_annotated}
        self.assertTrue(keys, "the fixture must annotate at least one lot")
        for k in keys:
            self.assertIn(k, hist)
            for f in fields:
                self.assertEqual(getattr(hist[k], f), getattr(ref_lots[k], f), f"historical lot {k}: {f} must be that of the historical packet, not of the new run")
            self.assertEqual(hist[k].packet_id, man["packet_id"])
            self.assertFalse(hist[k].can_support_validation)                      # an old packet never supports the current study
        # the current study is described by its own frame and is NOT promoted
        self.assertTrue(cur)
        self.assertTrue(all(l.n_annotated == 0 and l.status == "awaiting_annotations" and l.packet_id == new.references.packet_id for l in cur.values()))
        self.assertEqual(new.references.status, "awaiting_annotations")
        self.assertEqual(new.references.n_annotated, 0)
        self.assertEqual(new.evidence.references, [])
        self.assertTrue(all(not l.can_support_validation or l.status != "evaluated" for l in cur.values()))
        self.assertTrue(all(x for l in hist.values() for x in l.missing if l.status == "evaluated"))

    def test_manifest_sha_and_packet_id_in_metadata_are_checked(self):
        man = self._manifest()
        st = self._run_with_annotations({**self._good_meta(man), "packet_manifest_sha256": "0" * 64}, self._rows(man), "A8")
        self.assertTrue(any("packet_manifest_sha256" in m for m in st.references.missing))
        st = self._run_with_annotations({**self._good_meta(man), "packet_id": "PK-0000000000000000"}, self._rows(man), "A9")
        self.assertTrue(any("neither the packet of this run" in m for m in st.references.missing))

    def test_string_booleans_and_unknown_units_make_the_annotation_input_invalid(self):
        man = self._manifest()
        row = self._rows(man)[0]
        st = self._run_with_annotations({**self._good_meta(man), "reviewer_independent": "false"}, [row], "A2")
        self.assertEqual(st.references.status, "annotated_insufficient")
        self.assertTrue(all(l.status == "invalid_input" for l in st.references.lots))
        self.assertTrue(any("reviewer_independent" in m for m in st.references.missing))
        st = self._run_with_annotations(self._good_meta(man), [{**row, "unit_id": "U0000000000"}], "A3")
        self.assertTrue(all(l.status == "invalid_input" for l in st.references.lots))
        self.assertEqual(st.evidence.references, [])

    def test_analyst_units_record_cells_rule_and_partly_observed_status_without_leaking_to_the_annotator(self):
        frame = json.loads((self.folder / "annotation" / "analyst" / "sampling_frame.json").read_text(encoding="utf-8"))
        self.assertEqual(frame["unit_rule_id"], "majority_5of9_v1")
        for u in frame["units"]:
            self.assertEqual(u["n_cells"], 9)
            self.assertLessEqual(u["n_flagged"], u["n_valid"])
            self.assertEqual(u["partly_observed"], u["n_valid"] < 9)
            self.assertEqual(u["mixed"], 0 < u["n_flagged"] < u["n_valid"])
            self.assertTrue(u["eligibility_reason"])
            if u["stratum"].startswith("flagged"):
                self.assertGreaterEqual(u["n_valid"], 5)
                self.assertGreaterEqual(2 * u["n_flagged"], u["n_valid"])        # the majority rule, exactly
            elif u["stratum"].startswith("unflagged"):
                self.assertEqual((u["n_valid"], u["n_flagged"]), (9, 0))
            else:
                self.assertLess(u["n_valid"], 3)
        lots = {l.lot_id: l for l in self.study.references.lots}
        for l in lots.values():
            if l.n_units_sampled["flagged_study"] or l.n_units_sampled["flagged_control"]:
                self.assertIn("flagged_units_mixed", l.composition)
        self.assertEqual(self.study.references.unit_rule_id, "majority_5of9_v1")
        self.assertNotIn("homogeneous", (self.study.references.unit_definition + self.study.references.unit_rule).lower())
        self.assertEqual(packet_leaks(self.folder / "annotation" / "annotator"), [])

    def test_evaluated_state_or_reviewed_boundary_cannot_be_declared_by_label(self):
        data = json.loads((self.folder / "study.json").read_text(encoding="utf-8"))
        data["references"]["status"] = "evaluated"                       # a label, with no effective structured reference
        with self.assertRaises(ValidationError):
            SurfaceStudy.model_validate(data)
        data = json.loads((self.folder / "study.json").read_text(encoding="utf-8"))
        data["boundary"]["state"] = "remote_sensing_reviewed"            # a state, with the review still pending
        with self.assertRaises(ValidationError):
            SurfaceStudy.model_validate(data)

    def test_no_validation_language_in_the_report(self):
        html = (self.folder / "report" / "report.html").read_text(encoding="utf-8")
        self.assertIn("étude exploratoire calculée", html)
        self.assertNotIn("validée par", html.lower())
        for raw in ("limit.", "layer.", "historical_map", "awaiting_annotations", "not_fully"):   # keys are always rendered as sentences
            self.assertNotIn(raw, html)

    def test_incompatible_grid_is_rejected_not_resampled(self):
        tmp = Path(tempfile.mkdtemp(prefix="surface_grid_"))
        data = tmp / "data"
        sf.series(data, sf.DATES_8[:5], 44, 18, "ascending", shift_date=2)
        case = sf.write_case(tmp / "cases" / "syn", [sf.BATCH_ASC])
        st = study.run(case, data, repo_root=tmp, run_id="G1", publish=False)
        bad = next(a for a in st.acquisitions if a.acquisition_id.endswith("20260125"))
        self.assertEqual((bad.status, bad.reasons), ("rejected", ["incompatible_grid"]))

    def test_modified_crop_is_detected(self):
        tmp = Path(tempfile.mkdtemp(prefix="surface_mod_"))
        data = tmp / "data"
        sf.series(data, sf.DATES_8[:3], 44, 18, "ascending")
        f = next((data / "GCOV").iterdir()) / "HHHH.tif"
        f.write_bytes(b"corrupt")
        case = sf.write_case(tmp / "cases" / "syn", [sf.BATCH_ASC])
        with self.assertRaises(Exception):
            study.run(case, data, repo_root=tmp, run_id="M1", publish=False)


if __name__ == "__main__":
    unittest.main()
