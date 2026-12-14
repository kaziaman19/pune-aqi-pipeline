-- City AQI estimated from station PM2.5 and PM10, following CPCB's method: a 24-hour mean
-- needs 16+ hours, a station's AQI is its worst sub-index, a city's is the station mean.
with station_day as (
    select
        city, station_name, bulletin_date as date,
        avg(value) filter (where parameter = 'pm25') as pm25,
        avg(value) filter (where parameter = 'pm10') as pm10,
        count(*) filter (where parameter = 'pm25')   as pm25_hours,
        count(*) filter (where parameter = 'pm10')   as pm10_hours
    from {{ ref('stg_openaq_hourly') }}
    group by all
),
valid as (
    select
        city, station_name, date,
        case when pm25_hours >= 16 then pm25 end as pm25,
        case when pm10_hours >= 16 then pm10 end as pm10
    from station_day
    where pm25_hours >= 16 or pm10_hours >= 16
),
scored as (
    select *,
        {{ aqi_sub_index('pm25', 'pm25') }} as si_pm25,
        {{ aqi_sub_index('pm10', 'pm10') }} as si_pm10
    from valid
)
select
    city,
    date,
    cast(round(avg(greatest(coalesce(si_pm25, 0), coalesce(si_pm10, 0)))) as integer) as aqi,
    case when avg(si_pm25) >= avg(si_pm10) or avg(si_pm10) is null then 'PM2.5' else 'PM10' end
        as prominent_pollutant,
    count(*)            as stations,
    round(avg(pm25), 1) as pm25,
    round(avg(pm10), 1) as pm10
from scored
group by city, date
