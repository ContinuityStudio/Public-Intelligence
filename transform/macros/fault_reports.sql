{# Water and sanitation are counted by the same rules, so the rules are written once (INF-14).
   `measure_group_seed` says which complaint codes count, and in which group. #}

{# One row per service request that counts, with its measure group and ward. Reports with no point, or a
   point outside every ward, are 'unknown'. The reported ward is not used: its delimitation (2021 or 2026)
   is not stated by the source. #}
{% macro fault_report_rows(measure_group_seed) -%}
select
    r.notification_id,
    r.complaint_type,
    g.measure_group,
    coalesce(r.ward_2026_from_point, 'unknown') as ward_2026,
    r.created_date,
    cast(r.created_month as date) as month,
    r.days_to_complete,
    r.completed_date,
    r.geo_precision = 'point' as has_point,
    r._source_ids,
    r._raw_paths
from {{ ref('harm_service_request') }} r
join {{ measure_group_seed }} g using (complaint_type)
{%- endmacro %}

{# Distinct reports per ward, month and measure group, also per 1,000 residents. Only combinations with at
   least one report have a row. No row means no reports. #}
{% macro fault_report_counts(report_rows) -%}
with flagged as (
    select
        *,
        -- Meaningless for 'unknown': two reports with no known ward do not share a place.
        case when ward_2026 <> 'unknown'
             then count(*) over (partition by ward_2026, created_date, complaint_type) > 1
        end as is_repeat
    from {{ report_rows }}
),
counted as (
    select
        ward_2026,
        month,
        measure_group,
        count(*) as reports,
        avg(has_point::int) as reports_with_coords_share,
        avg(is_repeat::int) as repeat_share,
        {{ union_lists('_source_ids') }} as _source_ids,
        {{ union_lists('_raw_paths') }} as _raw_paths
    from flagged
    group by ward_2026, month, measure_group
)
select
    c.ward_2026,
    c.month,
    c.measure_group,
    c.reports,
    p.population,
    {{ per_1000('c.reports', 'p.population') }} as per_1000,
    c.reports_with_coords_share,
    c.repeat_share,
    {{ is_provisional('c.month') }} as is_provisional,
    {{ with_population_sources('c._source_ids', 'p._source_ids') }} as _source_ids,
    c._raw_paths,
    {{ transform_run_id() }} as _transform_run_id
from counted c
left join {{ ref('harm_geo_population') }} p
    on p.area_type = 'cct_ward' and p.vintage = '2026' and p.area_code = c.ward_2026
{%- endmacro %}
