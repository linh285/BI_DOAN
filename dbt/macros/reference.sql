{% materialization reference, adapter='postgres' %}
    {% set key = config.require('unique_key') %}
    {% call statement('main') %}
        create temporary table reference_rows on commit drop as
        {{ sql }};

        alter table reference_rows add primary key ({{ key }});

        do $guard$
        begin
            if exists (
                select * from {{ this }} where {{ key }} <> -1
                except
                select * from reference_rows
            ) then
                raise exception 'Reference conflict in {{ this.identifier }}: existing members must keep their keys and values';
            end if;
        end
        $guard$;

        insert into {{ this }}
        select r.*
        from reference_rows r
        where not exists (select 1 from {{ this }} d where d.{{ key }} = r.{{ key }});

        {% if key in ['vendor_sk', 'payment_sk', 'rate_sk'] %}
            select setval(pg_get_serial_sequence('dds.{{ this.identifier }}', '{{ key }}'), max({{ key }}))
            from {{ this }} where {{ key }} > 0;
        {% endif %}
    {% endcall %}
    {% do adapter.commit() %}
    {{ return({'relations': [this.incorporate(type='table')]}) }}
{% endmaterialization %}
