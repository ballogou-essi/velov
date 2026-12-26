select station_id, ts_utc
from {{ ref('mart_stations_tension') }}
group by all
having count(*) > 1
