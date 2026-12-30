-- PUBLIC: how many records were left after each cleaning step, citywide per month (PLT-29).
-- Contract water_fault_steps.v1. Rounded to the nearest 10: an exact city total, minus the published
-- wards, could give away a count that is hidden in one ward.
select
    month,
    {% for step in ['received', 'distinct_requests', 'water_faults', 'with_known_ward'] -%}
    cast(round({{ step }} / 10.0) * 10 as bigint) as {{ step }},
    {% endfor -%}
    is_provisional,
    case when is_provisional then 'low' else 'medium' end as confidence,
    _source_ids,
    _raw_paths,
    {{ transform_run_id() }} as _transform_run_id
from {{ ref('m_water_fault_step') }}
