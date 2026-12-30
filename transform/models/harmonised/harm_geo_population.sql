-- Population per area (PLT-02), from the committed seed that pi_platform.geo.population builds.
select
    area_type,
    area_code,
    nullif(vintage, '') as vintage,
    year,
    population,
    method,
    string_split(source_ids, '|') as _source_ids,
    cast([] as varchar[]) as _raw_paths,
    {{ transform_run_id() }} as _transform_run_id
from {{ ref('geo_population') }}
