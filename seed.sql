-- All people, locations, dates, excerpts, and medication histories are fictional.
-- Times use a fixed UTC offset so the chronology is reproducible.
INSERT INTO hospital_stay (case_id, label) VALUES
    ('case-001', 'Hospital medicine → cardiology'),
    ('case-002', 'General medicine'),
    ('case-003', 'Cardiology → hospital medicine');

INSERT INTO stay_segment (case_id, segment_id, phase, service, ward, start_at, end_at)
VALUES
    ('case-001', 'admission', 'Admission', 'Hospital medicine', 'Medical ward',
     '2026-04-06T08:00:00-04:00', '2026-04-07T08:30:00-04:00'),
    ('case-001', 'transfer', 'Transfer', 'Cardiology', 'Telemetry ward',
     '2026-04-07T08:30:00-04:00', '2026-04-09T08:00:00-04:00'),
    ('case-001', 'discharge', 'Discharge', 'Cardiology', 'Telemetry ward',
     '2026-04-09T08:00:00-04:00', '2026-04-09T12:00:00-04:00'),
    ('case-002', 'admission', 'Admission', 'Hospital medicine', 'Medical ward',
     '2026-04-12T10:00:00-04:00', '2026-04-13T08:00:00-04:00'),
    ('case-002', 'discharge', 'Discharge', 'Hospital medicine', 'Medical ward',
     '2026-04-13T08:00:00-04:00', '2026-04-13T12:00:00-04:00'),
    ('case-003', 'admission', 'Admission', 'Cardiology', 'Telemetry ward',
     '2026-04-18T08:00:00-04:00', '2026-04-19T13:00:00-04:00'),
    ('case-003', 'transfer', 'Transfer', 'Hospital medicine', 'Medical ward',
     '2026-04-19T13:00:00-04:00', '2026-04-20T08:00:00-04:00'),
    ('case-003', 'discharge', 'Discharge', 'Hospital medicine', 'Medical ward',
     '2026-04-20T08:00:00-04:00', '2026-04-20T12:00:00-04:00');

INSERT INTO source_excerpt
    (case_id, excerpt_id, document_title, excerpt_text, segment_id, author_role, documented_at)
VALUES
    ('case-001', 'metformin-admission-hold', 'Fictional Admission Medication Review',
     'Metformin was held on admission pending review of kidney function.',
     'admission', 'Admitting physician', '2026-04-06T10:15:00-04:00'),
    ('case-001', 'carvedilol-schedule', 'Fictional Cardiology Transfer Note',
     'The carvedilol 6.25 mg doses were moved from 08:00 and 20:00 to 09:00 and 21:00 to align with the receiving ward medication schedule.',
     'transfer', 'Cardiology physician', '2026-04-07T10:10:00-04:00'),
    ('case-001', 'metformin-stop', 'Fictional Discharge Summary',
     'Metformin was stopped because kidney function was declining.',
     'discharge', 'Discharging physician', '2026-04-09T10:10:00-04:00'),
    ('case-001', 'atorvastatin-hold', 'Fictional Discharge Summary',
     'Atorvastatin was held.',
     'discharge', 'Discharging physician', '2026-04-09T10:10:00-04:00'),
    ('case-001', 'kidney-lab-trend', 'Fictional Laboratory Results',
     'Serum creatinine increased from 1.1 to 1.8 mg/dL during admission.',
     'transfer', 'Laboratory staff', '2026-04-08T14:35:00-04:00'),
    ('case-001', 'metformin-follow-up', 'Fictional Discharge Summary',
     'The discharge plan calls for primary care to review kidney function at follow-up.',
     'discharge', 'Discharging physician', '2026-04-09T10:10:00-04:00'),
    ('case-002', 'discharge-change-01', 'Fictional Discharge Summary',
     'Amlodipine was started at discharge for persistent hypertension.',
     'discharge', 'Discharging physician', '2026-04-13T09:15:00-04:00'),
    ('case-003', 'discharge-change-01', 'Fictional Discharge Summary',
     'Losartan was restarted after blood pressure stabilized.',
     'discharge', 'Discharging physician', '2026-04-20T09:10:00-04:00'),
    ('case-003', 'omeprazole-replace', 'Fictional Discharge Summary',
     'Omeprazole was replaced with pantoprazole to match the discharge formulary.',
     'discharge', 'Discharging physician', '2026-04-20T09:20:00-04:00'),
    ('case-003', 'furosemide-dose', 'Fictional Ward Progress Note',
     'The furosemide dose was reduced from 40 mg to 20 mg daily after edema improved.',
     'transfer', 'Hospital medicine physician', '2026-04-19T15:10:00-04:00');

INSERT INTO medication_decision
    (decision_id, case_id, medication, action, change_excerpt_id, reason_excerpt_id, segment_id,
     occurred_at, before_regimen, after_regimen, replacement_medication, previous_decision_id)
VALUES
    (7, 'case-001', 'Metformin', 'held', 'metformin-admission-hold', 'metformin-admission-hold',
     'admission', '2026-04-06T10:00:00-04:00', NULL, NULL, NULL, NULL),
    (8, 'case-001', 'Carvedilol', 'schedule changed', 'carvedilol-schedule', 'carvedilol-schedule',
     'transfer', '2026-04-07T10:00:00-04:00',
     '6.25 mg at 08:00 and 20:00', '6.25 mg at 09:00 and 21:00', NULL, NULL),
    (2, 'case-001', 'Atorvastatin', 'held', 'atorvastatin-hold', NULL,
     'discharge', '2026-04-09T09:00:00-04:00', NULL, NULL, NULL, NULL),
    (1, 'case-001', 'Metformin', 'stopped', 'metformin-stop', 'metformin-stop',
     'discharge', '2026-04-09T09:30:00-04:00', NULL, NULL, NULL, 7),
    (3, 'case-002', 'Amlodipine', 'started', 'discharge-change-01', 'discharge-change-01',
     'discharge', '2026-04-13T09:00:00-04:00', NULL, NULL, NULL, NULL),
    (6, 'case-003', 'Furosemide', 'dose changed', 'furosemide-dose', 'furosemide-dose',
     'transfer', '2026-04-19T15:00:00-04:00', '40 mg daily', '20 mg daily', NULL, NULL),
    (4, 'case-003', 'Losartan', 'restarted', 'discharge-change-01', 'discharge-change-01',
     'discharge', '2026-04-20T09:00:00-04:00', NULL, NULL, NULL, NULL),
    (5, 'case-003', 'Omeprazole', 'replaced', 'omeprazole-replace', 'omeprazole-replace',
     'discharge', '2026-04-20T09:15:00-04:00', NULL, NULL, 'Pantoprazole', NULL);

INSERT INTO decision_evidence (case_id, decision_id, excerpt_id)
VALUES ('case-001', 1, 'kidney-lab-trend');

INSERT INTO decision_follow_up (case_id, decision_id, excerpt_id, status)
VALUES ('case-001', 1, 'metformin-follow-up', NULL);

-- Research-informed scenarios. See docs/case-evidence.md for the source studies.
INSERT INTO hospital_stay (case_id, label) VALUES
    ('case-004', 'ICU to step-down medication reconciliation'),
    ('case-005', 'Pneumonia antibiotic handoff'),
    ('case-006', 'Hospital to skilled nursing medication reconciliation');

INSERT INTO stay_segment (case_id, segment_id, phase, service, ward, start_at, end_at)
VALUES
    ('case-004', 'admission', 'Admission', 'Critical care', 'Medical ICU',
     '2026-05-04T08:00:00-04:00', '2026-05-06T14:00:00-04:00'),
    ('case-004', 'transfer', 'Transfer', 'Hospital medicine', 'Step-down unit',
     '2026-05-06T14:00:00-04:00', '2026-05-08T08:00:00-04:00'),
    ('case-004', 'discharge', 'Discharge', 'Hospital medicine', 'Step-down unit',
     '2026-05-08T08:00:00-04:00', '2026-05-08T12:00:00-04:00'),
    ('case-005', 'admission', 'Admission', 'Hospital medicine', 'Medical ward',
     '2026-05-11T08:00:00-04:00', '2026-05-14T08:00:00-04:00'),
    ('case-005', 'discharge', 'Discharge', 'Hospital medicine', 'Medical ward',
     '2026-05-14T08:00:00-04:00', '2026-05-14T12:00:00-04:00'),
    ('case-006', 'admission', 'Admission', 'Hospital medicine', 'Medical ward',
     '2026-05-18T08:00:00-04:00', '2026-05-21T08:00:00-04:00'),
    ('case-006', 'discharge', 'Discharge', 'Hospital medicine', 'Medical ward',
     '2026-05-21T08:00:00-04:00', '2026-05-21T12:00:00-04:00');

INSERT INTO source_excerpt
    (case_id, excerpt_id, document_title, excerpt_text, segment_id, author_role, documented_at)
VALUES
    ('case-004', 'icu-lisinopril-hold', 'Fictional ICU Admission Note',
     'Home lisinopril was held on ICU admission because of hypotension.',
     'admission', 'Intensivist', '2026-05-04T09:10:00-04:00'),
    ('case-004', 'icu-pantoprazole-start', 'Fictional ICU Admission Note',
     'Pantoprazole was started for stress ulcer prophylaxis during critical illness.',
     'admission', 'Intensivist', '2026-05-04T09:10:00-04:00'),
    ('case-004', 'stepdown-lisinopril-restart', 'Fictional Step-down Medication Review',
     'The receiving physician restarted home lisinopril after documenting stable blood pressure.',
     'transfer', 'Receiving physician', '2026-05-06T15:20:00-04:00'),
    ('case-004', 'stepdown-pantoprazole-stop', 'Fictional Step-down Medication Review',
     'The receiving physician stopped pantoprazole because the ICU-only prophylaxis indication had resolved.',
     'transfer', 'Receiving physician', '2026-05-06T15:20:00-04:00'),
    ('case-005', 'pneumonia-ceftriaxone-start', 'Fictional Admission Treatment Note',
     'IV ceftriaxone was started for community-acquired pneumonia.',
     'admission', 'Admitting physician', '2026-05-11T09:15:00-04:00'),
    ('case-005', 'pneumonia-first-dose', 'Fictional Medication Administration Record',
     'The first inpatient ceftriaxone dose was recorded on May 11 at 09:00.',
     'admission', 'Ward nurse', '2026-05-11T09:10:00-04:00'),
    ('case-005', 'pneumonia-oral-switch', 'Fictional Discharge Medication Reconciliation',
     'IV ceftriaxone was replaced with oral cefpodoxime after the treating team documented clinical improvement.',
     'discharge', 'Discharging physician', '2026-05-14T10:05:00-04:00'),
    ('case-005', 'pneumonia-planned-end', 'Fictional Discharge Antibiotic Plan',
     'The discharge pharmacist documented May 15 as the last planned antibiotic day, counting inpatient doses from May 11.',
     'discharge', 'Discharge pharmacist', '2026-05-14T10:15:00-04:00'),
    ('case-006', 'snf-referral-older-dose', 'Fictional Skilled Nursing Transfer Referral',
     'The referral lists furosemide 40 mg daily.',
     'discharge', 'Discharge coordinator', '2026-05-21T08:30:00-04:00'),
    ('case-006', 'snf-furosemide-final', 'Fictional Signed Discharge Medication List',
     'The prescriber reduced furosemide from 40 mg to 20 mg daily after documenting orthostatic symptoms.',
     'discharge', 'Discharging physician', '2026-05-21T09:15:00-04:00'),
    ('case-006', 'snf-corrected-list-sent', 'Fictional Pharmacy Handoff Note',
     'The discharge pharmacist sent the signed corrected medication list to the receiving skilled nursing facility.',
     'discharge', 'Discharge pharmacist', '2026-05-21T10:15:00-04:00');

INSERT INTO medication_decision
    (decision_id, case_id, medication, action, change_excerpt_id, reason_excerpt_id, segment_id,
     occurred_at, before_regimen, after_regimen, replacement_medication, previous_decision_id)
VALUES
    (9, 'case-004', 'Lisinopril', 'held', 'icu-lisinopril-hold', 'icu-lisinopril-hold',
     'admission', '2026-05-04T09:00:00-04:00', NULL, NULL, NULL, NULL),
    (10, 'case-004', 'Pantoprazole', 'started', 'icu-pantoprazole-start', 'icu-pantoprazole-start',
     'admission', '2026-05-04T09:05:00-04:00', NULL, NULL, NULL, NULL),
    (11, 'case-004', 'Lisinopril', 'restarted', 'stepdown-lisinopril-restart', 'stepdown-lisinopril-restart',
     'transfer', '2026-05-06T15:00:00-04:00', NULL, NULL, NULL, 9),
    (12, 'case-004', 'Pantoprazole', 'stopped', 'stepdown-pantoprazole-stop', 'stepdown-pantoprazole-stop',
     'transfer', '2026-05-06T15:05:00-04:00', NULL, NULL, NULL, 10),
    (13, 'case-005', 'Ceftriaxone', 'started', 'pneumonia-ceftriaxone-start', 'pneumonia-ceftriaxone-start',
     'admission', '2026-05-11T09:00:00-04:00', NULL, NULL, NULL, NULL),
    (14, 'case-005', 'Ceftriaxone', 'replaced', 'pneumonia-oral-switch', 'pneumonia-oral-switch',
     'discharge', '2026-05-14T10:00:00-04:00', NULL, NULL, 'Cefpodoxime', 13),
    (15, 'case-006', 'Furosemide', 'dose changed', 'snf-furosemide-final', 'snf-furosemide-final',
     'discharge', '2026-05-21T09:00:00-04:00', '40 mg daily', '20 mg daily', NULL, NULL);

INSERT INTO decision_evidence (case_id, decision_id, excerpt_id, relationship) VALUES
    ('case-005', 14, 'pneumonia-first-dose', 'supporting'),
    ('case-006', 15, 'snf-referral-older-dose', 'conflicting');

INSERT INTO decision_follow_up (case_id, decision_id, excerpt_id, status) VALUES
    ('case-005', 14, 'pneumonia-planned-end', 'Planned'),
    ('case-006', 15, 'snf-corrected-list-sent', 'Corrected list sent');
