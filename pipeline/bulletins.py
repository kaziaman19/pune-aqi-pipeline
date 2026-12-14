"""Historical CPCB daily AQI bulletins (2015-2025), parsed by UrbanEmissions."""
import logging

from .config import BULLETINS_URL, RAW, session

log = logging.getLogger(__name__)
PATH = RAW / "aqi_bulletins.csv"
HEADER = "date,city,no_stations,aqi_category,aqi,prominent_pollutant"


def fetch(force: bool = False) -> None:
    """The history is a fixed file, so download it once unless forced."""
    if PATH.exists() and not force:
        log.info("bulletins: using cached file")
        return
    body = session().get(BULLETINS_URL, timeout=180)
    body.raise_for_status()
    if not body.text.startswith(HEADER):
        raise ValueError("Bulletin file columns changed; refusing to load it")
    RAW.mkdir(parents=True, exist_ok=True)
    PATH.write_bytes(body.content)
    log.info("bulletins: downloaded %.1f MB", len(body.content) / 1e6)
