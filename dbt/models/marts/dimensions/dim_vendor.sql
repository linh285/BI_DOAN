{{ config(materialized='reference', schema='dds', tags=['reference'], unique_key='vendor_sk') }}

select vendor_sk, vendor_id, vendor_name, valid_from, valid_to, evidence
from {{ ref('vendor') }}
