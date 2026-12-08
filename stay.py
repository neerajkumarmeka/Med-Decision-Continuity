import sqlite3
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parent
FIXTURE_SQL = "\n".join(
    (PROJECT_DIR / name).read_text(encoding="utf-8") for name in ("schema.sql", "seed.sql")
)


def open_case_database():
    db = sqlite3.connect(":memory:")
    try:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        db.executescript(FIXTURE_SQL)
    except BaseException:
        db.close()
        raise
    return db


def stay_segments(db, case_id):
    return db.execute(
        "SELECT * FROM stay_segment WHERE case_id = ? ORDER BY start_at", (case_id,)
    ).fetchall()


def decisions_for_stay(db, case_id):
    return db.execute(
        "SELECT * FROM medication_decision WHERE case_id = ? ORDER BY occurred_at, decision_id",
        (case_id,),
    ).fetchall()


def decision_documents(db, decision):
    case_id, decision_id = decision["case_id"], decision["decision_id"]
    evidence = db.execute(
        """
        SELECT s.excerpt_id, s.document_title, e.relationship
        FROM decision_evidence AS e
        JOIN source_excerpt AS s USING (case_id, excerpt_id)
        WHERE e.case_id = ? AND e.decision_id = ?
        ORDER BY s.excerpt_id
        """,
        (case_id, decision_id),
    ).fetchall()
    follow_ups = db.execute(
        """
        SELECT excerpt_id, status
        FROM decision_follow_up
        WHERE case_id = ? AND decision_id = ?
        ORDER BY follow_up_id
        """,
        (case_id, decision_id),
    ).fetchall()
    fields = {"change": decision["change_excerpt_id"]}
    if decision["reason_excerpt_id"] is not None:
        fields["reason"] = decision["reason_excerpt_id"]
    supporting = [item for item in evidence if item["relationship"] == "supporting"]
    conflicting = [item for item in evidence if item["relationship"] == "conflicting"]
    fields.update((f"evidence-{index}", item["excerpt_id"]) for index, item in enumerate(supporting))
    fields.update((f"conflict-{index}", item["excerpt_id"]) for index, item in enumerate(conflicting))
    fields.update((f"follow-up-{index}", item["excerpt_id"]) for index, item in enumerate(follow_ups))
    return fields, supporting, conflicting, follow_ups
