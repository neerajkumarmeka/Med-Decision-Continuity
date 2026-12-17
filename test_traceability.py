import sqlite3
import unittest
from contextlib import closing

from app import app
from stay import open_case_database
from verify_traceability import DECISION_QUERY


SUMMARY = "Fictional Discharge Summary"
ANSWER_KEY = {
    "case-001": [
        ("Metformin", "held", "Fictional Admission Medication Review",
         "Metformin was held on admission pending review of kidney function.", True),
        ("Carvedilol", "schedule changed", "Fictional Cardiology Transfer Note",
         "The carvedilol 6.25 mg doses were moved from 08:00 and 20:00 to 09:00 and 21:00 "
         "to align with the receiving ward medication schedule.", True),
        ("Atorvastatin", "held", SUMMARY, "Atorvastatin was held.", False),
        ("Metformin", "stopped", SUMMARY, "Metformin was stopped because kidney function was declining.", True),
    ],
    "case-002": [
        ("Amlodipine", "started", SUMMARY, "Amlodipine was started at discharge for persistent hypertension.", True),
    ],
    "case-003": [
        ("Furosemide", "dose changed", "Fictional Ward Progress Note",
         "The furosemide dose was reduced from 40 mg to 20 mg daily after edema improved.", True),
        ("Losartan", "restarted", SUMMARY, "Losartan was restarted after blood pressure stabilized.", True),
        ("Omeprazole", "replaced", SUMMARY,
         "Omeprazole was replaced with pantoprazole to match the discharge formulary.", True),
    ],
    "case-004": [
        ("Lisinopril", "held", "Fictional ICU Admission Note",
         "Home lisinopril was held on ICU admission because of hypotension.", True),
        ("Pantoprazole", "started", "Fictional ICU Admission Note",
         "Pantoprazole was started for stress ulcer prophylaxis during critical illness.", True),
        ("Lisinopril", "restarted", "Fictional Step-down Medication Review",
         "The receiving physician restarted home lisinopril after documenting stable blood pressure.", True),
        ("Pantoprazole", "stopped", "Fictional Step-down Medication Review",
         "The receiving physician stopped pantoprazole because the ICU-only prophylaxis indication had resolved.", True),
    ],
    "case-005": [
        ("Ceftriaxone", "started", "Fictional Admission Treatment Note",
         "IV ceftriaxone was started for community-acquired pneumonia.", True),
        ("Ceftriaxone", "replaced", "Fictional Discharge Medication Reconciliation",
         "IV ceftriaxone was replaced with oral cefpodoxime after the treating team documented clinical improvement.", True),
    ],
    "case-006": [
        ("Furosemide", "dose changed", "Fictional Signed Discharge Medication List",
         "The prescriber reduced furosemide from 40 mg to 20 mg daily after documenting orthostatic symptoms.", True),
    ],
}


class TraceabilityTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_all_synthetic_decisions_against_answer_key(self):
        with closing(open_case_database()) as db:
            case_ids = db.execute(
                "SELECT DISTINCT case_id FROM medication_decision ORDER BY case_id"
            ).fetchall()
            self.assertEqual([row[0] for row in case_ids], list(ANSWER_KEY))

            for case_id, expected in ANSWER_KEY.items():
                with self.subTest(case_id=case_id):
                    actual = db.execute(DECISION_QUERY, (case_id,)).fetchall()
                    self.assertEqual(
                        [tuple(row) for row in actual],
                        [
                            (drug, action, title, excerpt,
                             title if has_reason else None,
                             excerpt if has_reason else None)
                            for drug, action, title, excerpt, has_reason in expected
                        ],
                    )

    def test_database_rejects_cross_case_change_and_reason(self):
        with closing(open_case_database()) as db:
            for field in ("change_excerpt_id", "reason_excerpt_id"):
                with self.subTest(field=field), self.assertRaises(sqlite3.IntegrityError):
                    db.execute(
                        f"UPDATE medication_decision SET {field} = ? WHERE decision_id = 1",
                        ("discharge-change-01",),
                    )

    def test_database_rejects_cross_case_evidence_and_follow_up(self):
        with closing(open_case_database()) as db:
            for table in ("decision_evidence", "decision_follow_up"):
                for key in (
                    ("case-001", 1, "discharge-change-01"),
                    ("case-001", 3, "kidney-lab-trend"),
                ):
                    with self.subTest(table=table, key=key), self.assertRaises(sqlite3.IntegrityError):
                        db.execute(
                            f"INSERT INTO {table} (case_id, decision_id, excerpt_id) VALUES (?, ?, ?)",
                            key,
                        )

    def test_case_picker_and_decision_navigation(self):
        for path, excerpt in (
            ("/cases/case-001", ANSWER_KEY["case-001"][-1][3]),
            ("/cases/case-002", ANSWER_KEY["case-002"][0][3]),
            ("/cases/case-003?decision=6", ANSWER_KEY["case-003"][0][3]),
        ):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                self.assertIn(f"<mark>{excerpt}</mark>", response.get_data(as_text=True))

    def test_each_source_link_displays_the_exact_excerpt(self):
        for field, excerpt in (
            ("reason", ANSWER_KEY["case-001"][-1][3]),
            ("evidence-0", "Serum creatinine increased from 1.1 to 1.8 mg/dL during admission."),
            ("follow-up-0", "The discharge plan calls for primary care to review kidney function at follow-up."),
        ):
            with self.subTest(field=field):
                response = self.client.get(f"/cases/case-001?decision=1&source={field}")
                self.assertEqual(response.status_code, 200)
                self.assertIn(f"<mark>{excerpt}</mark>", response.get_data(as_text=True))

    def test_missing_values_are_visible_in_the_review(self):
        hold = self.client.get("/cases/case-001?decision=2").get_data(as_text=True)
        self.assertIn("Reason not documented", hold)
        self.assertNotIn("View documented reason", hold)
        metformin = self.client.get("/cases/case-001?decision=1").get_data(as_text=True)
        self.assertIn("Status not documented", metformin)

    def test_research_informed_case_navigation(self):
        restart = self.client.get("/cases/case-004?decision=11&source=reason").get_data(as_text=True)
        self.assertIn("/cases/case-004?decision=9#decision-review", restart)
        self.assertIn(f"<mark>{ANSWER_KEY['case-004'][2][3]}</mark>", restart)

        antibiotic_plan = self.client.get("/cases/case-005?decision=14&source=follow-up-0").get_data(as_text=True)
        self.assertIn("May 15 as the last planned antibiotic day, counting inpatient doses from May 11.", antibiotic_plan)
        self.assertIn(">Planned</span>", antibiotic_plan)

        referral = self.client.get("/cases/case-006?decision=15&source=conflict-0").get_data(as_text=True)
        self.assertIn("Conflicting documentation", referral)
        self.assertIn("<mark>The referral lists furosemide 40 mg daily.</mark>", referral)
        self.assertIn("<dd>20 mg daily</dd>", referral)
        self.assertEqual(self.client.get("/cases/case-006?decision=15&source=evidence-0").status_code, 404)

    def test_reused_excerpt_id_resolves_to_the_active_case(self):
        with closing(open_case_database()) as db:
            matches = db.execute(
                "SELECT case_id FROM source_excerpt WHERE excerpt_id = ? ORDER BY case_id",
                ("discharge-change-01",),
            ).fetchall()
            self.assertEqual([row["case_id"] for row in matches], ["case-002", "case-003"])

        for case_id, decision_id, expected, other in (
            ("case-002", 3, ANSWER_KEY["case-002"][0][3], ANSWER_KEY["case-003"][1][3]),
            ("case-003", 4, ANSWER_KEY["case-003"][1][3], ANSWER_KEY["case-002"][0][3]),
        ):
            with self.subTest(case_id=case_id):
                response = self.client.get(f"/cases/{case_id}?decision={decision_id}&source=reason")
                self.assertEqual(response.status_code, 200)
                page = response.get_data(as_text=True)
                self.assertIn("<dd>discharge-change-01</dd>", page)
                self.assertIn(f"<mark>{expected}</mark>", page)
                self.assertNotIn(other, page)

    def test_unmapped_case_decision_and_source_return_404(self):
        for path in (
            "/cases/unknown",
            "/cases/case-001?decision=3",
            "/cases/case-001?decision=2&source=reason",
            "/cases/case-001?decision=2&source=evidence-0",
            "/cases/case-001?decision=1&source=discharge-change-01",
        ):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 404)


if __name__ == "__main__":
    unittest.main()
