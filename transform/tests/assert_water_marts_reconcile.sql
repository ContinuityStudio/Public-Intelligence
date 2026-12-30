-- No report is lost: mart totals equal the matching rows in the harmonised table.
with r as (select * from {{ ref('harm_service_request') }}),
totals as (
    select 'm_water_fault_reports' as mart,
        (select count(*) from r where complaint_type in (select complaint_type from {{ ref('c3_water_measure_group') }})) as expected,
        (select sum(reports) from {{ ref('m_water_fault_reports') }}) as actual
    union all
    select 'm_sanitation_fault_reports',
        (select count(*) from r where complaint_type in (select complaint_type from {{ ref('c3_sanitation_measure_group') }})),
        (select coalesce(sum(reports), 0) from {{ ref('m_sanitation_fault_reports') }})
    union all
    select 'm_time_to_complete',
        (select count(*) from r where complaint_type in (select complaint_type from {{ ref('c3_water_measure_group') }})),
        (select sum(reports) from {{ ref('m_time_to_complete') }})
    union all
    select 'm_reporting_intensity',
        (select count(*) from r where complaint_type is not null and not exists (
            select 1 from {{ ref('c3_infrastructure_prefix') }} p
            where starts_with(lower(r.complaint_type), lower(p.prefix)))),
        (select sum(reports) from {{ ref('m_reporting_intensity') }})
)
select * from totals where actual is distinct from expected
