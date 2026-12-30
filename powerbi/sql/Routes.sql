select d.month_start as month,pickup_zone_sk as origin,dropoff_zone_sk as destination,count(*) as trips,sum(total_amount) as net
from dds.v_yellow_trip f join dds.dim_date d on d.date_sk=pickup_date_sk
where f.source_month >= date '2023-01-01' and f.source_month < date '2026-01-01'
group by 1,2,3 order by 1,2,3
