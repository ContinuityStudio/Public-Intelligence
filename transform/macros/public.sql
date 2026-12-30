{# `min_cell` in domains/infrastructure/question.yaml; a pytest fails if the copies drift. #}
{% macro is_small(count) -%}
({{ count }} > 0 and {{ count }} < {{ var('min_cell') }})
{%- endmacro %}
