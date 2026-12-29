select location_id from {{ ref('dim_zone') }}
where (location_id in (264,265)) <> (boundary_geojson is null)
union all
select null where (select count(*) from {{ ref('dim_zone') }})<>265

