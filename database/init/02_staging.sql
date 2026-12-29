BEGIN;
CREATE SCHEMA staging;

CREATE TABLE staging.source_file (
    file_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_kind text NOT NULL CHECK (source_kind IN ('yellow_trip','lookup','shape')),
    source_month date,
    source_uri text NOT NULL,
    sha256 text NOT NULL CHECK (sha256 ~ '^[0-9a-f]{64}$'),
    byte_count bigint NOT NULL CHECK (byte_count > 0),
    expected_rows bigint NOT NULL CHECK (expected_rows >= 0),
    schema_signature text NOT NULL,
    source_metadata jsonb NOT NULL DEFAULT '{}',
    registered_at timestamptz NOT NULL DEFAULT current_timestamp,
    CHECK ((source_kind = 'yellow_trip') = (source_month IS NOT NULL)),
    CHECK (extract(day FROM source_month) = 1),
    UNIQUE NULLS NOT DISTINCT (source_kind, source_month, sha256),
    UNIQUE (source_month, file_id),
    UNIQUE (source_kind, file_id)
);

CREATE TABLE staging.yellow_trip (
    source_month date NOT NULL,
    file_id integer NOT NULL,
    row_ordinal integer NOT NULL CHECK (row_ordinal > 0),
    vendor_id bigint,
    pickup_ts timestamp(6),
    dropoff_ts timestamp(6),
    passenger_count numeric,
    trip_distance double precision,
    rate_code numeric,
    store_and_fwd_flag text,
    pickup_location_id bigint,
    dropoff_location_id bigint,
    payment_type bigint,
    fare_amount double precision,
    extra double precision,
    mta_tax double precision,
    tip_amount double precision,
    tolls_amount double precision,
    improvement_surcharge double precision,
    total_amount double precision,
    congestion_surcharge double precision,
    airport_fee double precision,
    cbd_congestion_fee double precision,
    PRIMARY KEY (file_id, row_ordinal),
    FOREIGN KEY (source_month, file_id) REFERENCES staging.source_file (source_month, file_id)
);

CREATE TABLE staging.zone_lookup (
    file_id integer NOT NULL,
    row_ordinal integer NOT NULL CHECK (row_ordinal > 0),
    source_kind text GENERATED ALWAYS AS ('lookup'::text) STORED,
    location_id bigint,
    borough text,
    zone_name text,
    service_zone text,
    PRIMARY KEY (file_id, row_ordinal),
    FOREIGN KEY (source_kind, file_id) REFERENCES staging.source_file (source_kind, file_id)
);

CREATE TABLE staging.zone_shape (
    file_id integer NOT NULL,
    row_ordinal integer NOT NULL CHECK (row_ordinal > 0),
    source_kind text GENERATED ALWAYS AS ('shape'::text) STORED,
    object_id bigint,
    location_id bigint,
    borough text,
    zone_name text,
    shape_leng numeric(24,15),
    shape_area numeric(24,15),
    geometry_wkb bytea,
    native_srid integer,
    geometry_valid boolean,
    PRIMARY KEY (file_id, row_ordinal),
    FOREIGN KEY (source_kind, file_id) REFERENCES staging.source_file (source_kind, file_id)
);
COMMIT;
