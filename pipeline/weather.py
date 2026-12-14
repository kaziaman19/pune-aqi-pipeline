"""Daily weather (ERA5 via Open-Meteo), used to adjust the Diwali estimate."""
import logging
import time
from datetime import date, datetime, timedelta

import pandas as pd

from .config import IST, SEEDS, WEATHER, WEATHER_URL, session

log = logging.getLogger(__name__)
FIRST_YEAR = 2015
VARIABLES = [
    "temperature_2m_mean",
    "relative_humidity_2m_mean",
    "precipitation_sum",
    "wind_speed_10m_mean",
]


def fetch() -> None:
    """One file per year. Past years are final; the current one is refreshed."""
    WEATHER.mkdir(parents=True, exist_ok=True)
    cities = pd.read_csv(SEEDS / "cities.csv").query("study_role != 'dashboard_only'")
    last = datetime.now(IST).date() - timedelta(days=2)
    s = session()
    for year in range(FIRST_YEAR, last.year + 1):
        path = WEATHER / f"{year}.parquet"
        end = min(date(year, 12, 31), last)
        if path.exists() and pd.read_parquet(path, columns=["date"])["date"].max() >= end:
            continue
        r = s.get(
            WEATHER_URL,
            params={
                "latitude": ",".join(map(str, cities["latitude"])),
                "longitude": ",".join(map(str, cities["longitude"])),
                "start_date": date(year, 1, 1).isoformat(),
                "end_date": end.isoformat(),
                "daily": ",".join(VARIABLES),
                "timezone": "Asia/Kolkata",
            },
            timeout=180,
        )
        r.raise_for_status()
        frames = []
        for city, block in zip(cities["city"], r.json(), strict=True):
            f = pd.DataFrame(block["daily"]).rename(columns={"time": "date"})
            f.insert(0, "city", city)
            frames.append(f)
        df = pd.concat(frames, ignore_index=True)
        df["date"] = pd.to_datetime(df["date"]).dt.date
        df.to_parquet(path, index=False)
        log.info("weather: %d, %d rows", year, len(df))
        time.sleep(45)  # stay inside the free per-minute allowance
