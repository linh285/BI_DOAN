{{ config(materialized='monthly_candidate', alias='candidate') }}

with policy as (
    select (rule_snapshot #>> '{duration,parameters,seconds}')::numeric as max_seconds,
           (rule_snapshot #>> '{speed,parameters,mph}')::numeric as max_speed,
           (rule_snapshot #>> '{dates,parameters,start}')::date as earliest,
           (rule_snapshot #>> '{dates,parameters,end}')::date as latest
    from audit.etl_run r
    join {{ ref('dim_date') }} d on d.calendar_date = r.source_month
    where r.run_id = {{ var('run_id') | int }}
      and r.source_month = date '{{ var("month") }}-01'
      and r.trip_file_id = {{ var('file_id') | int }}
      and (select count(*) from {{ ref('dim_hour') }} where hour_no between 0 and 23) = 24
)
select
    t.source_month,
    t.file_id,
    t.row_ordinal,
    t.pickup_ts,
    t.dropoff_ts,
    t.pickup_zone_sk,
    t.dropoff_zone_sk,
    t.vendor_sk,
    t.rate_sk,
    t.payment_sk,
    passenger_count::smallint as passenger_count,
    store_and_fwd_flag,
    trip_distance::numeric(10,2) as trip_distance,
    fare_amount::numeric(10,2) as fare_amount,
    extra::numeric(10,2) as extra,
    mta_tax::numeric(10,2) as mta_tax,
    tip_amount::numeric(10,2) as tip_amount,
    tolls_amount::numeric(10,2) as tolls_amount,
    improvement_surcharge::numeric(10,2) as improvement_surcharge,
    total_amount::numeric(10,2) as total_amount,
    congestion_surcharge::numeric(10,2) as congestion_surcharge,
    airport_fee::numeric(10,2) as airport_fee,
    cbd_congestion_fee::numeric(10,2) as cbd_congestion_fee,
    rev.row_ordinal is not null as is_reversal_candidate,
    coalesce(seconds > 0 and seconds <= max_seconds, false) as is_valid_duration,
    coalesce(
        seconds > 0 and seconds <= max_seconds
        and trip_distance > 0
        and trip_distance::numeric(10,2) * 3600 <= max_speed * seconds,
        false
    ) as is_valid_speed,
    coalesce(pickup_ts < earliest or pickup_ts >= latest, false)
        or coalesce(dropoff_ts < earliest or dropoff_ts >= latest, false) as is_historical_date_outlier
from {{ ref('int_trip_keys') }} t
cross join policy
left join {{ ref('int_reversals') }} rev using (file_id, row_ordinal)
