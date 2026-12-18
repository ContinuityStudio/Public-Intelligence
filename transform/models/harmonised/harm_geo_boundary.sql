-- Boundary registry: one row per area per boundary set and vintage.
-- Phase 0: Cape Town wards, 2026 delimitation. 2021 wards (MDB) to be added as a second vintage.
with latest as (
    select max(release) as release from {{ source('staged', 'cct_wards_2026') }}
),
src as (
    select s.*
    from {{ source('staged', 'cct_wards_2026') }} s
    join latest using (release)
)
select
    'cct_ward' as boundary_set,
    cast(ward_year as varchar) as vintage,
    lpad(ward_name, 3, '0') as area_code,
    'Ward ' || cast(cast(ward_name as integer) as varchar) as area_name,
    st_geomfromgeojson(geometry_geojson) as geom,
    ['cct_wards_2026'] as _source_ids,
    [_raw_path] as _raw_paths,
    {{ transform_run_id() }} as _transform_run_id
from src
