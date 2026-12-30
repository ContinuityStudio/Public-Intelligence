-- PUBLIC: last 12 settled months against the 12 before, per ward and measure group (INF-06, INF-08).
-- A count of 1 to 4 is hidden with its rate. The change is hidden when either count is.
with flagged as (
    select *, {{ is_small('reports_before') }} as small_before, {{ is_small('reports_after') }} as small_after
    from {{ ref('m_water_fault_trend') }}
),
lineage as (
    select {{ union_lists('_source_ids') }} as _source_ids, {{ union_lists('_raw_paths') }} as _raw_paths
    from {{ ref('m_water_fault_reports') }}
)
select
    ward_2026,
    measure_group,
    cast(before_from as date) as before_from,
    cast(before_to as date) as before_to,
    cast(after_from as date) as after_from,
    cast(after_to as date) as after_to,
    case when not small_before then reports_before end as reports_before,
    case when not small_after then reports_after end as reports_after,
    population,
    {% for period in ['before', 'after'] %}{% for part in ['', '_low', '_high'] -%}
    case when not small_{{ period }} then nullif(per_1000_{{ period }}{{ part }}, 'nan'::double) end
        as per_1000_{{ period }}{{ part }},
    {% endfor %}{% endfor -%}
    case when not small_before and not small_after then nullif(change_pct, 'nan'::double) end as change_pct,
    direction,
    known_ward_share_before,
    known_ward_share_after,
    small_before or small_after as suppressed,
    case when small_before or small_after or direction = 'too_few_reports' then 'low' else 'medium' end as confidence,
    l._source_ids,
    l._raw_paths,
    {{ transform_run_id() }} as _transform_run_id
from flagged cross join lineage l
