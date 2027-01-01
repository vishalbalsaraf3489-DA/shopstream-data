{# Use the schema name as written (staging, marts), without a target prefix. #}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {{ (custom_schema_name or target.schema) | trim }}
{%- endmacro %}

{# Read only the newest snapshot of a source table. #}
{% macro latest_snapshot(table) -%}
    (
        select * exclude (load_date)
        from {{ source('shop', table) }}
        where load_date = (select max(load_date) from {{ source('shop', table) }})
    )
{%- endmacro %}
