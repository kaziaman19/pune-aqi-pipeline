select
    d.city,
    d.date,
    d.aqi,
    c.category,
    c.sort_order as category_order,
    d.prominent_pollutant,
    d.stations,
    d.source,
    round(avg(d.aqi) over (
        partition by d.city order by d.date
        range between interval 29 day preceding and current row
    ), 1) as aqi_30d_avg
from {{ ref('int_city_day') }} d
join {{ ref('cities') }} using (city)
left join {{ ref('aqi_categories') }} c on d.aqi between c.aqi_min and c.aqi_max
