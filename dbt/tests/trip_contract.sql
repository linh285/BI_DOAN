select f.row_ordinal
from {{ ref('fact_yellow_trip') }} f
left join {{ ref('int_trip_keys') }} t using (source_month,file_id,row_ordinal)
join audit.etl_run r on r.run_id={{ var('run_id') | int }}
where t.row_ordinal is null
   or (f.vendor_sk = -1) <> (t.vendor_id is null)
   or (f.payment_sk = -1) <> (t.payment_type is null)
   or (f.rate_sk = -1) <> (t.rate_code is null)
   or (f.pickup_zone_sk = -1) <> (t.pickup_location_id is null or t.pickup_location_id not between 1 and 265)
   or (f.dropoff_zone_sk = -1) <> (t.dropoff_location_id is null or t.dropoff_location_id not between 1 and 265)
   or f.pickup_ts is distinct from t.pickup_ts
   or f.dropoff_ts is distinct from t.dropoff_ts
   or (f.pickup_zone_sk,f.dropoff_zone_sk,f.vendor_sk,f.rate_sk,f.payment_sk)
      is distinct from (t.pickup_zone_sk,t.dropoff_zone_sk,t.vendor_sk,t.rate_sk,t.payment_sk)
   or f.passenger_count is distinct from t.passenger_count
   or f.store_and_fwd_flag is distinct from t.store_and_fwd_flag
   or f.trip_distance is distinct from t.trip_distance::numeric(10,2)
   or f.is_historical_date_outlier <> (
       coalesce(f.pickup_ts::date < (r.rule_snapshot #>> '{dates,parameters,start}')::date
             or f.pickup_ts::date >= (r.rule_snapshot #>> '{dates,parameters,end}')::date,false)
       or coalesce(f.dropoff_ts::date < (r.rule_snapshot #>> '{dates,parameters,start}')::date
             or f.dropoff_ts::date >= (r.rule_snapshot #>> '{dates,parameters,end}')::date,false))
   or f.total_amount is distinct from t.total_amount::numeric(10,2)
   or f.is_valid_duration <> coalesce(t.seconds>0 and t.seconds <= (r.rule_snapshot #>> '{duration,parameters,seconds}')::numeric,false)
   or f.is_valid_speed <> coalesce(f.is_valid_duration and f.trip_distance>0
       and f.trip_distance*3600 <= (r.rule_snapshot #>> '{speed,parameters,mph}')::numeric*t.seconds,false)

