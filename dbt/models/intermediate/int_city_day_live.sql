-- Daily AQI from live snapshots, using the reading closest to 4 pm (the bulletin cut-off).
with nearest as (
    select
        city, station, sub_index, cast(observed_at as date) as date
    from {{ ref('stg_station_readings') }}
    where pollutant = 'AQI'
    qualify row_number() over (
        partition by city, station, cast(observed_at as date)
        order by abs(date_diff('minute', observed_at, cast(observed_at as date) + interval 16 hour))
    ) = 1
)
select city, date, cast(round(avg(sub_index)) as integer) as aqi, count(*) as stations
from nearest
group by city, date
