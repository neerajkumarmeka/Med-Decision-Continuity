import json
import unittest
from base64 import b64decode
from contextlib import closing
from html.parser import HTMLParser
from pathlib import Path
from tempfile import TemporaryDirectory

from app import app
from build_demo import build_demo
from stay import decisions_for_stay, open_case_database, stay_segments
from test_traceability import ANSWER_KEY


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.paths = []

    def handle_starttag(self, tag, attrs):
        if tag in ("a", "link"):
            href = dict(attrs).get("href")
            if href:
                self.paths.append(href.partition("#")[0])


def references(value):
    if isinstance(value, dict):
        for key, item in value.items():
            if key == "reference":
                yield item
            else:
                yield from references(item)
    elif isinstance(value, list):
        for item in value:
            yield from references(item)


class StayExportTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_timeline_keeps_the_admission_hold_after_discharge(self):
        with closing(open_case_database()) as db:
            decisions = decisions_for_stay(db, "case-001")
            self.assertEqual([row["decision_id"] for row in decisions], [7, 8, 2, 1])
            segments = {row["segment_id"]: row for row in stay_segments(db, "case-001")}
            for decision in decisions:
                segment = segments[decision["segment_id"]]
                self.assertLessEqual(segment["start_at"], decision["occurred_at"])
                self.assertLess(decision["occurred_at"], segment["end_at"])
            self.assertEqual(decisions[-1]["previous_decision_id"], 7)

        response = self.client.get("/cases/case-001?decision=1&source=evidence-0")
        page = response.get_data(as_text=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn("/cases/case-001?decision=7#decision-review", page)
        self.assertIn("Laboratory staff", page)
        self.assertIn("Apr 8 · 14:35", page)
        self.assertIn("Cardiology · Telemetry ward", page)

    def test_schedule_change_and_dose_amount_are_displayed_separately(self):
        for path, expected in (
            ("/cases/case-001?decision=8", ("Schedule changed", "6.25 mg at 08:00 and 20:00", "6.25 mg at 09:00 and 21:00")),
            ("/cases/case-003?decision=6", ("Dose changed", "40 mg daily", "20 mg daily")),
        ):
            with self.subTest(path=path):
                page = self.client.get(path).get_data(as_text=True)
                for value in expected:
                    self.assertIn(value, page)

    def test_all_bundle_references_resolve_within_the_stay(self):
        for case_id in ANSWER_KEY:
            with self.subTest(case_id=case_id):
                response = self.client.get(f"/cases/{case_id}/fhir")
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.mimetype, "application/fhir+json")
                self.assertIn(f"{case_id}-r4.json", response.headers["Content-Disposition"])
                bundle = response.get_json()
                self.assertEqual((bundle["resourceType"], bundle["type"]), ("Bundle", "collection"))
                resources = {entry["fullUrl"]: entry["resource"] for entry in bundle["entry"]}
                self.assertEqual(len(resources), len(bundle["entry"]))
                self.assertEqual(set(references(bundle)) - resources.keys(), set())
                self.assertEqual(
                    [item["id"] for item in resources.values() if item["resourceType"] == "Patient"],
                    [case_id],
                )
        self.assertEqual(self.client.get("/cases/unknown/fhir").status_code, 404)

    def test_fhir_preserves_revision_reason_and_source_bytes(self):
        bundle = self.client.get("/cases/case-001/fhir").get_json()
        resources = {entry["fullUrl"]: entry["resource"] for entry in bundle["entry"]}
        by_id = {(row["resourceType"], row["id"]): row for row in resources.values()}
        stopped = by_id["MedicationStatement", "1"]
        held = by_id["MedicationStatement", "2"]
        self.assertEqual(stopped["status"], "stopped")
        self.assertEqual(held["status"], "on-hold")
        self.assertNotIn("statusReason", held)
        self.assertNotIn("reasonCode", held)
        self.assertEqual(resources[stopped["context"]["reference"]]["id"], "discharge")
        self.assertEqual(stopped["statusReason"][0]["text"],
                         "Metformin was stopped because kidney function was declining.")

        evidence = by_id["DocumentReference", "kidney-lab-trend"]
        self.assertIn(evidence, [resources[ref["reference"]] for ref in stopped["derivedFrom"]])
        self.assertEqual(resources[evidence["context"]["encounter"][0]["reference"]]["id"], "transfer")
        self.assertEqual(
            b64decode(evidence["content"][0]["attachment"]["data"]).decode("utf-8"),
            "Serum creatinine increased from 1.1 to 1.8 mg/dL during admission.",
        )
        provenance = by_id["Provenance", "1"]
        self.assertEqual(resources[provenance["target"][0]["reference"]], stopped)
        revision = next(item for item in provenance["entity"] if item["role"] == "revision")
        prior = resources[revision["what"]["reference"]]
        self.assertEqual((prior["id"], prior["status"]), ("7", "on-hold"))
        self.assertEqual(resources[prior["context"]["reference"]]["id"], "admission")
        follow_up = by_id["DocumentReference", "metformin-follow-up"]
        self.assertEqual(follow_up["description"], "Follow-up status: not documented")
        self.assertEqual(resources[follow_up["context"]["related"][0]["reference"]], stopped)

    def test_fhir_replacement_exports_both_medications(self):
        bundle = self.client.get("/cases/case-003/fhir").get_json()
        resources = {entry["fullUrl"]: entry["resource"] for entry in bundle["entry"]}
        provenance = next(
            row for row in resources.values()
            if row["resourceType"] == "Provenance" and row["id"] == "5"
        )
        statements = [resources[ref["reference"]] for ref in provenance["target"]]
        self.assertEqual(
            [(row["medicationCodeableConcept"]["text"], row["status"]) for row in statements],
            [("Omeprazole", "stopped"), ("Pantoprazole", "active")],
        )

    def test_static_demo_links_and_fhir_downloads(self):
        with TemporaryDirectory() as directory:
            output = Path(directory)
            build_demo(output)
            home = (output / "index.html").read_text(encoding="utf-8")
            self.assertIn(
                'property="og:image" content="https://neerajkumarmeka.github.io/Med-Decision-Continuity/static/case-review-cream-plum.png"',
                home,
            )
            self.assertGreater((output / "static/case-review-cream-plum.png").stat().st_size, 0)
            library = (output / "cases.html").read_text(encoding="utf-8")
            self.assertIn('href="cases.html"', home)
            self.assertIn('href="case-006-15-conflict-0.html"', home)
            self.assertIn("Hospital to skilled nursing medication reconciliation", library)
            pharmacy = (output / "pharmacy-review.html").read_text(encoding="utf-8")
            self.assertIn("The referral lists furosemide 40 mg daily.", pharmacy)
            self.assertIn("Receipt not documented", pharmacy)
            self.assertIn('src="static/pharmacy.js"', pharmacy)
            self.assertTrue((output / "static/pharmacy.js").is_file())
            for page in output.glob("*.html"):
                parser = Links()
                parser.feed(page.read_text(encoding="utf-8"))
                for link in filter(None, parser.paths):
                    with self.subTest(page=page.name, link=link):
                        self.assertTrue((output / link).is_file())
            for case_id in ANSWER_KEY:
                export = json.loads((output / f"{case_id}-r4.json").read_text(encoding="utf-8"))
                self.assertEqual(export["id"], case_id)

    def test_fhir_conflicting_referral_is_related_without_supporting_the_decision(self):
        bundle = self.client.get("/cases/case-006/fhir").get_json()
        entries = {entry["fullUrl"]: entry["resource"] for entry in bundle["entry"]}
        referral_url, referral = next(
            (url, item) for url, item in entries.items() if item["id"] == "snf-referral-older-dose"
        )
        self.assertEqual(referral["description"], "Conflicting documentation")
        statement = entries[referral["context"]["related"][0]["reference"]]
        self.assertEqual(statement["dosage"], [{"text": "20 mg daily"}])
        self.assertNotIn({"reference": referral_url}, statement["derivedFrom"])


if __name__ == "__main__":
    unittest.main()
