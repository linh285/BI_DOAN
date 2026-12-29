{{ config(materialized='reference', schema='dds', tags=['reference'], unique_key='hour_sk') }}

select
    (h + 1)::smallint as hour_sk,
    h::smallint as hour_no,
    lpad(h::text, 2, '0') || ':00' as hour_label
from generate_series(0, 23) as hours(h)
