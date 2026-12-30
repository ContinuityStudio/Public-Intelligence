-- A water fault code must never count towards reporting intensity as well.
select g.complaint_type
from {{ ref('c3_water_measure_group') }} g
where not exists (
    select 1 from {{ ref('c3_infrastructure_prefix') }} p
    where starts_with(lower(g.complaint_type), lower(p.prefix))
)
