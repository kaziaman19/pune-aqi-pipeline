-- Current AQI per station, from the most recent feed only.
with latest as (
    select * from {{ ref('stg_station_readings') }}
    where fetched_at = (select max(fetched_at) from {{ ref('stg_station_readings') }})
),
overall as (select * from latest where pollutant = 'AQI'),
worst as (
    select station, pollutant from latest where pollutant <> 'AQI'
    qualify row_number() over (partition by station order by sub_index desc, pollutant) = 1
)
select
    o.station, o.city, o.state, o.latitude, o.longitude, o.observed_at,
    cast(o.sub_index as integer) as aqi,
    c.category,
    w.pollutant as prominent_pollutant
from overall o
left join worst w using (station)
left join {{ ref('aqi_categories') }} c on round(o.sub_index) between c.aqi_min and c.aqi_max
