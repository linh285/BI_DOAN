select
    t.*,
    coalesce(pickup.zone_sk, -1) as pickup_zone_sk,
    coalesce(dropoff.zone_sk, -1) as dropoff_zone_sk,
    coalesce(v.vendor_sk, -1) as vendor_sk,
    coalesce(r.rate_sk, -1) as rate_sk,
    coalesce(p.payment_sk, -1) as payment_sk,
    extract(epoch from t.dropoff_ts - t.pickup_ts) as seconds
from {{ ref('stg_trip') }} t
left join {{ ref('dim_zone') }} pickup on t.pickup_location_id = pickup.location_id
left join {{ ref('dim_zone') }} dropoff on t.dropoff_location_id = dropoff.location_id
left join {{ ref('dim_vendor') }} v on t.vendor_id = v.vendor_id
    and t.source_month >= v.valid_from
    and (t.source_month < v.valid_to or v.valid_to is null)
left join {{ ref('dim_rate') }} r on t.rate_code = r.rate_code
left join {{ ref('dim_payment') }} p on t.payment_type = p.payment_type
