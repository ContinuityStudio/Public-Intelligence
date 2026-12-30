-- Records left after each cleaning step, citywide per month (PLT-29). Counted here, never typed in.
with received as (
    select cast(date_trunc('month', cast(created_on as date)) as date) as month, count(*) as received
    from {{ source('staged', 'cct_service_requests') }}
    where created_on is not null
    group by 1
),
requests as (
    select cast(created_month as date) as month, count(*) as distinct_requests,
           {{ union_lists('_source_ids') }} as _source_ids, {{ union_lists('_raw_paths') }} as _raw_paths
    from {{ ref('harm_service_request') }}
    group by 1
),
faults as (
    select month, count(*) as water_faults, count(*) filter (ward_2026 <> 'unknown') as with_known_ward
    from {{ ref('int_water_fault_report') }}
    group by 1
)
select
    q.month,
    r.received,
    q.distinct_requests,
    coalesce(f.water_faults, 0) as water_faults,
    coalesce(f.with_known_ward, 0) as with_known_ward,
    {{ is_provisional('q.month') }} as is_provisional,
    q._source_ids,
    q._raw_paths
from requests q
join received r using (month)
left join faults f using (month)
