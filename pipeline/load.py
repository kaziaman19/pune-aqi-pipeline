"""Load every raw file into DuckDB, replacing the raw tables each run."""
import logging

import duckdb

from .config import DB_PATH, LIVE, OPENAQ, RAW, WEATHER

log = logging.getLogger(__name__)


def load(db_path=DB_PATH) -> None:
    tables = {
        "aqi_bulletins": f"read_csv('{(RAW / 'aqi_bulletins.csv').as_posix()}', header=true)",
        "station_readings": f"read_parquet('{LIVE.as_posix()}/*.parquet')",
        "openaq_hourly": f"read_parquet('{OPENAQ.as_posix()}/*.parquet')",
        "weather_daily": f"read_parquet('{WEATHER.as_posix()}/*.parquet')",
    }
    with duckdb.connect(str(db_path)) as con:
        con.execute("create schema if not exists raw")
        for name, reader in tables.items():
            con.execute(f"create or replace table raw.{name} as select * from {reader}")
            n = con.execute(f"select count(*) from raw.{name}").fetchone()[0]
            if n == 0:
                raise ValueError(f"raw.{name} loaded no rows")
            log.info("loaded raw.%s: %s rows", name, f"{n:,}")
