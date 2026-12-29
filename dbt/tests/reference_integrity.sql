select 'dim_date' as invalid_dimension
where (select count(*) from {{ ref('dim_date') }} where calendar_date between date '1970-01-01' and date '2041-12-31')
        <> date '2041-12-31' - date '1970-01-01' + 1
   or not exists (select from {{ ref('dim_date') }} where date_sk = -1)

union all

select 'dim_hour'
where (select count(*) from {{ ref('dim_hour') }} where hour_no between 0 and 23) <> 24
   or not exists (select from {{ ref('dim_hour') }} where hour_sk = -1)

union all

select 'dim_zone'
where not exists (select from {{ source('dds', 'published_zones') }} where zone_sk = -1)

{% for name in ['vendor', 'rate', 'payment'] %}
union all

select 'dim_{{ name }}'
where not exists (select from {{ ref('dim_' ~ name) }} where {{ name }}_sk = -1)
   or not exists (select from {{ ref(name) }})
   or exists (
       select * from {{ ref(name) }}
       except
       select * from {{ ref('dim_' ~ name) }}
   )
{% endfor %}
