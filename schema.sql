PRAGMA foreign_keys = ON;

CREATE TABLE hospital_stay (
    case_id TEXT PRIMARY KEY NOT NULL,
    label TEXT NOT NULL
);

CREATE TABLE stay_segment (
    case_id TEXT NOT NULL REFERENCES hospital_stay (case_id),
    segment_id TEXT NOT NULL,
    phase TEXT NOT NULL CHECK (phase IN ('Admission', 'Transfer', 'Discharge')),
    service TEXT NOT NULL,
    ward TEXT NOT NULL,
    start_at TEXT NOT NULL,
    end_at TEXT NOT NULL CHECK (end_at > start_at),
    PRIMARY KEY (case_id, segment_id)
);

CREATE TABLE source_excerpt (
                                case_id TEXT NOT NULL,
                                excerpt_id TEXT NOT NULL,
                                document_title TEXT NOT NULL,
                                excerpt_text TEXT NOT NULL,
                                segment_id TEXT NOT NULL,
                                author_role TEXT NOT NULL,
                                documented_at TEXT NOT NULL,
                                PRIMARY KEY (case_id, excerpt_id),
                                FOREIGN KEY (case_id, segment_id)
                                    REFERENCES stay_segment (case_id, segment_id)
);

CREATE TABLE medication_decision (
                                     decision_id INTEGER PRIMARY KEY,
                                     case_id TEXT NOT NULL,
                                     medication TEXT NOT NULL,
                                     action TEXT NOT NULL,
                                     change_excerpt_id TEXT NOT NULL,
                                     reason_excerpt_id TEXT,
                                     segment_id TEXT NOT NULL,
                                     occurred_at TEXT NOT NULL,
                                     before_regimen TEXT,
                                     after_regimen TEXT,
                                     replacement_medication TEXT,
                                     previous_decision_id INTEGER,
                                     UNIQUE (case_id, decision_id),
                                     CHECK (action IN ('started', 'stopped', 'held', 'restarted',
                                                       'replaced', 'dose changed', 'schedule changed')),
                                     CHECK ((action = 'replaced') = (replacement_medication IS NOT NULL)),
                                     CHECK (action NOT IN ('dose changed', 'schedule changed')
                                            OR (before_regimen IS NOT NULL AND after_regimen IS NOT NULL)),
                                     CHECK (previous_decision_id IS NULL OR previous_decision_id != decision_id),
                                     FOREIGN KEY (case_id, segment_id)
                                         REFERENCES stay_segment (case_id, segment_id),
                                     FOREIGN KEY (case_id, previous_decision_id)
                                         REFERENCES medication_decision (case_id, decision_id),
                                     FOREIGN KEY (case_id, change_excerpt_id)
                                         REFERENCES source_excerpt (case_id, excerpt_id),
                                     FOREIGN KEY (case_id, reason_excerpt_id)
                                         REFERENCES source_excerpt (case_id, excerpt_id)
);

CREATE TABLE decision_evidence (
    case_id TEXT NOT NULL,
    decision_id INTEGER NOT NULL,
    excerpt_id TEXT NOT NULL,
    relationship TEXT NOT NULL DEFAULT 'supporting' CHECK (relationship IN ('supporting', 'conflicting')),
    PRIMARY KEY (case_id, decision_id, excerpt_id),
    FOREIGN KEY (case_id, decision_id)
        REFERENCES medication_decision (case_id, decision_id),
    FOREIGN KEY (case_id, excerpt_id)
        REFERENCES source_excerpt (case_id, excerpt_id)
);

CREATE TABLE decision_follow_up (
    follow_up_id INTEGER PRIMARY KEY,
    case_id TEXT NOT NULL,
    decision_id INTEGER NOT NULL,
    excerpt_id TEXT NOT NULL,
    status TEXT,
    FOREIGN KEY (case_id, decision_id)
        REFERENCES medication_decision (case_id, decision_id),
    FOREIGN KEY (case_id, excerpt_id)
        REFERENCES source_excerpt (case_id, excerpt_id)
);
