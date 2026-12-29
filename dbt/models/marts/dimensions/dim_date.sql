{{ config(materialized='reference', schema='dds', tags=['reference'], unique_key='date_sk') }}

with calendar as (
    select date '1970-01-01' + i as d
    from generate_series(0, date '2041-12-31' - date '1970-01-01') as days(i)
)
select
    d - date '1899-12-31' as date_sk,
    d as calendar_date,
    extract(year from d)::smallint as calendar_year,
    extract(quarter from d)::smallint as quarter_no,
    extract(month from d)::smallint as month_no,
    d - (extract(day from d)::integer - 1) as month_start,
    extract(day from d)::smallint as day_no,
    extract(isodow from d)::smallint as iso_weekday,
    to_char(d, 'FMDay') as weekday_name,
    extract(isodow from d) >= 6 as is_weekend
from calendar
