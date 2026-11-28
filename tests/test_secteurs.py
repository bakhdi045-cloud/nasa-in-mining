"""Sectors to examine (protocol 1.0.0). Synthetic rasters test the rules; the last class checks the published output."""
import csv
import json
import unittest
from pathlib import Path

import numpy as np

from nasa_in_mining.mining import secteurs as S

YEARS = list(range(2018, 2026))
OUT = Path(__file__).resolve().parents[1] / "cases/benguerir-secteurs-reconnaissance/output"


def stack(histories, shape=(1, None)):
    """histories: one list of 8 classes per pixel (synthetic). Returns classes per year on a 1 × n raster."""
    a = np.array(histories, dtype=np.uint8).T          # year, pixel
    return {y: a[i][None, :] for i, y in enumerate(YEARS)}


class PixelRules(unittest.TestCase):
    def test_unobserved_summer_is_neither_change_nor_stability(self):
        classes = stack([[3, 3, 0, 3, 0, 3, 3, 3],      # dump, two unobserved summers
                         [1, 1, 1, 1, 1, 3, 3, 3],      # first dump in 2023, observed outside dumps before: recent extension
                         [0, 0, 0, 0, 0, 3, 3, 3],      # first dump in 2023 but never observed before: not an extension
                         [3, 2, 3, 2, 3, 2, 3, 3],      # alternation with the smooth class
                         [3, 3, 3, 3, 3, 3, 3, 1]])     # persistent (6 of 7 later summers)
        dom = np.ones((1, 5), bool)
        h = S.pixel_histories(classes, dom)
        self.assertEqual(int(h["switches"][0, 0]), 0)
        self.assertEqual(h["extension"][0].tolist(), [False, True, False, False, False])
        self.assertEqual(h["alternating"][0].tolist(), [False, False, False, True, False])
        self.assertEqual(int(h["partner"][2][0, 3]), 6)
        self.assertEqual(h["persistent"][0].tolist(), [True, False, False, False, True])
        # recent transitions only on pixels observed at both dates
        t = h["recent"][-1]
        self.assertEqual((t["de"], t["a"]), (2024, 2025))
        self.assertFalse(t["to_dump"].any())

    def test_ids_are_stable(self):
        self.assertEqual(S.sector_id(3, 12, 500), "S500-L03-C12")


class Sectors(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(0)
        self.shape = (23, 31)                         # not a multiple of the cell: border cells are cut
        self.classes = {y: rng.integers(0, 5, self.shape).astype(np.uint8) for y in YEARS}
        self.dom = np.zeros(self.shape, bool); self.dom[2:20, 3:28] = True
        self.p = S.Params(step_px=10, min_domain_share=0.0, min_well_observed=0, well_observed_share=0.0, min_dump_ever_ha=0.0)

    def test_area_balance_and_unique_ids(self):
        sectors = S.aggregate(S.pixel_histories(self.classes, self.dom, self.p), self.dom, self.p)
        self.assertAlmostEqual(sum(s["surface_totale_ha"] for s in sectors), self.shape[0] * self.shape[1] * 0.01, places=6)
        self.assertAlmostEqual(sum(s["surface_domaine_ha"] for s in sectors), self.dom.sum() * 0.01, places=6)
        for y in YEARS:
            self.assertAlmostEqual(sum(s["verses_ha"][str(y)] for s in sectors), float((self.dom & (self.classes[y] == 3)).sum()) * 0.01, places=6)
            self.assertAlmostEqual(sum(s["observable_ha"][str(y)] for s in sectors), float((self.dom & (self.classes[y] > 0)).sum()) * 0.01, places=6)
        self.assertEqual(len({s["id"] for s in sectors}), len(sectors))

    def test_exclusion_reason_is_recorded(self):
        p = S.Params(step_px=10)
        sectors = S.aggregate(S.pixel_histories(self.classes, self.dom, p), self.dom, p)
        corner = next(s for s in sectors if s["ligne"] == 2 and s["colonne"] == 0)   # rows 20–22: outside the domain
        self.assertFalse(corner["eligible"])
        self.assertIn("domaine", corner["raison_exclusion"])


def sector(i, row, col, situations, scores, last_dump):
    return {"id": f"S500-L{row:02d}-C{col:02d}", "ligne": row, "colonne": col, "eligible": True, "situations": situations,
            "scores": {"P": scores[0], "E": scores[1], "T": scores[2]}, "verses_ha": {"2025": last_dump}}


class Selection(unittest.TestCase):
    def setUp(self):
        self.sectors = [sector(0, 0, 0, ["P"], (20, 0, 0), 25), sector(1, 0, 1, ["P"], (19, 0, 0), 24),    # contiguous pair
                        sector(2, 5, 5, ["P", "T"], (10, 0, 9), 20), sector(3, 9, 9, ["E"], (0, 3, 0), 5),
                        sector(4, 12, 2, ["T"], (0, 0, 8), 3), sector(5, 15, 15, ["E"], (0, 3, 0), 5)]

    def test_rounds_and_no_contiguity(self):
        a, why = S.select_a(self.sectors, 2025)
        self.assertEqual([s["id"] for s in a], ["S500-L00-C00", "S500-L09-C09", "S500-L05-C05", "S500-L15-C15"])
        self.assertEqual([s["situation_retenue"] for s in a], ["P", "E", "T", "E"])
        self.assertIn("Dépôt ancien persistant", why)      # the second P round only finds the contiguous sector
        self.assertFalse(any(S.adjacent(x, y) for i, x in enumerate(a) for y in a[i + 1:]))

    def test_ties_broken_by_last_dump_then_id(self):
        a, _ = S.select_a(self.sectors, 2025, budget=2)
        self.assertEqual(a[1]["id"], "S500-L09-C09")       # equal E scores and dumps: smaller id first

    def test_reference_methods(self):
        b = S.select_b(self.sectors, 2025)
        self.assertEqual([s["id"] for s in b][:2], ["S500-L00-C00", "S500-L00-C01"])
        m = S.metrics(b, 2025, 500)
        self.assertEqual(m["paires_contigues"], 1)
        c1, c2 = S.random_baseline(self.sectors, 2025, 500, draws=50), S.random_baseline(self.sectors, 2025, 500, draws=50)
        self.assertEqual(c1, c2)                            # fixed seed


@unittest.skipUnless((OUT / "secteurs.json").exists(), "calcul publié absent")
class PublishedOutput(unittest.TestCase):
    def test_map_cards_and_exports_agree(self):
        r = json.loads((OUT / "secteurs.json").read_text(encoding="utf-8"))
        sectors = {s["id"]: s for s in r["secteurs"]}
        a_ids = [x["id"] for x in r["selection_A"]]
        self.assertEqual(len(a_ids), len(set(a_ids)))
        for i, sid in enumerate(a_ids, 1):
            self.assertEqual(sectors[sid]["selection_A"], i)
            self.assertTrue(sectors[sid]["eligible"])
            self.assertTrue(sectors[sid]["question"])
        rows = list(csv.DictReader((OUT / "secteurs.csv").open(encoding="utf-8")))
        self.assertEqual(len(rows), len(sectors))
        self.assertEqual(sorted(row["id"] for row in rows if row["selection_A_rang"]), sorted(a_ids))
        for row in rows:
            self.assertEqual(row["calcul"], r["calcul"])
        gj = json.loads((OUT / "secteurs.geojson").read_text(encoding="utf-8"))
        self.assertEqual(len(gj["features"]), len(sectors))
        for f in gj["features"]:
            for lon, lat in f["geometry"]["coordinates"][0]:
                self.assertTrue(-8.5 < lon < -7.0 and 31.5 < lat < 33.0)
            self.assertEqual(f["properties"]["verses_2025_ha"], sectors[f["id"]]["verses_ha"]["2025"])
        self.assertTrue(r["controles"]["classement_reproductible"])
        self.assertTrue(r["test_retrospectif"]["selection_independante_de_2025"])


if __name__ == "__main__":
    unittest.main()
