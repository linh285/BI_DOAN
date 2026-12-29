select
    location_id::integer as location_id,
    zone_name,
    borough,
    service_zone,
    file_id as lookup_file_id,
    row_ordinal as lookup_ordinal
from {{ source('staging', 'zone_lookup') }}
