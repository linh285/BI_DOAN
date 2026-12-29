select *
from {{ source('staging','yellow_trip') }}
where file_id = {{ var('file_id') | int }}
  and source_month = date '{{ var("month") }}-01'
