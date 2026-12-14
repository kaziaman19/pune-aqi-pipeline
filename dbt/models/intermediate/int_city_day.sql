-- One AQI per city and day. Best source wins: official bulletin, then the full 24-hour
-- station estimate, then a live snapshot (which covers the archive's few-day lag).
with calibration as (
    -- OpenAQ carries only some of a city's monitors, so its level can be off (about 30% low
    -- in Pune). Scale by the ratio on days both exist; without this, switching source would
    -- look like cleaner air.
    select e.city, sum(b.aqi) / sum(e.aqi) as factor
    from {{ ref('int_city_day_openaq') }} e
    join {{ ref('stg_bulletins') }} b using (city, date)
    group by e.city
    having count(*) >= 100
),
unioned as (
    select city, date, aqi, prominent_pollutant, stations, 'CPCB bulletin' as source, 1 as priority
    from {{ ref('stg_bulletins') }}
    union all
    select
        e.city, e.date,
        cast(least(500, greatest(1, round(e.aqi * coalesce(c.factor, 1)))) as integer),
        e.prominent_pollutant, e.stations, 'Station estimate', 2
    from {{ ref('int_city_day_openaq') }} e
    left join calibration c using (city)
    union all
    select city, date, aqi, null, stations, 'Live snapshot', 3
    from {{ ref('int_city_day_live') }}
    where aqi > 0
)
select city, date, aqi, prominent_pollutant, stations, source
from unioned
qualify row_number() over (partition by city, date order by priority) = 1
