{{ config(materialized='table') }}

select distinct n.file_id, n.row_ordinal
from {{ ref('stg_trip') }} n
join {{ ref('stg_trip') }} p
    on p.file_id = n.file_id
   and p.total_amount = -n.total_amount
   and coalesce(p.pickup_ts, '-infinity') = coalesce(n.pickup_ts, '-infinity')
   and row(
       p.vendor_id, p.pickup_ts, p.dropoff_ts, p.pickup_location_id,
       p.dropoff_location_id, p.trip_distance, p.passenger_count, p.rate_code
   ) is not distinct from row(
       n.vendor_id, n.pickup_ts, n.dropoff_ts, n.pickup_location_id,
       n.dropoff_location_id, n.trip_distance, n.passenger_count, n.rate_code
   )
   and abs(p.fare_amount) is not distinct from abs(n.fare_amount)
   and abs(p.extra) is not distinct from abs(n.extra)
   and abs(p.mta_tax) is not distinct from abs(n.mta_tax)
   and abs(p.tip_amount) is not distinct from abs(n.tip_amount)
   and abs(p.tolls_amount) is not distinct from abs(n.tolls_amount)
   and abs(p.improvement_surcharge) is not distinct from abs(n.improvement_surcharge)
   and abs(p.congestion_surcharge) is not distinct from abs(n.congestion_surcharge)
   and abs(p.airport_fee) is not distinct from abs(n.airport_fee)
   and abs(p.cbd_congestion_fee) is not distinct from abs(n.cbd_congestion_fee)
where n.total_amount < 0 and p.total_amount > 0
