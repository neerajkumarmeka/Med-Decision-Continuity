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
