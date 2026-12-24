-- Gazetteer places (01 §5.6): the geography keys that typed place names resolve to.
-- v0: the municipality and the 2026 wards. Suburbs join once SEED-04 names the source.
-- Aliases are not here: they live in the reviewed file gazetteer/aliases.yaml and are
-- loaded by `pi gazetteer build`.
-- Only the current (latest) ward vintage: once 2021 wards are loaded as a second
-- vintage, 'ward 10' must still resolve to one place, not one per vintage.
with ward_boundaries as (
    select * from {{ ref('harm_geo_boundary') }}
    where boundary_set = 'cct_ward'
),
wards as (
    select * from ward_boundaries
    where vintage = (select max(vintage) from ward_boundaries)
)
select
    'cct:municipality:cape_town' as place_id,
    'municipality' as place_type,
    'City of Cape Town' as canonical_name,
    cast(null as varchar) as boundary_set,
    cast(null as varchar) as vintage,
    'CPT' as unit_id,                       -- Municipal Demarcation Board code
    cast([] as varchar[]) as parent_ids,    -- the root of every parent chain
    ['curated:gazetteer'] as source_ids,
    {{ transform_run_id() }} as _transform_run_id
union all
select
    'cct:ward:' || vintage || ':' || area_code as place_id,
    'ward' as place_type,
    area_name as canonical_name,
    boundary_set,
    vintage,
    area_code as unit_id,
    ['cct:municipality:cape_town'] as parent_ids,
    _source_ids as source_ids,
    {{ transform_run_id() }} as _transform_run_id
from wards
