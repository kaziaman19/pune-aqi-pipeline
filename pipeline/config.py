"""Paths, source URLs and one shared HTTP session."""
from pathlib import Path
from zoneinfo import ZoneInfo

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RAW = DATA / "raw"
LIVE = DATA / "live"
OPENAQ = DATA / "openaq"
WEATHER = DATA / "weather"
EXPORTS = ROOT / "exports"
SEEDS = ROOT / "dbt" / "seeds"
DB_PATH = ROOT / "warehouse.duckdb"
IST = ZoneInfo("Asia/Kolkata")

BULLETINS_URL = (
    "https://raw.githubusercontent.com/urbanemissionsinfo/AQI_bulletins/main/"
    "data/Processed/AllIndiaBulletinsMaster2025_openrefined.csv"
)
LIVE_URL = "https://airquality.cpcb.gov.in/caaqms/rss_feed"
OPENAQ_URL = "https://openaq-data-archive.s3.amazonaws.com"
WEATHER_URL = "https://archive-api.open-meteo.com/v1/archive"


def session() -> requests.Session:
    """Session that retries transient failures with backoff."""
    s = requests.Session()
    retry = Retry(total=4, backoff_factor=1.5, status_forcelist=(429, 500, 502, 503, 504))
    s.mount("https://", HTTPAdapter(max_retries=retry, pool_maxsize=32))
    s.headers["User-Agent"] = "aqi-pipeline/1.0"
    return s
