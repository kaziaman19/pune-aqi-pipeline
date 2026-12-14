-- City-days near each Diwali, with weather: the input to the causal study.
select
    d.city,
    c.study_role,
    f.year,
    d.date,
    date_diff('day', f.diwali_date, d.date) as event_day,
    d.aqi,
    ln(d.aqi) as log_aqi,
    d.source,
    w.temperature_c, w.humidity_pct, w.rain_mm, w.wind_kmh
from {{ ref('int_city_day') }} d
join {{ ref('cities') }} c using (city)
join {{ ref('diwali_dates') }} f on f.year = year(d.date)
left join {{ ref('stg_weather') }} w on w.city = d.city and w.date = d.date
where c.study_role <> 'dashboard_only'
  and d.source <> 'Live snapshot'
  and date_diff('day', f.diwali_date, d.date) between -60 and 45
