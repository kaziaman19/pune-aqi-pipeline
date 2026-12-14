-- A partial download would look like a national improvement. Expect 300+ stations.
select count(*) as stations
from {{ ref('mart_station_latest') }}
having count(*) < 300
