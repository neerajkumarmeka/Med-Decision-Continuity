from contextlib import closing

from stay import open_case_database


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
    ORDER BY d.occurred_at, d.decision_id
"""


def main():
    with closing(open_case_database()) as db:
        if db.execute("PRAGMA foreign_keys").fetchone()[0] != 1:
            raise RuntimeError("SQLite foreign-key enforcement is off")
        decisions = [tuple(row) for row in db.execute(DECISION_QUERY, (CASE_ID,))]
        second_case = [tuple(row) for row in db.execute(DECISION_QUERY, ("case-002",))]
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
        )
        evidence = [tuple(row) for row in evidence]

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
        )
        follow_ups = [tuple(row) for row in follow_ups]

    admission_title = "Fictional Admission Medication Review"
    hold = "Metformin was held on admission pending review of kidney function."
    transfer_title = "Fictional Cardiology Transfer Note"
    schedule = (
        "The carvedilol 6.25 mg doses were moved from 08:00 and 20:00 to 09:00 and 21:00 "
        "to align with the receiving ward medication schedule."
    )
    expected = [
        ("Metformin", "held", admission_title, hold, admission_title, hold),
        ("Carvedilol", "schedule changed", transfer_title, schedule, transfer_title, schedule),
        ("Atorvastatin", "held", SUMMARY, "Atorvastatin was held.", None, None),
        ("Metformin", "stopped", SUMMARY, METFORMIN_REASON, SUMMARY, METFORMIN_REASON),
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
