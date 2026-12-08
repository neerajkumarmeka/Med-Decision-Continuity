from base64 import b64encode
from datetime import datetime, timezone
from uuid import NAMESPACE_URL, uuid5

from stay import decision_documents, decisions_for_stay, stay_segments


STATEMENT_STATUS = {
    "started": "active",
    "held": "on-hold",
    "stopped": "stopped",
    "restarted": "active",
    "dose changed": "active",
    "schedule changed": "active",
    "replaced": "stopped",
}


def build_stay_bundle(db, case_id):
    """Map the synthetic stay to a self-contained HL7 FHIR R4 collection."""
    segments = stay_segments(db, case_id)
    if not segments:
        return None

    entries = []
    exported_at = datetime.now(timezone.utc).isoformat(timespec="seconds")

    def reference(resource_type, resource_id):
        key = f"https://github.com/neerajkumarmeka/Med-Decision-Continuity/{case_id}/{resource_type}/{resource_id}"
        return {"reference": f"urn:uuid:{uuid5(NAMESPACE_URL, key)}"}

    def add(resource_type, resource_id, **fields):
        resource = {"resourceType": resource_type, "id": resource_id, **fields}
        ref = reference(resource_type, resource_id)
        entries.append({"fullUrl": ref["reference"], "resource": resource})
        return ref

    patient = add("Patient", case_id, name=[{"text": f"Synthetic patient · {case_id}"}])
    inpatient = {"system": "http://terminology.hl7.org/CodeSystem/v3-ActCode", "code": "IMP"}
    stay = add(
        "Encounter", case_id,
        status="finished", **{"class": inpatient}, subject=patient,
        period={"start": segments[0]["start_at"], "end": segments[-1]["end_at"]},
    )
    locations = {}
    for segment in segments:
        ward = segment["ward"]
        if ward not in locations:
            locations[ward] = add("Location", f"ward-{len(locations) + 1}", name=ward)
        add(
            "Encounter", segment["segment_id"],
            status="finished", **{"class": inpatient}, subject=patient, partOf=stay,
            type=[{"text": segment["phase"]}], serviceType={"text": segment["service"]},
            period={"start": segment["start_at"], "end": segment["end_at"]},
            location=[{"location": locations[ward], "status": "completed"}],
        )

    excerpts = {
        row["excerpt_id"]: row for row in db.execute(
            "SELECT * FROM source_excerpt WHERE case_id = ? ORDER BY excerpt_id", (case_id,)
        )
    }
    authors = {}
    for excerpt in excerpts.values():
        role = excerpt["author_role"]
        if role not in authors:
            authors[role] = add(
                "PractitionerRole", f"role-{len(authors) + 1}", code=[{"text": role}]
            )
    exporter = add(
        "Device", "mdc-exporter",
        deviceName=[{"name": "MedDecision Continuity fixture exporter", "type": "user-friendly-name"}],
    )

    related_documents = {}
    for decision in decisions_for_stay(db, case_id):
        decision_id = str(decision["decision_id"])
        change = excerpts[decision["change_excerpt_id"]]
        fields, evidence, conflicting, follow_ups = decision_documents(db, decision)
        source_ids = list(dict.fromkeys([fields["change"], *([fields["reason"]] if "reason" in fields else [])]))
        derived_ids = list(dict.fromkeys(source_ids + [row["excerpt_id"] for row in evidence]))
        statement_fields = {
            "subject": patient,
            "context": reference("Encounter", decision["segment_id"]),
            "effectiveDateTime": decision["occurred_at"],
            "dateAsserted": change["documented_at"],
            "informationSource": authors[change["author_role"]],
            "derivedFrom": [reference("DocumentReference", key) for key in derived_ids],
        }
        if "reason" in fields:
            reason_field = "statusReason" if decision["action"] in ("held", "stopped") else "reasonCode"
            statement_fields[reason_field] = [{"text": excerpts[fields["reason"]]["excerpt_text"]}]
        if decision["before_regimen"] is not None:
            statement_fields["note"] = [{"text": f"Previous documented regimen: {decision['before_regimen']}"}]
        if decision["after_regimen"] is not None:
            statement_fields["dosage"] = [{"text": decision["after_regimen"]}]

        targets = [add(
            "MedicationStatement", decision_id,
            status=STATEMENT_STATUS[decision["action"]],
            medicationCodeableConcept={"text": decision["medication"]},
            **statement_fields,
        )]
        replacement = decision["replacement_medication"]
        if replacement is not None:
            targets.append(add(
                "MedicationStatement", f"{decision_id}-replacement",
                status="active", medicationCodeableConcept={"text": replacement},
                **statement_fields,
            ))

        entities = [
            {"role": "source", "what": reference("DocumentReference", key)} for key in source_ids
        ]
        if decision["previous_decision_id"] is not None:
            entities.append({
                "role": "revision",
                "what": reference("MedicationStatement", str(decision["previous_decision_id"])),
            })
        add(
            "Provenance", decision_id,
            target=targets, recorded=exported_at,
            activity={"text": f"Transcribed documented medication decision: {decision['action']}"},
            agent=[{"who": exporter}], entity=entities,
        )
        for follow_up in follow_ups:
            status = follow_up["status"]
            related_documents.setdefault(follow_up["excerpt_id"], []).append(
                (targets, "Follow-up status: " + (status if status is not None else "not documented"))
            )
        for excerpt in conflicting:
            related_documents.setdefault(excerpt["excerpt_id"], []).append(
                (targets, "Conflicting documentation")
            )

    for excerpt_id, excerpt in excerpts.items():
        context = {"encounter": [reference("Encounter", excerpt["segment_id"])]}
        fields = {}
        if excerpt_id in related_documents:
            links = related_documents[excerpt_id]
            context["related"] = list({
                target["reference"]: target for targets, _ in links for target in targets
            }.values())
            fields["description"] = " · ".join(dict.fromkeys(description for _, description in links))
        add(
            "DocumentReference", excerpt_id,
            status="current", subject=patient, author=[authors[excerpt["author_role"]]],
            context=context,
            content=[{"attachment": {
                "contentType": "text/plain; charset=utf-8",
                "data": b64encode(excerpt["excerpt_text"].encode("utf-8")).decode("ascii"),
                "title": excerpt["document_title"], "creation": excerpt["documented_at"],
            }}],
            **fields,
        )

    return {
        "resourceType": "Bundle", "id": case_id, "type": "collection",
        "timestamp": exported_at, "entry": entries,
    }
