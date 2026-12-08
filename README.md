# MedDecision Continuity

[![Tests](https://github.com/neerajkumarmeka/Med-Decision-Continuity/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/neerajkumarmeka/Med-Decision-Continuity/actions/workflows/tests.yml)

**[Open the live browser demo](https://neerajkumarmeka.github.io/Med-Decision-Continuity/)** · Explore a fictional hospital stay and download its FHIR R4 bundle directly in your browser.

**What changed about a medication during the hospital stay, and can the next care team recover the original reason?**

MedDecision Continuity is a health informatics portfolio project about medication context across admission, ward and specialty transfers, and discharge. The **medication timeline** groups decisions by service and ward. The **selected decision** shows what changed and any linked earlier decision. The **source record** shows the exact sentence, where it was documented, when, and by which fictional author role.

## Why this project matters

**A medication list can show what changed while leaving the next care team to reconstruct why.** The original reason may be in an admission note, the first dose in the administration record, and the follow-up plan in a discharge pharmacist’s note. A referral can also carry an older dose alongside a signed discharge list. At a handoff, those details help the receiving team distinguish a temporary hold from a later stop, see what follow-up was planned, and recognize when records disagree.

This is a practical problem across care settings. A two-hospital ICU study documented missed restarts and unintended continuation of temporary medications. A 43-hospital pneumonia study found that discharge prescriptions accounted for 93.2% of excess antibiotic days. In a hospital-to-skilled-nursing study, 142 of 199 admissions had at least one medication discrepancy. These findings describe the study populations and motivate the fictional scenarios in MDC. [ICU transfer study](https://pmc.ncbi.nlm.nih.gov/articles/PMC5803169/) · [Antibiotic duration study](https://pmc.ncbi.nlm.nih.gov/articles/PMC13258130/) · [Skilled nursing transition study](https://pubmed.ncbi.nlm.nih.gov/19291332/)

MDC demonstrates how to keep **the decision, its earlier history, and its exact source** linked across a stay. It keeps a conflicting referral visible alongside the signed decision and labels missing reasons and follow-up status explicitly. The [case evidence notes](docs/case-evidence.md) map these design choices to the literature and the questions a reviewer can test.

![Case 1 showing admission, transfer, and discharge decisions with the metformin stop selected and its discharge reason highlighted](docs/review.png)

## Demo walkthrough

1. Open **Case 1**. The discharge decision **Metformin · Stopped** is selected by default. Click **View documented reason** to open the discharge summary sentence, then **View prior medication decision** to see the admission hold and its separate rationale in the hospital medicine ward.
2. Select **Carvedilol** under the cardiology transfer. The before-and-after rows show that the administration times changed while the dose amount stayed at 6.25 mg. Case 3 shows a different event: furosemide decreased from 40 mg to 20 mg daily.
3. Return to the metformin discharge stop. Open the lab excerpt to see evidence recorded in the telemetry ward. The discharge follow-up plan is documented, and its status reads **Status not documented**.
4. Select **Atorvastatin** to see a documented hold with **Reason not documented**. Use **Download FHIR R4 bundle** to inspect an export of the complete stay.

**Cases 4–6** cover ICU-to-step-down reconciliation, an inpatient antibiotic course with a planned end date, and conflicting hospital-to-skilled-nursing transfer documents. The [case evidence notes](docs/case-evidence.md) connect each scenario to a primary study and give a task to try in the app.

On a narrow screen, the three panels stack. Selecting a medication jumps to its decision, and selecting a source link jumps to the exact excerpt.

## Run locally

Use Python 3.11. From the repository root in PowerShell or IntelliJ's terminal, run these commands. In IntelliJ, select `.venv\Scripts\python.exe` as the project interpreter.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m flask --app app run
```

Open `http://127.0.0.1:5000/`. SQLite comes with Python. The app loads the synthetic schema and fixture into an in-memory database on each request.

To build a portable browser demo from the same Flask templates and fixture:

```powershell
.\.venv\Scripts\python.exe .\build_demo.py
```

Open `demo-site/index.html` in a browser. The generated pages include working case and source links and a FHIR download for each stay. The [manual Pages workflow](.github/workflows/demo.yml) can publish those files when GitHub Pages is enabled for the repository.

## Data model

| File | Role |
| --- | --- |
| [schema.sql](schema.sql) | Defines hospital stays, ward segments, decisions, excerpts, evidence, and follow-up. Composite foreign keys keep references within a stay. |
| [seed.sql](seed.sql) | Maps 15 decisions across six fictional stays. Includes a scheduling change, a dose-amount change, a later decision linked to an earlier hold, and conflicting transfer documents. |
| [stay.py](stay.py) and [app.py](app.py) | Open the fixture database with foreign-key enforcement and resolve the active stay, decision, and source field. |
| [templates/review.html](templates/review.html) and [static/review.css](static/review.css) | Render the medication timeline, selected decision, and source record. |
| [fhir_export.py](fhir_export.py) and [build_demo.py](build_demo.py) | Export HL7 FHIR R4 resources and generate the static browser demo. |
| [verify_traceability.py](verify_traceability.py), [test_traceability.py](test_traceability.py), and [test_stay_export.py](test_stay_export.py) | Check exact sources, stay ordering, missing values, FHIR references, and static navigation. |

A documented reason comes from its mapped source excerpt. Supporting evidence and conflicting documentation have separate links. Missing reason and follow-up status values remain SQL `NULL` and receive their display labels in the review page. A medication can appear at multiple points with a different action and source at each point.

## HL7 FHIR R4 export

Each stay exports a FHIR R4 (4.0.1) [Bundle](https://hl7.org/fhir/R4/bundle.html) of type `collection`. Internal references use UUID URNs that resolve to entries in that bundle.

| Resource | What MDC exports |
| --- | --- |
| [Encounter](https://hl7.org/fhir/R4/encounter.html) and Location | A parent inpatient encounter and dated child encounters for admission, transfer, and discharge linked through `partOf`. The child encounter records the service and ward. |
| [MedicationStatement](https://hl7.org/fhir/R4/medicationstatement.html) | The documented medication status at each decision, with encounter context and dosage text when recorded. A replacement exports a stopped statement and an active statement for the replacement. Missing reasons produce no reason field. |
| [DocumentReference](https://hl7.org/fhir/R4/documentreference.html) | Exact synthetic text as a UTF-8 attachment, tied to the source encounter and author role. Follow-up and conflicting documents can reference the medication statement through `context.related`. |
| [Provenance](https://hl7.org/fhir/R4/provenance.html) | Connects the exported statements to the source excerpts and links a revision to its earlier statement when the fixture documents that relationship. |

The export represents documented history. It does not send medication orders, ingest HL7 v2 messages, or connect to an EHR. Medication names and regimens use source text. The export has no terminology normalization or implementation-guide certification.

## Validation

```powershell
.\.venv\Scripts\python.exe -m unittest -v
.\.venv\Scripts\python.exe .\verify_traceability.py
```

The expanded fixture passed **16 of 16 local automated tests** using Python 3.11.9, SQLite 3.45.1, and Flask 3.1.3. The answer key matched all **15 decisions across six synthetic stays**. The tests verify cross-case isolation, revision links, schedule versus dose changes, linked follow-up, separation of conflicting sources, FHIR references, and static demo links. All six exports also passed a structural check against [HL7’s FHIR R4 JSON schema](https://hl7.org/fhir/R4/validation.html).

The [GitHub Actions workflow](.github/workflows/tests.yml) runs the tests and CLI verifier for pushes and pull requests targeting `main`. The [peer walkthrough](docs/peer-walkthrough.md) provides source-retrieval tasks and an answer key for a future usability check.

These results describe software behavior on synthetic cases. The original course proposal's pilot targets were planning figures. A timed user comparison and clinical evaluation have yet to be conducted.

## Course credit and scope

The project grew out of **Med Decision Continuity**, a team proposal for a simulated discharge-to-primary-care medication handoff pilot in **INFO-B505 Informatics Project Management** at **IU Indianapolis**. My workstream covered source mapping, traceability, risk, and evaluation. This portfolio implementation extends that workstream across the inpatient stay and documents its software validation separately from the course proposal.

The demo uses manually mapped fictional records. Live EHR integration, automated extraction, and treatment recommendations are outside the project scope.
