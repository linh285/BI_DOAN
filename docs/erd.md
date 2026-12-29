# PostgreSQL entity relationships

The diagram shows physical foreign keys within two independent schemas. `source_file`, `yellow_trip`, `zone_lookup` and `zone_shape` belong to `staging`. All other tables belong to `dds`. The fact parent represents 36 monthly partitions. Composite keys use multiple marked fields. Two lines from the same dimension indicate independent endpoint roles.

```mermaid
erDiagram
    source_file ||--o{ yellow_trip : "source_month + file_id"
    source_file ||--o{ zone_lookup : "source_kind + file_id"
    source_file ||--o{ zone_shape : "source_kind + file_id"
    dim_vendor ||--o{ fact_yellow_trip : vendor_sk
    dim_rate ||--o{ fact_yellow_trip : rate_sk
    dim_payment ||--o{ fact_yellow_trip : payment_sk
    dim_date ||--o{ fact_yellow_trip : pickup_date_sk
    dim_date ||--o{ fact_yellow_trip : dropoff_date_sk
    dim_hour ||--o{ fact_yellow_trip : pickup_hour_sk
    dim_hour ||--o{ fact_yellow_trip : dropoff_hour_sk
    dim_zone ||--o{ fact_yellow_trip : pickup_zone_sk
    dim_zone ||--o{ fact_yellow_trip : dropoff_zone_sk
    dim_date {
        int4 date_sk PK
        date calendar_date
        int2 calendar_year
        int2 quarter_no
        int2 month_no
        date month_start
        int2 day_no
        int2 iso_weekday
        text weekday_name
        bool is_weekend
    }
    dim_hour {
        int2 hour_sk PK
        int2 hour_no
        text hour_label
    }
    dim_payment {
        int2 payment_sk PK
        int4 payment_type
        text payment_name
    }
    dim_rate {
        int2 rate_sk PK
        int4 rate_code
        text rate_name
    }
    dim_vendor {
        int2 vendor_sk PK
        int4 vendor_id
        text vendor_name
        date valid_from
        date valid_to
        text evidence
    }
    dim_zone {
        int4 zone_sk PK
        int4 location_id
        text zone_name
        text borough
        text service_zone
        text zone_kind
        int4 lookup_file_id
        int4 lookup_ordinal
        int4 shape_file_id
        int4 shape_ordinal
        jsonb boundary_geojson
    }
    fact_yellow_trip {
        timestamp pickup_ts
        timestamp dropoff_ts
        date source_month PK
        int4 file_id PK
        int4 row_ordinal PK
        int4 pickup_zone_sk FK
        int4 dropoff_zone_sk FK
        int4 pickup_date_sk FK
        int4 dropoff_date_sk FK
        int2 pickup_hour_sk FK
        int2 dropoff_hour_sk FK
        int2 vendor_sk FK
        int2 rate_sk FK
        int2 payment_sk FK
        int2 passenger_count
        text store_and_fwd_flag
        numeric trip_distance
        numeric fare_amount
        numeric extra
        numeric mta_tax
        numeric tip_amount
        numeric tolls_amount
        numeric improvement_surcharge
        numeric total_amount
        numeric congestion_surcharge
        numeric airport_fee
        numeric cbd_congestion_fee
        numeric trip_duration_seconds
        bool is_valid_duration
        bool is_valid_speed
        bool is_reversal_candidate
        bool is_complete_monetary
        bool is_historical_date_outlier
    }
    source_file {
        int4 file_id PK
        text source_kind
        date source_month
        text source_uri
        text sha256
        int8 byte_count
        int8 expected_rows
        text schema_signature
        jsonb source_metadata
        timestamptz registered_at
    }
    yellow_trip {
        date source_month FK
        int4 file_id PK, FK
        int4 row_ordinal PK
        int8 vendor_id
        timestamp pickup_ts
        timestamp dropoff_ts
        numeric passenger_count
        float8 trip_distance
        numeric rate_code
        text store_and_fwd_flag
        int8 pickup_location_id
        int8 dropoff_location_id
        int8 payment_type
        float8 fare_amount
        float8 extra
        float8 mta_tax
        float8 tip_amount
        float8 tolls_amount
        float8 improvement_surcharge
        float8 total_amount
        float8 congestion_surcharge
        float8 airport_fee
        float8 cbd_congestion_fee
    }
    zone_lookup {
        int4 file_id PK, FK
        int4 row_ordinal PK
        text source_kind FK
        int8 location_id
        text borough
        text zone_name
        text service_zone
    }
    zone_shape {
        int4 file_id PK, FK
        int4 row_ordinal PK
        text source_kind FK
        int8 object_id
        int8 location_id
        text borough
        text zone_name
        numeric shape_leng
        numeric shape_area
        bytea geometry_wkb
        int4 native_srid
        bool geometry_valid
    }
```

The fact primary key combines `source_month`, `file_id` and `row_ordinal`. Monthly partition replacement publishes a single validated file version. Zone source positions remain audit values.

`dds.v_yellow_trip` projects every fact column plus `party_band` derived from nullable `passenger_count`, net and positive charges, estimated driver earnings, eligible speed, signed residual and pickup file-month mismatch. It has the same grain.
