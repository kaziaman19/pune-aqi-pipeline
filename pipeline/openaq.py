"""Hourly PM2.5 and PM10 at CPCB stations from OpenAQ's public archive (no key needed)."""
import gzip
import io
import logging
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta

import pandas as pd

from .config import IST, OPENAQ, OPENAQ_URL, SEEDS, session

log = logging.getLogger(__name__)
START = date(2025, 2, 1)
REFRESH_DAYS = 10  # late files can arrive for recent days
COLUMNS = ["location_id", "hour_ist", "parameter", "value", "readings"]


def to_hourly(raw: pd.DataFrame) -> pd.DataFrame:
    """Average sub-hourly readings to the hour, dropping impossible values."""
    df = raw[raw["parameter"].isin(["pm25", "pm10"])].copy()
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    df = df[(df["value"] > 0) & (df["value"] < 2000)]
    ts = pd.to_datetime(df["datetime"], utc=True).dt.tz_convert(IST).dt.tz_localize(None)
    # A reading stamped 16:00 closes the hour 15:00-16:00, so label hours by their end.
    df["hour_ist"] = ts.dt.ceil("h")
    out = df.groupby(["location_id", "hour_ist", "parameter"])["value"].agg(["mean", "size"]).reset_index()
    out.columns = COLUMNS
    out["value"] = out["value"].round(2)
    return out


def _list_keys(s, location_id: int, month: date) -> list[str]:
    prefix = f"records/csv.gz/locationid={location_id}/year={month:%Y}/month={month:%m}/"
    r = s.get(OPENAQ_URL, params={"list-type": 2, "prefix": prefix}, timeout=60)
    r.raise_for_status()
    return re.findall(r"<Key>(.*?)</Key>", r.text)


def _read(s, key: str) -> pd.DataFrame:
    r = s.get(f"{OPENAQ_URL}/{key}", timeout=60)
    r.raise_for_status()
    return pd.read_csv(io.BytesIO(gzip.decompress(r.content)), usecols=["location_id", "datetime", "parameter", "value"])


def fetch() -> None:
    OPENAQ.mkdir(parents=True, exist_ok=True)
    stations = pd.read_csv(SEEDS / "stations.csv")["location_id"].tolist()
    today = datetime.now(IST).date()
    refresh_from = (today - timedelta(days=REFRESH_DAYS)).replace(day=1)
    s = session()
    for period in pd.period_range(START, today, freq="M"):
        month = period.start_time.date()
        path = OPENAQ / f"{period}.parquet"
        if path.exists() and month < refresh_from:
            continue
        with ThreadPoolExecutor(24) as pool:
            keys = [k for ks in pool.map(lambda i: _list_keys(s, i, month), stations) for k in ks]
            frames = list(pool.map(lambda k: _read(s, k), keys))
        if not frames:
            log.warning("openaq: nothing yet for %s", period)
            continue
        hourly = to_hourly(pd.concat(frames, ignore_index=True))
        hourly.to_parquet(path, index=False)
        log.info("openaq: %s, %d files, %d hourly rows", period, len(keys), len(hourly))
