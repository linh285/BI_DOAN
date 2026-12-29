select d.month_start as month,pickup_zone_sk as origin,dropoff_zone_sk as destination,count(*) as trips,sum(total_amount) as net
from dds.v_yellow_trip f join dds.dim_date d on d.date_sk=pickup_date_sk
group by 1,2,3 order by 1,2,3
