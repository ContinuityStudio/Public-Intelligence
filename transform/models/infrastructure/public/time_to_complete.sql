-- PUBLIC, EXPERIMENTAL: share of water fault reports recorded as closed within 1, 3 and 7 days (INF-07, INF-08).
-- The number of reports is not published here. With the counts per measure group it could give a
-- hidden count away. Shares are rounded for the same reason.
select
    ward_2026,
    month,
    round(completion_recorded_share, 2) as completion_recorded_share,
    {% for days in ['1_day', '3_days', '7_days'] -%}
    case when not {{ is_small('reports') }} then round(closed_within_{{ days }}_share, 2) end
        as closed_within_{{ days }}_share,
    {% endfor -%}
    {{ is_small('reports') }} as suppressed,
    null_reason,
    is_provisional,
    status,
    'low' as confidence,  -- experimental: the City has not explained the change in recorded completions
    _source_ids,
    _raw_paths,
    {{ transform_run_id() }} as _transform_run_id
from {{ ref('m_time_to_complete') }}
