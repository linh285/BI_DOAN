{{ config(materialized='reference', schema='dds', tags=['reference'], unique_key='rate_sk') }}

select rate_sk, rate_code, rate_name
from {{ ref('rate') }}
