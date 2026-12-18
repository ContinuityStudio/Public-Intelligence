-- One row per City of Cape Town service request (Notification).
-- Shared keys only: place, time, service. Product meaning (fault groups) belongs in domain marts.
with all_releases as (
    select * from {{ source('staged', 'cct_service_requests') }}
),
dedup as (
    -- Repeated IDs (within and across releases): keep the latest edit, then the latest fetch.
    select *
    from all_releases
    qualify row_number() over (
        partition by notification_id
        order by changed_on desc nulls last, release desc, _row_num desc
    ) = 1
),
wards as (
    select area_code, vintage, geom from {{ ref('harm_geo_boundary') }}
    where boundary_set = 'cct_ward' and vintage = '2026'
),
typed as (
    select
        d.*,
        case
            when ward_reported is null then null
            when not regexp_matches(ward_reported, '^\d{1,3}$') then null
            when cast(ward_reported as integer) = 0 then null
            else lpad(cast(cast(ward_reported as integer) as varchar), 3, '0')
        end as ward_reported_code,
        case when latitude is not null and longitude is not null
             then st_point(longitude, latitude) end as pt
    from dedup d
)
select
    t.notification_id,
    t.complaint_type,
    coalesce(sp.service, 'other') as service,
    cast(t.created_on as date) as created_date,
    date_trunc('month', cast(t.created_on as date)) as created_month,
    cast(t.completed_on as date) as completed_date,
    t.changed_on,
    case when t.completed_on is not null
         then date_diff('day', cast(t.created_on as date), cast(t.completed_on as date)) end
        as days_to_complete,
    t.ward_reported_code,
    -- Vintage of the reported ward is not stated by the source; resolved in Phase 1.
    'unknown' as ward_reported_vintage,
    w.area_code as ward_2026_from_point,
    case when t.pt is not null then h3_latlng_to_cell_string(t.latitude, t.longitude, 8) end as h3_r8,
    case
        when t.pt is not null then 'point'
        when t.ward_reported_code is not null then 'ward'
        else 'none'
    end as geo_precision,
    t.sub_council,
    ['cct_service_requests'] as _source_ids,
    [t._raw_path] as _raw_paths,
    t._staged_run_id,
    {{ transform_run_id() }} as _transform_run_id
from typed t
left join {{ ref('service_prefix') }} sp
    on upper(split_part(t.complaint_type, ':', 1)) = sp.prefix
left join wards w
    on t.pt is not null and st_contains(w.geom, t.pt)
