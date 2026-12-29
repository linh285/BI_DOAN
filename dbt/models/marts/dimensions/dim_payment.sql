{{ config(materialized='reference', schema='dds', tags=['reference'], unique_key='payment_sk') }}

select payment_sk, payment_type, payment_name
from {{ ref('payment') }}
