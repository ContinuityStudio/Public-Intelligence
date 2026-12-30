-- Which 2026 wards a suburb lies in, and how much of its area is in each. Suburbs and wards do not
-- nest, so a suburb can have several rows. Slivers below 1% of the suburb are left out: they come
-- from boundaries that were drawn separately.
with suburb as (
    select suburb_key, st_makevalid(st_geomfromgeojson(geometry_geojson)) as geom, _raw_path
    from {{ source('staged', 'cct_official_suburbs') }}
    where release = (select max(release) from {{ source('staged', 'cct_official_suburbs') }})
),
ward as (
    select area_code, vintage, st_makevalid(geom) as geom, _raw_paths
    from {{ ref('harm_geo_boundary') }}
    where boundary_set = 'cct_ward'
      and vintage = (select max(vintage) from {{ ref('harm_geo_boundary') }} where boundary_set = 'cct_ward')
),
overlap as (
    select
        cast(s.suburb_key as varchar) as suburb_key,
        w.area_code as ward_code,
        w.vintage as ward_vintage,
        -- A suburb wholly inside a ward can come out as 1.0000000000000013.
        least(1.0, st_area(st_intersection(s.geom, w.geom)) / st_area(s.geom)) as area_share,
        list_distinct([s._raw_path] || w._raw_paths) as _raw_paths
    from suburb s join ward w on st_intersects(s.geom, w.geom)
)
select
    *,
    ['cct_official_suburbs', 'cct_wards_2026'] as _source_ids,
    {{ transform_run_id() }} as _transform_run_id
from overlap
where area_share >= 0.01
