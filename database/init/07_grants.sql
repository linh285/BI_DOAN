GRANT USAGE ON SCHEMA dds TO bi_reader;
GRANT SELECT ON dds.v_yellow_trip, dds.dim_date, dds.dim_hour, dds.dim_vendor,
    dds.dim_payment, dds.dim_rate, dds.dim_zone TO bi_reader;
RESET ROLE;
REVOKE CREATE ON DATABASE yellow FROM etl_runner;
