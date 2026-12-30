select d.month_start as month,party_band as party,r.rate_code as rate,
z.borough,p.payment_type as method,
case when trip_distance is null or trip_distance<0 then 0 when trip_distance=0 then 1
when trip_distance<1 then 2 when trip_distance<3 then 3 when trip_distance<5 then 4
when trip_distance<10 then 5 when trip_distance<20 then 6 else 7 end as band,
count(*) as trips,count(speed_mph) as moving,round(sum(speed_mph),6) as speeds,
count(*) filter(where eligible) as cards,round(sum(tip_amount/fare_amount) filter(where eligible),8) as ratios,
count(*) filter(where eligible and fare_amount>=1) as stable,
round(sum(tip_amount/fare_amount) filter(where eligible and fare_amount>=1),8) as filtered,
sum(total_amount) as net
from dds.v_yellow_trip f
join dds.dim_date d on d.date_sk=pickup_date_sk
join dds.dim_rate r using(rate_sk) join dds.dim_payment p using(payment_sk)
join dds.dim_zone z on z.zone_sk=f.pickup_zone_sk
cross join lateral (select p.payment_type=1 and fare_amount>0 and total_amount>0 and tip_amount>=0 as eligible) e
where f.source_month >= date '2023-01-01' and f.source_month < date '2026-01-01'
group by 1,2,3,4,5,6 order by 1,2,3,4,5,6
