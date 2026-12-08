import sqlite3
from contextlib import closing
from pathlib import Path


CASE_ID = "case-001"
SUMMARY = "Fictional Discharge Summary"
METFORMIN_REASON = "Metformin was stopped because kidney function was declining."
AMLODIPINE_REASON = "Amlodipine was started at discharge for persistent hypertension."

DECISION_QUERY = """
    SELECT d.medication, d.action,
           c.document_title, c.excerpt_text,
           r.document_title, r.excerpt_text
    FROM medication_decision AS d
    JOIN source_excerpt AS c
      ON c.case_id = d.case_id AND c.excerpt_id = d.change_excerpt_id
    LEFT JOIN source_excerpt AS r
      ON r.case_id = d.case_id AND r.excerpt_id = d.reason_excerpt_id
    WHERE d.case_id = ?
    ORDER BY d.decision_id
"""


def main():
    schema = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")

    with closing(sqlite3.connect(":memory:")) as db:
        # Enable enforcement on this connection before inserting any rows.
        db.execute("PRAGMA foreign_keys = ON")
        if db.execute("PRAGMA foreign_keys").fetchone() != (1,):
            raise RuntimeError("SQLite foreign-key enforcement is off")
        db.executescript(schema)

        db.executescript(Path(__file__).with_name("seed.sql").read_text(encoding="utf-8"))

        decisions = db.execute(DECISION_QUERY, (CASE_ID,)).fetchall()
        second_case = db.execute(DECISION_QUERY, ("case-002",)).fetchall()
        evidence = db.execute(
            """
            SELECT d.medication, s.document_title, s.excerpt_text
            FROM decision_evidence AS e
            JOIN medication_decision AS d
              ON d.case_id = e.case_id AND d.decision_id = e.decision_id
            JOIN source_excerpt AS s
              ON s.case_id = e.case_id AND s.excerpt_id = e.excerpt_id
            WHERE e.case_id = ?
            ORDER BY e.decision_id, e.excerpt_id
            """,
            (CASE_ID,),
        ).fetchall()

        follow_ups = db.execute(
            """
            SELECT s.document_title, s.excerpt_text, f.status
            FROM decision_follow_up AS f
            JOIN source_excerpt AS s
              ON s.case_id = f.case_id AND s.excerpt_id = f.excerpt_id
            WHERE f.case_id = ?
            ORDER BY f.follow_up_id
            """,
            (CASE_ID,),
        ).fetchall()

    expected = [
        ("Metformin", "stopped", SUMMARY, METFORMIN_REASON, SUMMARY, METFORMIN_REASON),
        ("Atorvastatin", "held", SUMMARY, "Atorvastatin was held.", None, None),
    ]
    if decisions != expected:
        raise RuntimeError(f"Unexpected traceability results: {decisions!r}")
    expected_second_case = [
        ("Amlodipine", "started", SUMMARY, AMLODIPINE_REASON, SUMMARY, AMLODIPINE_REASON),
    ]
    if second_case != expected_second_case:
        raise RuntimeError(f"Unexpected results for case-002: {second_case!r}")
    expected_evidence = [
        (
            "Metformin",
            "Fictional Laboratory Results",
            "Serum creatinine increased from 1.1 to 1.8 mg/dL during admission.",
        ),
    ]
    if evidence != expected_evidence:
        raise RuntimeError(f"Unexpected evidence results: {evidence!r}")
    expected_follow_ups = [
        (
            SUMMARY,
            "The discharge plan calls for primary care to review kidney function at follow-up.",
            None,
        ),
    ]
    if follow_ups != expected_follow_ups:
        raise RuntimeError(f"Unexpected follow-up results: {follow_ups!r}")

    for medication, action, change_title, change_text, reason_title, reason_text in decisions:
        print(f"{medication}: {action}")
        print(f"  Change source: {change_title} | {change_text}")
        if reason_text is None:
            print("  Reason: NULL (Reason not documented)")
        else:
            print(f"  Reason source: {reason_title} | {reason_text}")
    for medication, title, excerpt in evidence:
        print(f"{medication} evidence: {title} | {excerpt}")
    for title, excerpt, status in follow_ups:
        print(f"Follow-up: {title} | {excerpt}")
        print(f"  Status: {'Status not documented' if status is None else status}")
    medication, action, _, _, reason_title, reason_text = second_case[0]
    print(f"case-002 | {medication}: {action}")
    print(f"  Reason source: {reason_title} | {reason_text}")
    print("Verified decisions, evidence, and follow-up with foreign-key enforcement enabled.")


if __name__ == "__main__":
    main()
