# MedDecision Continuity

[![Tests](https://github.com/neerajkumarmeka/Med-Decision-Continuity/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/neerajkumarmeka/Med-Decision-Continuity/actions/workflows/tests.yml)

**What changed at discharge, why did it change, and where was it documented?**

MedDecision Continuity is a health informatics portfolio project that simulates the hospital-to-primary-care medication handoff. The review page brings together a **medication timeline**, the **selected decision**, and its **source record**. Selecting a source link highlights the exact sentence behind a change, documented reason, supporting evidence, or follow-up.

![Case 1 review with the metformin stop selected, the exact reason highlighted in the discharge summary, and atorvastatin flagged for a missing reason](docs/review.png)

## Demo walkthrough

1. Open **Case 1** and select **Metformin** in the timeline. Click **View documented reason**. The source panel highlights “Metformin was stopped because kidney function was declining.” It also shows the document title, case ID, and excerpt ID.
2. Select **Fictional Laboratory Results** to inspect the creatinine trend as supporting evidence. Select **View follow-up plan** to inspect the recorded plan. Its status reads **Status not documented**.
3. Select **Atorvastatin**. The timeline flags **Reason not documented**. Select **Held** to see the sentence that records the hold.
4. Open **Cases 2 and 3** to see four more action types: start, restart, replacement, and dose change.

On a narrow screen, the three panels stack. Selecting a medication jumps to its decision, and selecting a source link jumps to the exact excerpt.

## Run locally

Use Python 3.11. From the repository root in PowerShell or IntelliJ's terminal, run these commands. In IntelliJ, select `.venv\Scripts\python.exe` as the project interpreter.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m flask --app app run
```

Open `http://127.0.0.1:5000/`. SQLite comes with Python. The app loads the synthetic schema and fixture into an in-memory database on each request.

## Data model

| File | Role |
| --- | --- |
| [schema.sql](schema.sql) | Defines source excerpts, medication decisions, evidence links, and follow-up records. Composite foreign keys keep source references within their own case. |
| [seed.sql](seed.sql) | Records three fictional cases and manually maps six decisions to source excerpts. |
| [app.py](app.py) | Enables SQLite foreign-key enforcement on each connection and resolves the case, decision, and selected source field. |
| [templates/review.html](templates/review.html) and [static/review.css](static/review.css) | Render the medication timeline, selected decision, and source record. |
| [verify_traceability.py](verify_traceability.py) | Prints the first two cases and checks their source text and missing values with Python and SQLite. |
| [test_traceability.py](test_traceability.py) | Contains the synthetic answer key and tests the database and Flask routes. |

A documented reason comes from its mapped source excerpt. Supporting evidence has its own links, so a lab result does not fill in a missing reason. Missing reason and follow-up status values remain SQL `NULL` and receive their display labels in the review page.

## Validation

```powershell
.\.venv\Scripts\python.exe -m unittest -v
.\.venv\Scripts\python.exe .\verify_traceability.py
```

The local release check passed **8 of 8 automated tests** using Python 3.11.9, SQLite 3.45.1, and Flask 3.1.3. The answer key matched all **six decisions across three synthetic cases**. Tests checked exact source display, missing-value behavior, case and decision navigation, and rejection of cross-case links. Cases 2 and 3 share an excerpt ID, and the tests verify that each case opens its own source text. The desktop and single-column layouts were visually checked in Chrome.

The [GitHub Actions workflow](.github/workflows/tests.yml) runs the tests and CLI verifier for pushes and pull requests targeting `main`. A [peer walkthrough](docs/peer-walkthrough.md) provides two tasks and an answer key for a future usability check.

These results describe software behavior on synthetic cases. The original course proposal's pilot targets were planning figures. A timed user comparison and clinical evaluation have yet to be conducted.

## Course credit and scope

The project grew out of **Med Decision Continuity**, a team proposal for a simulated discharge-to-primary-care medication handoff pilot in **INFO-B505 Informatics Project Management** at **IU Indianapolis**. The proposal belongs to the course team. My workstream covered source mapping, traceability, risk, and evaluation. This repository documents my portfolio implementation of the source-mapping and traceability workflow and its local software validation.

The demo uses manually mapped fictional records. Live EHR integration, automated extraction, and treatment recommendations are outside the project scope.
