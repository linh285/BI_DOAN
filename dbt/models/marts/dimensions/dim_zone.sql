{{ config(materialized='table', alias='dim_zone_candidate') }}

select
    coalesce(z.zone_sk, nextval(pg_get_serial_sequence('dds.dim_zone', 'zone_sk')))::integer as zone_sk,
    l.location_id,
    l.zone_name,
    l.borough,
    l.service_zone,
    case l.location_id
        when 264 then 'unknown_location'
        when 265 then 'outside_nyc'
        else 'regular'
    end as zone_kind,
    l.lookup_file_id,
    l.lookup_ordinal,
    s.shape_file_id,
    s.shape_ordinal,
    s.boundary_geojson
from {{ ref('stg_zone_lookup') }} l
left join {{ ref('stg_zone_shape') }} s using (location_id)
left join {{ source('dds', 'published_zones') }} z using (location_id)
