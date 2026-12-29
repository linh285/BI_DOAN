with expected as (
  select count(*) as n,min(row_ordinal) as first_row,max(row_ordinal) as last_row,
    count(fare_amount) as fare_amount_known,sum(fare_amount::numeric(10,2)) as fare_amount_net,
    count(extra) as extra_known,sum(extra::numeric(10,2)) as extra_net,
    count(mta_tax) as mta_tax_known,sum(mta_tax::numeric(10,2)) as mta_tax_net,
    count(tip_amount) as tip_amount_known,sum(tip_amount::numeric(10,2)) as tip_amount_net,
    count(tolls_amount) as tolls_amount_known,sum(tolls_amount::numeric(10,2)) as tolls_amount_net,
    count(improvement_surcharge) as improvement_surcharge_known,sum(improvement_surcharge::numeric(10,2)) as improvement_surcharge_net,
    count(total_amount) as total_amount_known,sum(total_amount::numeric(10,2)) as total_amount_net,
    count(congestion_surcharge) as congestion_surcharge_known,sum(congestion_surcharge::numeric(10,2)) as congestion_surcharge_net,
    count(airport_fee) as airport_fee_known,sum(airport_fee::numeric(10,2)) as airport_fee_net,
    count(cbd_congestion_fee) as cbd_congestion_fee_known,sum(cbd_congestion_fee::numeric(10,2)) as cbd_congestion_fee_net,
    sum(greatest(total_amount::numeric(10,2),0)) as positive
  from {{ ref('stg_trip') }}
), actual as (
  select count(*) as n,min(row_ordinal) as first_row,max(row_ordinal) as last_row,
    count(fare_amount) as fare_amount_known,sum(fare_amount) as fare_amount_net,
    count(extra) as extra_known,sum(extra) as extra_net,
    count(mta_tax) as mta_tax_known,sum(mta_tax) as mta_tax_net,
    count(tip_amount) as tip_amount_known,sum(tip_amount) as tip_amount_net,
    count(tolls_amount) as tolls_amount_known,sum(tolls_amount) as tolls_amount_net,
    count(improvement_surcharge) as improvement_surcharge_known,sum(improvement_surcharge) as improvement_surcharge_net,
    count(total_amount) as total_amount_known,sum(total_amount) as total_amount_net,
    count(congestion_surcharge) as congestion_surcharge_known,sum(congestion_surcharge) as congestion_surcharge_net,
    count(airport_fee) as airport_fee_known,sum(airport_fee) as airport_fee_net,
    count(cbd_congestion_fee) as cbd_congestion_fee_known,sum(cbd_congestion_fee) as cbd_congestion_fee_net,
    sum(greatest(total_amount,0)) as positive
  from {{ ref('fact_yellow_trip') }}
)
select 1 from expected e,actual a,audit.etl_run r,audit.file_manifest m
where r.run_id={{ var('run_id') | int }} and m.file_id=r.trip_file_id
and (e is distinct from a or a.first_row<>1 or a.last_row<>m.expected_rows or a.n<>m.expected_rows)

