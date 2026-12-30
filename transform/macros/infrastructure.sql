{# A month is provisional until `settled_after_months` have passed since it ended, counted back
   from the newest request in the data, not from today. The City back-fills recent months. #}
{% macro is_provisional(month) -%}
(last_day({{ month }}) + interval ({{ var('settled_after_months') }}) month)
    > (select max(created_date) from {{ ref('harm_service_request') }})
{%- endmacro %}

{# Distinct union of a list column over a group, in a stable order. #}
{% macro union_lists(column) -%}
list_sort(list_distinct(flatten(list({{ column }}))))
{%- endmacro %}

{# Null, never zero, when the population is unknown. #}
{% macro per_1000(reports, population) -%}
{{ reports }} * 1000.0 / nullif({{ population }}, 0)
{%- endmacro %}

{# A row without a population does not depend on the population sources. #}
{% macro with_population_sources(source_ids, population_source_ids) -%}
list_sort(list_distinct(list_concat({{ source_ids }}, coalesce({{ population_source_ids }}, []))))
{%- endmacro %}
