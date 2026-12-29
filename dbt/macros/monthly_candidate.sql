{% materialization monthly_candidate, adapter='postgres' %}
  {% set month = var('month') %}
  {% if var('run_id') | int < 1 or var('file_id') | int < 1 %}
    {{ exceptions.raise_compiler_error('Supply the active run_id and file_id from Mage.') }}
  {% endif %}
  {% call statement('main') %}
    drop table if exists {{ this }};
    create table work.batch_{{ var('run_id') | int }} (like dds.fact_yellow_trip including all excluding indexes);
    alter table work.batch_{{ var('run_id') | int }} rename to candidate;
    alter table {{ this }} add constraint bound_{{ var('run_id') | int }}
      check (source_month >= date '{{ month }}-01' and source_month < (date '{{ month }}-01'+interval '1 month')::date);
    insert into {{ this }} (
      source_month,
      file_id,
      row_ordinal,
      pickup_ts,
      dropoff_ts,
      pickup_zone_sk,
      dropoff_zone_sk,
      vendor_sk,
      rate_sk,
      payment_sk,
      passenger_count,
      store_and_fwd_flag,
      trip_distance,
      fare_amount,
      extra,
      mta_tax,
      tip_amount,
      tolls_amount,
      improvement_surcharge,
      total_amount,
      congestion_surcharge,
      airport_fee,
      cbd_congestion_fee,
      is_reversal_candidate,
      is_valid_duration,
      is_valid_speed,
      is_historical_date_outlier
    )
    {{ sql }};
    alter table {{ this }} add constraint batch_{{ var('run_id') | int }}_pkey
        primary key (source_month,file_id,row_ordinal);
    create index batch_{{ var('run_id') | int }}_route on {{ this }} (pickup_zone_sk,dropoff_zone_sk);
    create index batch_{{ var('run_id') | int }}_events on {{ this }}
        using brin (pickup_ts,dropoff_ts) with (pages_per_range=64,autosummarize=on);
    analyze {{ this }};
  {% endcall %}
  {% do adapter.commit() %}
  {{ return({'relations':[this.incorporate(type='table')]}) }}
{% endmaterialization %}

{% macro publish_month() %}
  {% call statement('swap',auto_begin=True) %}
    select audit.swap_month({{ var('run_id') | int }})
  {% endcall %}
  {% do adapter.commit() %}
{% endmacro %}
