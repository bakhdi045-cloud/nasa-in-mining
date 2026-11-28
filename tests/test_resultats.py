"""Overview of the published results (/api/resultats): every finding is read from the published files."""
import csv
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from nasa_in_mining.resultats import inventory

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "cases"


class RealInventory(unittest.TestCase):
    """On the recorded outputs of the repository."""

    @classmethod
    def setUpClass(cls):
        cls.items = {e["id"]: e for e in inventory(CASES)}

    def test_every_committed_result_is_listed_with_its_run(self):
        for rid, summary in (("robustesse", "benguerir-opera-robustness/output/summary.json"),
                             ("atlas", "benguerir-opera-history/output/summary.json"),
                             ("pilote-2025", "benguerir-public-pilot/output/summary.json")):
            self.assertIn(rid, self.items)
            run = json.loads((CASES / summary).read_text(encoding="utf-8"))["run_id"]
            self.assertEqual(self.items[rid]["run_id"], run)
        for rid in ("synthese", "etude-nisar", "cas-v2"):
            self.assertIn(rid, self.items)
        self.assertEqual([e["rang"] for e in inventory(CASES)][0], "principal")

    def test_main_finding_matches_the_published_csv(self):
        rows = list(csv.DictReader((CASES / "benguerir-opera-robustness/output/robustness.csv").open(encoding="utf-8")))
        r = next(x for x in rows if x["year"] == "2024" and x["polarization"] == "VH"
                 and x["threshold_db"] == "2.0" and x["comparison"] == "témoins appariés")
        expected = f"{float(r['difference_pp']):+.2f}".replace(".", ",")
        self.assertIn(expected + " point en VH", self.items["robustesse"]["constat"])

    def test_monitoring_finding_matches_its_published_summary(self):
        summary = json.loads((CASES / "benguerir-suivi-surfaces/output/resume.json").read_text(encoding="utf-8"))
        e = self.items["suivi-surfaces"]
        last = summary["surfaces"][-1]
        self.assertEqual(e["run_id"], summary["run_id"])
        self.assertIn(f"{last['residus_ha']:.0f} ha de résidus", e["constat"])
        self.assertIn("non vérifiées", e["statut"]["calcul"])
        self.assertEqual(e["periode"]["debut"], summary["annees"][0])
        cum = [r for r in summary["surfaces"] if r["exploitee_cumulee_ha"] is not None]
        self.assertIn(f"en {cum[0]['annee']} à", e["constat"])
        if cum[0]["annee"] != summary["annees"][0]:          # indicative summers outside the cumulative footprint are stated
            self.assertIn("indicatifs, hors cumul", e["constat"])
        pub = CASES / "benguerir-suivi-surfaces/output/publication.json"
        if pub.exists():                                     # a publication decided after the result is never hidden
            self.assertIn("décision a posteriori", e["statut"]["calcul"])

    def test_no_result_claims_field_validation(self):
        for e in self.items.values():
            self.assertIn("Pas de validation terrain", e["statut"]["validation"])

    def test_evidence_files_exist_and_analyst_key_is_never_listed(self):
        for e in self.items.values():
            for p in e["preuves"]:
                self.assertNotIn("analyste", p["url"])
        prefix = "/historique/robustesse/"
        for p in self.items["robustesse"]["preuves"]:
            self.assertTrue((CASES / "benguerir-opera-robustness" / p["url"][len(prefix):]).is_file(), p["url"])


class Absence(unittest.TestCase):
    def test_missing_or_malformed_outputs_hide_the_entry(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            self.assertEqual(inventory(tmp), [])
            out = tmp / "benguerir-opera-robustness/output"
            out.mkdir(parents=True)
            (out / "summary.json").write_text("{}", encoding="utf-8")
            (out / "robustness.csv").write_text("year,polarization\n2024,VV\n", encoding="utf-8")
            self.assertEqual(inventory(tmp), [])   # malformed CSV: hidden, no exception
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_api_route(self):
        try:
            from fastapi.testclient import TestClient
        except ImportError:
            self.skipTest("fastapi not installed")
        from nasa_in_mining.api import create_app
        r = TestClient(create_app(CASES, ROOT / "no_web")).get("/api/resultats")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()[0]["id"], "robustesse")


if __name__ == "__main__":
    unittest.main()
