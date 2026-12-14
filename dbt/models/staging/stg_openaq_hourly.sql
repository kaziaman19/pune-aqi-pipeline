select
    s.city,
    s.station_name,
    h.hour_ist,
    -- Bulletin day D covers 4 pm on D-1 to 4 pm on D.
    cast(h.hour_ist + interval 8 hour - interval 1 second as date) as bulletin_date,
    h.parameter,
    h.value
from {{ source('raw', 'openaq_hourly') }} h
join {{ ref('stations') }} s using (location_id)
