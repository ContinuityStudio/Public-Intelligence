-- Coverage guard: a point that falls outside every 2026 ward is a geo error, not silently dropped.
-- Warn rather than fail: a handful of points sit on the coastline or metro edge.
{{ config(severity='warn') }}
select notification_id, h3_r8
from {{ ref('harm_service_request') }}
where geo_precision = 'point' and ward_2026_from_point is null
