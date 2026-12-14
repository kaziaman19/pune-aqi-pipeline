# Pune air quality: a daily pipeline and a causal study of Diwali

[![Daily pipeline](https://github.com/kaziaman19/pune-aqi-pipeline/actions/workflows/daily.yml/badge.svg)](https://github.com/kaziaman19/pune-aqi-pipeline/actions/workflows/daily.yml)

This project pulls official air quality data every day, models and tests it with dbt on DuckDB,
feeds a Power BI dashboard, and answers one question with statistics:
**does Diwali make Pune's air worse?**

![Dashboard overview](docs/figures/dashboard_overview.jpg)

## The answer

**Not detectably, on daily AQI.** Compared with Kerala cities, where fireworks are more muted,
Pune's AQI in the four-day Diwali window was 4% higher, with a 95% interval from -17% to +31%
(exact p = 0.72, 8 festivals from 2017 to 2025). That range is wide, so this does not show that
Diwali has no effect. It shows that daily city averages cannot separate one from normal variation.

**A simple before-and-after comparison gets this wrong.** Pune alone rises 27% (p = 0.008), which
looks conclusive. Yet fake festival dates in the same season give rises of up to 28%, because
October and November air worsens as winter arrives.

| Check | Effect | 95% interval | p |
|---|---|---|---|
| **Pune vs Kerala (primary)** | **+4%** | **-17% to +31%** | **0.72** |
| Pune alone, no comparison | +27% | +9% to +48% | 0.008 |
| Weather-adjusted | +8% | -20% to +46% | 0.58 |
| Nine Maharashtra cities vs Kerala | +13% | -8% to +40% | 0.20 |
| Window +1 to +2 days | +18% | -16% to +65% | 0.33 |
| Window 0 to +5 days | +4% | -16% to +29% | 0.69 |

![Diwali study page](docs/figures/dashboard_study.jpg)

![Event study](docs/figures/event_study.png)

**The night itself is another matter.** On Diwali night 2026, median PM2.5 across Pune's available
stations peaked at 630 µg/m³, against about 66 at that hour on the nights before. In 2025 the peak was
91 against 41. Daily averages dilute a spike that lasts hours.

![Diwali night](docs/figures/diwali_night.png)

### What to be careful about

- **Few festivals.** Eight years give low power. Only a large effect would have been detected.
- **The comparison is imperfect.** Kerala has its own weather and some fireworks, and its AQI moved
  sharply in some years. Pune also ran above its baseline a week *before* Diwali, so the two
  were not moving perfectly in step.
- **2026 is kept separate.** It shows +226%, but it comes from 2-3 of Pune's monitors, and pollution
  was already climbing two days earlier in Pune, Nashik and Nagpur.
- The method was written down before any effect was computed. The plan, and everything changed
  afterwards, is in [docs/STUDY_PLAN.md](docs/STUDY_PLAN.md).

## How it works

```mermaid
flowchart LR
  A[CPCB live feed<br>550+ stations] --> R
  B[CPCB daily bulletins<br>2015-2025] --> R
  C[OpenAQ archive<br>hourly PM2.5, PM10] --> R
  D[Open-Meteo<br>weather] --> R
  R[(DuckDB<br>raw)] --> S[dbt<br>staging, marts, tests]
  S --> P[Power BI]
  S --> T[Causal study]
  T --> P
```

| Folder | What it does |
|---|---|
| `pipeline/` | Downloads each source and loads DuckDB |
| `dbt/` | Models, 32 data tests and 3 unit tests |
| `analysis/` | The Diwali study and its charts |
| `powerbi/` | The dashboard, as a Power BI project |
| `exports/` | Clean CSVs the dashboard reads |
| `.github/workflows/` | Cloud run, daily at about 4:15 pm IST |

**Cloud and local runs.** CPCB's live server does not answer GitHub's cloud, so the daily cloud run
refreshes station readings (about four days behind), weather, tests and the study. The "Live now"
page updates when someone runs the pipeline from a computer in India and publishes it.

The tests earned their place. One compares the station-based AQI with the official bulletin, and it
failed on the first build: Pune's estimate read about 30% low, because OpenAQ carries only some of
the city's monitors. Left alone, 2026 would have looked like a sudden clean-up. Estimates are now
scaled per city, and the test still warns about Pune on every run.

## Run it

**Windows:** double-click one of these. The first run installs what it needs and takes a few
minutes. You need [Python](https://www.python.org/downloads/) first.

- `Run and Publish.bat` refreshes everything, live feed included, and pushes it to GitHub, where the
  dashboard reads it. This needs write access to the repository.
- `Run Pipeline.bat` does the same without publishing.

**Mac or Linux** (Python 3.10 to 3.13):

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m pipeline        # or: fetch, build, study
pytest
```

**Dashboard:** open `powerbi/PuneAQI.pbip` in Power BI Desktop and press **Refresh**. A new copy opens
empty and may need **Refresh now** twice. It reads the
daily results from this repository. To use your own local run, go to *Transform data > Edit
parameters* and set `DataFolder` to your `exports\` folder, ending in a backslash.

## Data sources

- [CPCB](https://cpcb.gov.in) live station feed
- CPCB daily bulletins, compiled by [UrbanEmissions.info](https://github.com/urbanemissionsinfo/AQI_bulletins)
- [OpenAQ](https://openaq.org) public archive of CPCB stations
- [Open-Meteo](https://open-meteo.com) historical weather (CC BY 4.0)

Daily AQI uses the bulletin where it exists, then the station estimate, then the live feed.
The `source` column in `mart_city_day` says which.
