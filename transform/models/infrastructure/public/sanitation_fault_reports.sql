-- PUBLIC: sanitation fault reports per ward, month and measure group. Contract sanitation_fault_reports.v1.
-- Counts of 1 to 4 are hidden, with everything derived from them. No total over these counts is published
-- anywhere, so no second count has to be hidden. A table that adds such a total must change this first,
-- as int_hidden_water_fault_cell does for water. No row means no reports.
select
    ward_2026,
    month,
    measure_group,
    case when reports >= {{ var('min_cell') }} then reports end as reports,
    case when reports >= {{ var('min_cell') }} then per_1000 end as per_1000,
    population,
    case when reports >= {{ var('min_cell') }} then repeat_share end as repeat_share,
    reports < {{ var('min_cell') }} as suppressed,
    case when reports < {{ var('min_cell') }} then 'primary' end as suppression_reason,
    is_provisional,
    -- Never 'high': reports are not faults, and the population is modelled.
    case when is_provisional or ward_2026 = 'unknown' then 'low' else 'medium' end as confidence,
    _source_ids,
    _raw_paths,
    {{ transform_run_id() }} as _transform_run_id
from {{ ref('m_sanitation_fault_reports') }}
