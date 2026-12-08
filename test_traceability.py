import sqlite3
import unittest
from contextlib import closing

from app import app, open_case_database
from verify_traceability import DECISION_QUERY


SUMMARY = "Fictional Discharge Summary"
ANSWER_KEY = {
    "case-001": [
        ("Metformin", "stopped", "Metformin was stopped because kidney function was declining.", True),
        ("Atorvastatin", "held", "Atorvastatin was held.", False),
    ],
    "case-002": [
        ("Amlodipine", "started", "Amlodipine was started at discharge for persistent hypertension.", True),
    ],
    "case-003": [
        ("Losartan", "restarted", "Losartan was restarted after blood pressure stabilized.", True),
        ("Omeprazole → pantoprazole", "replaced",
         "Omeprazole was replaced with pantoprazole to match the discharge formulary.", True),
        ("Furosemide", "dose changed",
         "The furosemide dose was reduced from 40 mg to 20 mg daily after edema improved.", True),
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
                            (drug, action, SUMMARY, excerpt,
                             SUMMARY if has_reason else None,
                             excerpt if has_reason else None)
                            for drug, action, excerpt, has_reason in expected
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
            ("/", ANSWER_KEY["case-001"][0][2]),
            ("/cases/case-002", ANSWER_KEY["case-002"][0][2]),
            ("/cases/case-003?decision=6", ANSWER_KEY["case-003"][2][2]),
        ):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                self.assertIn(f"<mark>{excerpt}</mark>", response.get_data(as_text=True))

    def test_each_source_link_displays_the_exact_excerpt(self):
        for field, excerpt in (
            ("reason", ANSWER_KEY["case-001"][0][2]),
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

    def test_reused_excerpt_id_resolves_to_the_active_case(self):
        with closing(open_case_database()) as db:
            matches = db.execute(
                "SELECT case_id FROM source_excerpt WHERE excerpt_id = ? ORDER BY case_id",
                ("discharge-change-01",),
            ).fetchall()
            self.assertEqual([row["case_id"] for row in matches], ["case-002", "case-003"])

        for case_id, other_case in (("case-002", "case-003"), ("case-003", "case-002")):
            with self.subTest(case_id=case_id):
                response = self.client.get(f"/cases/{case_id}?source=reason")
                self.assertEqual(response.status_code, 200)
                page = response.get_data(as_text=True)
                self.assertIn("<dd>discharge-change-01</dd>", page)
                self.assertIn(f"<mark>{ANSWER_KEY[case_id][0][2]}</mark>", page)
                self.assertNotIn(ANSWER_KEY[other_case][0][2], page)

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
