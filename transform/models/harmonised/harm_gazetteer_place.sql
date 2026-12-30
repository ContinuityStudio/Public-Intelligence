-- Gazetteer places (01 §5.6): the geography keys that typed place names resolve to.
-- The municipality, the 2026 wards and the City's official suburbs (SEED-04).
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
union all
select
    'cct:suburb:' || s.suburb_key as place_id,
    'suburb' as place_type,
    -- 'FISH HOEK' -> 'Fish Hoek'. The source has some double spaces.
    list_aggregate(
        list_transform(
            string_split_regex(trim(lower(s.suburb_name)), '\s+'), lambda w: case when w = 'cbd' then 'CBD' else upper(w[1]) || w[2:] end
        ), 'string_agg', ' '
    ) as canonical_name,
    'cct_official_suburb' as boundary_set,
    cast(null as varchar) as vintage,
    cast(s.suburb_key as varchar) as unit_id,
    -- Wards first, largest share first. The municipality is always a parent.
    coalesce(w.wards, []) || ['cct:municipality:cape_town'] as parent_ids,
    ['cct_official_suburbs', 'cct_wards_2026'] as source_ids,
    {{ transform_run_id() }} as _transform_run_id
from {{ source('staged', 'cct_official_suburbs') }} s
left join (
    select suburb_key, list('cct:ward:' || ward_vintage || ':' || ward_code order by area_share desc, ward_code) as wards
    from {{ ref('harm_suburb_ward') }}
    group by suburb_key
) w on w.suburb_key = cast(s.suburb_key as varchar)
where s.release = (select max(release) from {{ source('staged', 'cct_official_suburbs') }})
