select 'PU' as role,d.month_start as month,d.iso_weekday as dow,h.hour_no as hour,z.zone_sk,count(*) as trips,sum(total_amount) as net
from dds.v_yellow_trip f
join dds.dim_date d on d.date_sk=pickup_date_sk
join dds.dim_hour h on h.hour_sk=pickup_hour_sk
join dds.dim_zone z on z.zone_sk=pickup_zone_sk
where f.source_month >= date '2023-01-01' and f.source_month < date '2026-01-01'
group by 2,3,4,5
union all
select 'DO',d.month_start,d.iso_weekday,h.hour_no,z.zone_sk,count(*),null
from dds.v_yellow_trip f
join dds.dim_date d on d.date_sk=dropoff_date_sk
join dds.dim_hour h on h.hour_sk=dropoff_hour_sk
join dds.dim_zone z on z.zone_sk=dropoff_zone_sk
where f.source_month >= date '2023-01-01' and f.source_month < date '2026-01-01'
group by 2,3,4,5 order by 1,2,3,4,5
