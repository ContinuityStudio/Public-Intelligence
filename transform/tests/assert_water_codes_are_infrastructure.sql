-- A water or sanitation fault code must never count towards reporting intensity as well, and never as both.
with codes as (
    select complaint_type from {{ ref('c3_water_measure_group') }}
    union all
    select complaint_type from {{ ref('c3_sanitation_measure_group') }}
)
select g.complaint_type
from codes g
where not exists (
    select 1 from {{ ref('c3_infrastructure_prefix') }} p
    where starts_with(lower(g.complaint_type), lower(p.prefix))
)
union all
select complaint_type from codes group by complaint_type having count(*) > 1
