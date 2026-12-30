-- The 2026 wards that each H3 cell with reports touches (INF-17). A cell outside every ward has no row.
with cells as (
    select h3_r8, st_geomfromtext(h3_cell_to_boundary_wkt(h3_r8)) as geom
    from (select distinct h3_r8 from {{ ref('int_small_area_piece') }})
)
select
    c.h3_r8,
    string_agg(w.area_code, ',' order by w.area_code) as wards_2026,
    count(*) > 1 as crosses_ward_boundary
from cells c
join {{ ref('harm_geo_boundary') }} w
    on w.boundary_set = 'cct_ward' and w.vintage = '2026' and st_intersects(w.geom, c.geom)
group by c.h3_r8
