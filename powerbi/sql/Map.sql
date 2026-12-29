select 'PU' as role,d.month_start as month,pickup_zone_sk as zone_sk,count(*) as trips,sum(total_amount) as net
from dds.v_yellow_trip f join dds.dim_date d on d.date_sk=pickup_date_sk group by 2,3
union all
select 'DO',d.month_start,dropoff_zone_sk,count(*),null
from dds.v_yellow_trip f join dds.dim_date d on d.date_sk=dropoff_date_sk group by 2,3 order by 1,2,3
