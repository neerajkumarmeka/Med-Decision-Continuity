PRAGMA foreign_keys = ON;

CREATE TABLE source_excerpt (
                                case_id TEXT NOT NULL,
                                excerpt_id TEXT NOT NULL,
                                document_title TEXT NOT NULL,
                                excerpt_text TEXT NOT NULL,
                                PRIMARY KEY (case_id, excerpt_id)
);

CREATE TABLE medication_decision (
                                     decision_id INTEGER PRIMARY KEY,
                                     case_id TEXT NOT NULL,
                                     medication TEXT NOT NULL,
                                     action TEXT NOT NULL,
                                     change_excerpt_id TEXT NOT NULL,
                                     reason_excerpt_id TEXT,
                                     UNIQUE (case_id, decision_id),
                                     FOREIGN KEY (case_id, change_excerpt_id)
                                         REFERENCES source_excerpt (case_id, excerpt_id),
                                     FOREIGN KEY (case_id, reason_excerpt_id)
                                         REFERENCES source_excerpt (case_id, excerpt_id)
);

CREATE TABLE decision_evidence (
    case_id TEXT NOT NULL,
    decision_id INTEGER NOT NULL,
    excerpt_id TEXT NOT NULL,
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
