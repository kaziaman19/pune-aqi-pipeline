select
    cast(date as date)        as date,
    city,
    temperature_2m_mean       as temperature_c,
    relative_humidity_2m_mean as humidity_pct,
    precipitation_sum         as rain_mm,
    wind_speed_10m_mean       as wind_kmh
from {{ source('raw', 'weather_daily') }}
where temperature_2m_mean is not null
