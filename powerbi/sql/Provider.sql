select f.pickup_ts::date as day,h.hour_no as hour,z.borough,v.vendor_id as provider, v.valid_from,
count(*) as trips,sum(total_amount) as net
from dds.v_yellow_trip f
join dds.dim_hour h on h.hour_sk=f.pickup_hour_sk
join dds.dim_zone z on z.zone_sk=f.pickup_zone_sk
join dds.dim_vendor v using(vendor_sk)
group by 1,2,3,4,5 order by 1,2,3,4,5
