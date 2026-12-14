select
    cast(date as date)              as date,
    trim(city)                      as city,
    cast(aqi as integer)            as aqi,
    trim(aqi_category)              as category_reported,
    nullif(trim(prominent_pollutant), '') as prominent_pollutant,
    nullif(cast(no_stations as integer), 0) as stations
from {{ source('raw', 'aqi_bulletins') }}
where aqi is not null and aqi > 0
