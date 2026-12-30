select f.pickup_ts::date as day, count(*) as trips, sum(passenger_count) as passengers,
count(passenger_count) as known, sum(total_amount) as net, sum(gross_trip_revenue) as gross,
sum(fare_amount) as fare, sum(tip_amount) as tip, sum(total_amount-fare_amount-tip_amount) as other,
sum(extra) as extra, sum(tolls_amount) as toll, count(*) filter(where is_reversal_candidate) as reversed,
sum(trip_distance) filter(where is_valid_speed) as miles, count(speed_mph) as moving,
sum(total_amount) filter(where total_amount>1000) as high
from dds.v_yellow_trip f
where f.source_month >= date '2023-01-01' and f.source_month < date '2026-01-01'
group by 1 order by 1
