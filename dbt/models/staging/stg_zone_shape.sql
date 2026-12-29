select
    s.location_id,
    s.file_id as shape_file_id,
    s.row_ordinal as shape_ordinal,
    g.boundary_geojson
from {{ source('staging', 'zone_shape') }} s
join {{ source('work', 'geometry') }} g using (file_id, row_ordinal)
