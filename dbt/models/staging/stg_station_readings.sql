select
    station,
    -- The live feed's "Aurangabad" in Maharashtra and Bihar are different cities.
    case when city = 'Aurangabad' then city || ' (' || state || ')' else city end as city,
    state,
    latitude,
    longitude,
    observed_at,
    fetched_at,
    pollutant,
    sub_index
from {{ source('raw', 'station_readings') }}
where sub_index is not null
