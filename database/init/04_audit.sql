BEGIN;
CREATE SCHEMA audit;
CREATE SCHEMA work;



CREATE TABLE audit.file_manifest (
    file_id int PRIMARY KEY,
    source_kind text NOT NULL,
    source_month date,
    archive_uri text NOT NULL,
    sha256 text NOT NULL,
    expected_rows bigint NOT NULL CHECK (expected_rows BETWEEN 1 AND 2147483647),
    schema_signature text NOT NULL,
    registered_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE NULLS NOT DISTINCT (source_kind,source_month,sha256)
);

CREATE TABLE audit.etl_run (
    run_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    package_name text NOT NULL DEFAULT 'yellow_taxi_etl',
    source_month date NOT NULL CHECK (source_month BETWEEN '2023-01-01' AND '2025-12-01'
        AND extract(day FROM source_month)=1),
    trip_file_id int REFERENCES audit.file_manifest,
    lookup_file_id int REFERENCES audit.file_manifest,
    shape_file_id int REFERENCES audit.file_manifest,
    rule_snapshot jsonb NOT NULL,
    build_version text NOT NULL,
    status text NOT NULL DEFAULT 'Running' CHECK (status IN
        ('Running','Skipped','Published','Success','Failed','Restored')),
    started_at timestamptz NOT NULL DEFAULT now(),
    ended_at timestamptz
);
CREATE UNIQUE INDEX one_working_month ON audit.etl_run ((1))
    WHERE status IN ('Running','Published');

CREATE TABLE audit.dq_rule (
    rule_code text NOT NULL,
    version int NOT NULL DEFAULT 1 CHECK (version>0),
    rule_name text NOT NULL,
    rule_type text NOT NULL CHECK (rule_type IN ('Error','Warning')),
    rule_category text NOT NULL CHECK (rule_category IN ('Incoming','Cross-reference','Internal DW')),
    rule_action text NOT NULL CHECK (rule_action IN ('Reject','Allow','Fix')),
    rule_status text NOT NULL DEFAULT 'Active' CHECK (rule_status IN ('Active','Decommissioned')),
    risk_level smallint NOT NULL CHECK (risk_level BETWEEN 1 AND 5),
    parameters jsonb NOT NULL DEFAULT '{}',
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (rule_code,version),
    CHECK ((rule_type='Error')=(rule_action='Reject'))
);
CREATE UNIQUE INDEX active_check ON audit.dq_rule(rule_code) WHERE rule_status='Active';

CREATE TABLE audit.event_log (
    event_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run_id bigint REFERENCES audit.etl_run,
    flow_name text NOT NULL,
    event_type text NOT NULL,
    status text NOT NULL,
    event_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    rows_affected bigint,
    details jsonb NOT NULL DEFAULT '{}'
);
CREATE INDEX flow_history ON audit.event_log(run_id,event_type);

CREATE TABLE audit.rule_result (
    run_id bigint REFERENCES audit.etl_run,
    rule_code text,
    version int,
    eligible_rows bigint NOT NULL,
    violation_count bigint NOT NULL CHECK (violation_count BETWEEN 0 AND eligible_rows),
    outcome text NOT NULL,
    checked_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (run_id,rule_code,version),
    FOREIGN KEY (rule_code,version) REFERENCES audit.dq_rule
);

CREATE TABLE audit.quarantine (
    run_id bigint REFERENCES audit.etl_run,
    file_id int REFERENCES audit.file_manifest,
    row_ordinal int CHECK (row_ordinal>0),
    rule_codes text[] NOT NULL,
    rejected_row jsonb NOT NULL,
    rejected_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (run_id,file_id,row_ordinal)
);

CREATE TABLE work.geometry (
    file_id int, row_ordinal int, boundary_geojson jsonb NOT NULL,
    PRIMARY KEY(file_id,row_ordinal)
);

INSERT INTO audit.dq_rule(rule_code,rule_name,rule_type,rule_category,rule_action,risk_level,parameters) VALUES
('numeric','Representable values','Error','Incoming','Reject',5,'{}'),
('alias','Airport fee spelling','Warning','Incoming','Fix',1,'{}'),
('references','Complete zone snapshots','Error','Cross-reference','Reject',5,'{}'),
('codes','Known non-null categories and date keys','Error','Cross-reference','Reject',4,'{}'),
('unknown','Missing endpoint or rate','Warning','Cross-reference','Allow',2,'{}'),
('duration','Elapsed seconds','Warning','Incoming','Allow',2,'{"seconds":14400}'),
('speed','Moving speed','Warning','Incoming','Allow',2,'{"mph":100}'),
('dates','Historical window','Warning','Incoming','Allow',2,'{"start":"2009-01-01","end":"2027-01-01"}'),
('charges','Incomplete or unbalanced charges','Warning','Internal DW','Allow',3,'{"usd":0.01}'),
('balance','Conservation and dbt tests','Error','Internal DW','Reject',5,'{}');

CREATE VIEW audit.current_month AS
SELECT DISTINCT ON (source_month) *
FROM audit.etl_run WHERE status IN ('Success','Published')
ORDER BY source_month,run_id DESC;
COMMIT;
