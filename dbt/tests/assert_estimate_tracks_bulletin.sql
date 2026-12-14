-- Does the station-based estimate agree with the official bulletin where both exist?
-- The bar is a correlation of 0.85 over 200+ days. Pune sits near 0.81, because OpenAQ has
-- only 2-3 of its 8 or so monitors, so this warns on every run by design. One city below
-- the bar warns; a correlation under 0.70 counts as 100 failures and stops the build.
{{ config(severity='error', warn_if='>0', error_if='>=100', fail_calc='coalesce(sum(weight), 0)') }}
select
    city,
    round(corr(e.aqi, b.aqi), 3) as correlation,
    count(*) as days,
    case when corr(e.aqi, b.aqi) < 0.70 or count(*) < 200 then 100 else 1 end as weight
from {{ ref('int_city_day_openaq') }} e
join {{ ref('stg_bulletins') }} b using (city, date)
where city in ('Pune', 'Thiruvananthapuram', 'Thrissur') -- the cities behind the 2026 check
group by city
having corr(e.aqi, b.aqi) < 0.85 or count(*) < 200
