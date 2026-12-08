import sqlite3
from contextlib import closing
from pathlib import Path

from flask import Flask, abort, render_template, request


app = Flask(__name__)
PROJECT_DIR = Path(__file__).resolve().parent
FIXTURE_SQL = "\n".join(
    (PROJECT_DIR / filename).read_text(encoding="utf-8")
    for filename in ("schema.sql", "seed.sql")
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


@app.get("/")
@app.get("/cases/<case_id>")
def review(case_id="case-001"):
    with closing(open_case_database()) as db:
        cases = db.execute(
            "SELECT DISTINCT case_id FROM medication_decision ORDER BY case_id"
        ).fetchall()
        decisions = db.execute(
            """
            SELECT decision_id, medication, action, change_excerpt_id, reason_excerpt_id
            FROM medication_decision
            WHERE case_id = ?
            ORDER BY decision_id
            """,
            (case_id,),
        ).fetchall()
        if not decisions:
            abort(404)

        selected_id = request.args.get("decision", str(decisions[0]["decision_id"]))
        decision = next(
            (row for row in decisions if str(row["decision_id"]) == selected_id), None
        )
        if decision is None:
            abort(404)

        key = (case_id, decision["decision_id"])
        evidence = db.execute(
            """
            SELECT s.excerpt_id, s.document_title
            FROM decision_evidence AS e
            JOIN source_excerpt AS s
              ON s.case_id = e.case_id AND s.excerpt_id = e.excerpt_id
            WHERE e.case_id = ? AND e.decision_id = ?
            ORDER BY s.excerpt_id
            """,
            key,
        ).fetchall()
        follow_ups = db.execute(
            """
            SELECT excerpt_id, status
            FROM decision_follow_up
            WHERE case_id = ? AND decision_id = ?
            ORDER BY follow_up_id
            """,
            key,
        ).fetchall()

        # Each selectable field resolves only through the active decision.
        sources = {"change": decision["change_excerpt_id"]}
        if decision["reason_excerpt_id"] is not None:
            sources["reason"] = decision["reason_excerpt_id"]
        sources.update(
            (f"evidence-{index}", row["excerpt_id"]) for index, row in enumerate(evidence)
        )
        sources.update(
            (f"follow-up-{index}", row["excerpt_id"]) for index, row in enumerate(follow_ups)
        )
        selected_field = request.args.get("source", "change")
        if selected_field not in sources:
            abort(404)
        source = db.execute(
            """
            SELECT excerpt_id, document_title, excerpt_text
            FROM source_excerpt
            WHERE case_id = ? AND excerpt_id = ?
            """,
            (case_id, sources[selected_field]),
        ).fetchone()

    return render_template(
        "review.html",
        cases=cases, case_id=case_id, decisions=decisions, decision=decision,
        evidence=evidence, follow_ups=follow_ups, source=source,
        selected_field=selected_field,
    )
