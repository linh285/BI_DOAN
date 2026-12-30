select d.month_start as month,z.borough,p.payment_type as method,count(*) as trips,sum(total_amount) as net,
count(*) filter(where passenger_count is null) as missing
from dds.v_yellow_trip f
join dds.dim_date d on d.date_sk=pickup_date_sk
join dds.dim_zone z on z.zone_sk=f.pickup_zone_sk
join dds.dim_payment p using(payment_sk)
where f.source_month >= date '2023-01-01' and f.source_month < date '2026-01-01'
group by 1,2,3 order by 1,2,3
