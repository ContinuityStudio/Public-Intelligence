-- PUBLIC: water fault reports per ward, month and measure group. Contract water_fault_reports.v1.
-- Counts of 1 to 4 are hidden, and sometimes one more count so that nobody can work them out.
-- Everything derived from a hidden count is hidden too. No row means no reports.
select
    r.ward_2026,
    r.month,
    r.measure_group,
    case when h.ward_2026 is null then r.reports end as reports,
    case when h.ward_2026 is null then r.per_1000 end as per_1000,
    r.population,
    case when h.ward_2026 is null then r.repeat_share end as repeat_share,
    h.ward_2026 is not null as suppressed,
    h.suppression as suppression_reason,
    r.is_provisional,
    -- Never 'high': reports are not faults, and the population is modelled.
    case when r.is_provisional or r.ward_2026 = 'unknown' then 'low' else 'medium' end as confidence,
    r._source_ids,
    r._raw_paths,
    {{ transform_run_id() }} as _transform_run_id
from {{ ref('m_water_fault_reports') }} r
left join {{ ref('int_hidden_water_fault_cell') }} h
    on h.ward_2026 = r.ward_2026 and h.month = r.month and h.measure_group = r.measure_group
