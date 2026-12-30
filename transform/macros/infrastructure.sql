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
