INSERT INTO source_excerpt (case_id, excerpt_id, document_title, excerpt_text)
VALUES
    ('case-001', 'metformin-stop', 'Fictional Discharge Summary',
     'Metformin was stopped because kidney function was declining.'),
    ('case-001', 'atorvastatin-hold', 'Fictional Discharge Summary',
     'Atorvastatin was held.'),
    ('case-001', 'kidney-lab-trend', 'Fictional Laboratory Results',
     'Serum creatinine increased from 1.1 to 1.8 mg/dL during admission.'),
    ('case-001', 'metformin-follow-up', 'Fictional Discharge Summary',
     'The discharge plan calls for primary care to review kidney function at follow-up.');

INSERT INTO medication_decision
    (decision_id, case_id, medication, action, change_excerpt_id, reason_excerpt_id)
VALUES
    (1, 'case-001', 'Metformin', 'stopped', 'metformin-stop', 'metformin-stop'),
    (2, 'case-001', 'Atorvastatin', 'held', 'atorvastatin-hold', NULL);

INSERT INTO decision_evidence (case_id, decision_id, excerpt_id)
VALUES ('case-001', 1, 'kidney-lab-trend');

INSERT INTO decision_follow_up (case_id, decision_id, excerpt_id, status)
VALUES ('case-001', 1, 'metformin-follow-up', NULL);

INSERT INTO source_excerpt (case_id, excerpt_id, document_title, excerpt_text)
VALUES
    ('case-002', 'discharge-change-01', 'Fictional Discharge Summary',
     'Amlodipine was started at discharge for persistent hypertension.');

INSERT INTO medication_decision
    (decision_id, case_id, medication, action, change_excerpt_id, reason_excerpt_id)
VALUES
    (3, 'case-002', 'Amlodipine', 'started', 'discharge-change-01', 'discharge-change-01');

INSERT INTO source_excerpt (case_id, excerpt_id, document_title, excerpt_text)
VALUES
    ('case-003', 'discharge-change-01', 'Fictional Discharge Summary',
     'Losartan was restarted after blood pressure stabilized.'),
    ('case-003', 'omeprazole-replace', 'Fictional Discharge Summary',
     'Omeprazole was replaced with pantoprazole to match the discharge formulary.'),
    ('case-003', 'furosemide-dose', 'Fictional Discharge Summary',
     'The furosemide dose was reduced from 40 mg to 20 mg daily after edema improved.');

INSERT INTO medication_decision
    (decision_id, case_id, medication, action, change_excerpt_id, reason_excerpt_id)
VALUES
    (4, 'case-003', 'Losartan', 'restarted', 'discharge-change-01', 'discharge-change-01'),
    (5, 'case-003', 'Omeprazole → pantoprazole', 'replaced', 'omeprazole-replace', 'omeprazole-replace'),
    (6, 'case-003', 'Furosemide', 'dose changed', 'furosemide-dose', 'furosemide-dose');
