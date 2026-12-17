import json
from contextlib import closing
from datetime import datetime

from flask import Flask, Response, abort, render_template, request, url_for

from fhir_export import build_stay_bundle
from stay import decision_documents, decisions_for_stay, open_case_database, stay_segments


app = Flask(__name__)


@app.template_filter("chart_time")
def chart_time(value):
    time = datetime.fromisoformat(value)
    return f"{time:%b} {time.day} · {time:%H:%M}"


@app.template_global()
def platform_url(page):
    if app.config.get("STATIC_DEMO"):
        return {
            "home": "index.html",
            "case_library": "cases.html",
            "pharmacy_review": "pharmacy-review.html",
        }[page]
    return url_for(page)


@app.template_global()
def review_url(case_id, decision=None, source=None):
    if app.config.get("STATIC_DEMO"):
        if decision is None:
            return f"{case_id}.html"
        return f"{case_id}-{decision}-{source or 'change'}.html"
    return url_for("review", case_id=case_id, decision=decision, source=source)


@app.get("/")
def home():
    if "decision" in request.args or "source" in request.args:
        return review("case-001")
    return render_template("platform.html", cases=None)


@app.get("/cases")
def case_library():
    with closing(open_case_database()) as db:
        cases = db.execute("SELECT case_id, label FROM hospital_stay ORDER BY case_id").fetchall()
    return render_template("platform.html", cases=cases)


@app.get("/cases/<case_id>")
def review(case_id):
    with closing(open_case_database()) as db:
        cases = db.execute("SELECT case_id, label FROM hospital_stay ORDER BY case_id").fetchall()
        case = next((row for row in cases if row["case_id"] == case_id), None)
        if case is None:
            abort(404)

        segments = {row["segment_id"]: row for row in stay_segments(db, case_id)}
        decisions = decisions_for_stay(db, case_id)
        if not decisions:
            abort(404)
        default = decisions[-1]
        selected_id = request.args.get("decision", str(default["decision_id"]))
        decision = next((row for row in decisions if str(row["decision_id"]) == selected_id), None)
        if decision is None:
            abort(404)

        fields, evidence, conflicting, follow_ups = decision_documents(db, decision)
        selected_field = request.args.get("source", "change")
        if selected_field not in fields:
            abort(404)
        source = db.execute(
            "SELECT * FROM source_excerpt WHERE case_id = ? AND excerpt_id = ?",
            (case_id, fields[selected_field]),
        ).fetchone()

    return render_template(
        "review.html", cases=cases, case_id=case_id, case=case,
        segments=segments, decisions=decisions, decision=decision,
        decision_segment=segments[decision["segment_id"]],
        source_segment=segments[source["segment_id"]],
        evidence=evidence, conflicting=conflicting, follow_ups=follow_ups,
        source=source, selected_field=selected_field,
    )


@app.get("/cases/<case_id>/fhir")
def export_fhir(case_id):
    with closing(open_case_database()) as db:
        bundle = build_stay_bundle(db, case_id)
    if bundle is None:
        abort(404)
    return Response(
        json.dumps(bundle, ensure_ascii=False, indent=2),
        mimetype="application/fhir+json",
        headers={"Content-Disposition": f'attachment; filename="{case_id}-r4.json"'},
    )


@app.get("/pharmacy-review")
def pharmacy_review():
    case_id = "case-006"
    with closing(open_case_database()) as db:
        decision = next(row for row in decisions_for_stay(db, case_id) if row["decision_id"] == 15)
        fields, _, _, follow_ups = decision_documents(db, decision)
        excerpts = {
            row["excerpt_id"]: row for row in db.execute(
                "SELECT * FROM source_excerpt WHERE case_id = ?", (case_id,)
            )
        }
    return render_template(
        "pharmacy.html", case_id=case_id, decision=decision, fields=fields,
        excerpts=excerpts, handoff=follow_ups[0],
    )
