with days as (
    select cast(unnest(generate_series(
        (select min(date) from {{ ref('mart_city_day') }}),
        (select max(date) from {{ ref('mart_city_day') }}),
        interval 1 day)) as date) as date
)
select
    d.date,
    year(d.date)              as year,
    month(d.date)             as month_number,
    strftime(d.date, '%b')    as month_name,
    dayofyear(d.date)         as day_of_year,
    case
        when month(d.date) in (12, 1, 2)   then 'Winter'
        when month(d.date) in (3, 4, 5)    then 'Summer'
        when month(d.date) in (6, 7, 8, 9) then 'Monsoon'
        else 'Post-monsoon'
    end                       as season,
    date_diff('day', f.diwali_date, d.date)                  as days_from_diwali,
    coalesce(date_diff('day', f.diwali_date, d.date) between 0 and 3, false) as is_diwali_window
from days d
left join {{ ref('diwali_dates') }} f on f.year = year(d.date)
