-- PUBLIC: water fault reports per H3 resolution 8 cell, half-year and measure group (INF-17).
-- Contract water_fault_small_areas.v1. Counts of 1 to 4 are hidden, and more cells where the ward totals
-- would give one away. No row means no reports. It holds cells only, never the location of a report.
with cells as (
    select
        p.h3_r8,
        p.period_start,
        p.measure_group,
        sum(p.reports)::bigint as reports,
        {{ union_lists('p._source_ids') }} as _source_ids,
        {{ union_lists('p._raw_paths') }} as _raw_paths
    from {{ ref('int_small_area_piece') }} p
    group by p.h3_r8, p.period_start, p.measure_group
),
months as (
    select
        m.period_start,
        count(distinct m.month) as months_included,
        avg(r.has_point::int) as located_share
    from {{ ref('int_located_month') }} m
    join {{ ref('int_water_fault_report') }} r using (month)
    where m.is_included
    group by m.period_start
)
select
    c.h3_r8,
    c.period_start,
    cast(last_day(c.period_start + interval 5 month) as date) as period_end,
    c.measure_group,
    case when h.h3_r8 is null then c.reports end as reports,
    h.h3_r8 is not null as suppressed,
    h.suppression as suppression_reason,
    w.wards_2026,
    w.crosses_ward_boundary,
    m.months_included,
    round(m.located_share, 3) as located_share,
    case when h.h3_r8 is not null or m.months_included < 6 then 'low' else 'medium' end as confidence,
    c._source_ids,
    c._raw_paths,
    {{ transform_run_id() }} as _transform_run_id
from cells c
join {{ ref('int_small_area_ward') }} w using (h3_r8)
join months m using (period_start)
left join {{ ref('int_hidden_small_area') }} h
    on h.h3_r8 = c.h3_r8 and h.period_start = c.period_start and h.measure_group = c.measure_group
