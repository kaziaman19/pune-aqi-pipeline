"""Live CPCB feed: the current 24-hour AQI at every monitoring station in India.

CPCB's server does not answer requests from GitHub's cloud, so this source refreshes only
when the pipeline runs on a computer in India.
"""
import logging
from datetime import datetime

import pandas as pd
from defusedxml import ElementTree

from .config import IST, LIVE, LIVE_URL, session

log = logging.getLogger(__name__)
KEY = ["station", "observed_at", "pollutant"]


def _number(text):
    try:
        return float(text)
    except (TypeError, ValueError):
        return None  # the feed writes "NA" for missing readings


def parse(xml: bytes, fetched_at: datetime) -> pd.DataFrame:
    """Flatten the feed to one row per station, hour and pollutant (plus overall AQI)."""
    rows = []
    for state in ElementTree.fromstring(xml).iter("State"):
        for city in state.iter("City"):
            for st in city.iter("Station"):
                base = {
                    "state": state.get("id"),
                    "city": city.get("id"),
                    "station": st.get("id"),
                    "latitude": _number(st.get("latitude")),
                    "longitude": _number(st.get("longitude")),
                    "observed_at": datetime.strptime(st.get("lastupdate"), "%d-%m-%Y %H:%M:%S"),
                    "fetched_at": fetched_at.replace(tzinfo=None, microsecond=0),
                }
                for p in st.iter("Pollutant_Index"):
                    rows.append({**base, "pollutant": p.get("id"), "sub_index": _number(p.get("Avg"))})
                overall = st.find("Air_Quality_Index")
                if overall is not None:
                    rows.append({**base, "pollutant": "AQI", "sub_index": _number(overall.get("Value"))})
    return pd.DataFrame(rows)


def fetch() -> None:
    r = session().get(LIVE_URL, timeout=(10, 60))
    r.raise_for_status()
    df = parse(r.content, datetime.now(IST))
    if df.empty:
        raise ValueError("Live feed returned no stations")
    df = df.dropna(subset=["sub_index"])

    # One file per month; re-running within the same hour adds nothing.
    LIVE.mkdir(parents=True, exist_ok=True)
    for month, part in df.groupby(df["observed_at"].dt.strftime("%Y-%m")):
        path = LIVE / f"{month}.parquet"
        if path.exists():
            part = pd.concat([pd.read_parquet(path), part])
        part.drop_duplicates(KEY, keep="first").sort_values(KEY).to_parquet(path, index=False)
    log.info("live: %d stations, latest reading %s", df["station"].nunique(), df["observed_at"].max())
