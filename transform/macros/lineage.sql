{% macro audit_ddl() %}
create schema if not exists audit;
create table if not exists audit.transform_run (
    run_id varchar primary key,
    git_sha varchar,
    step varchar,
    source_id varchar,
    started_at timestamptz,
    finished_at timestamptz,
    status varchar,
    params json
);
{% endmacro %}

{# One audit row per model/test executed, keyed by dbt invocation + node. #}
{% macro record_transform_runs(results) %}
  {% if execute %}
    {% for r in results if r.node.resource_type == 'model' %}
      insert into audit.transform_run values (
        '{{ invocation_id }}:{{ r.node.name }}',
        '{{ env_var("PI_GIT_SHA", "uncommitted") }}',
        '{{ r.node.name }}',
        null,
        now() - interval ({{ r.execution_time | round(3) }}) second,
        now(),
        '{{ r.status }}',
        '{"invocation_id": "{{ invocation_id }}", "rows_affected": "{{ r.adapter_response.get("rows_affected", "") }}"}'
      ) on conflict do nothing;
    {% endfor %}
  {% endif %}
{% endmacro %}

{# Row lineage id stamped on every harmonised row: matches audit.transform_run.run_id. #}
{% macro transform_run_id() -%}
'{{ invocation_id }}:{{ this.name }}'
{%- endmacro %}

