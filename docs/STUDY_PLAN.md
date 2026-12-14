# Analysis plan: did Diwali change air quality in Pune?

Written after checking **data coverage only** and before computing any effect.

**Question.** How much does Diwali change Pune's daily AQI, over and above what the
season and weather would have produced anyway?

| Choice | Decision |
|---|---|
| Outcome | `ln(AQI)` from CPCB's daily city bulletin, so effects read as % changes |
| Event day 0 | Lakshmi Puja date (`dbt/seeds/diwali_dates.csv`) |
| Treated window | Event days 0 to +3. A bulletin averages the 24 h up to 4 pm, so fireworks on the evening of day 0 first appear on day +1 |
| Baseline | Event days -14 to -4. Days -3 to -1 are dropped because festivities begin at Dhanteras |
| Treated unit | Pune |
| Comparison | Mean of available Kerala cities, where Diwali fireworks are traditionally far more muted |
| Inclusion rule | A city-year needs at least 5 of 11 baseline days and 2 of 4 window days |
| Primary estimate | Mean over years of (Pune window - Pune baseline) - (Kerala window - Kerala baseline) |
| Primary test | Exact two-sided sign-flip test over years, alpha = 0.05; a t interval gives the range |

One observation per year is deliberate. Days within one Diwali are correlated, so treating
them as independent would overstate the certainty.

**Robustness checks, reported whatever they show**

1. Pune alone, no comparison group
2. Weather-adjusted (wind, rain, temperature, humidity)
3. Nine Maharashtra cities against Kerala
4. Alternative windows: +1 to +2, and 0 to +5
5. Placebo dates: the same calculation on fake festivals at other dates in the season
6. Pre-trend: event-study coefficients before day -3 should sit near zero
7. Leaving out one year at a time

**Out-of-sample check: Diwali 2026**

The bulletin history ends on 2025-12-31. For 2026, city AQI is estimated from hourly
PM2.5 and PM10 at CPCB stations (via OpenAQ), using CPCB's published breakpoints. Because
that is a different measurement, 2026 is kept **out of the primary estimate** and reported
separately as a check on whether the effect repeats. Agreement between the two measures is
checked on their 2025 overlap.

## Changes after writing the plan

- **2026 check, before any effect was computed.** On the 2025 overlap the station estimate
  correlates 0.81 with Pune's bulletin, under the 0.85 bar set beforehand, and reads about
  30% low because OpenAQ carries only 2-3 of Pune's monitors. Estimates are now scaled per
  city, which does not affect the study because it compares logs within a city. The 2026
  result should be read as weaker evidence than the other years.
- **Added after seeing the results**, so treat as explanation and not as tests: placebo dates
  for the Pune-only estimate, and the hour-by-hour view of Diwali night.
