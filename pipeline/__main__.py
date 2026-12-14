"""Run the pipeline: python -m pipeline [all|fetch|build|study]"""
import argparse
import json
import logging
import os
import subprocess
import sys

import duckdb

from . import bulletins, live, load, openaq, weather
from .config import DB_PATH, EXPORTS, ROOT

log = logging.getLogger("pipeline")
EXPORT_TABLES = [
    "marts.mart_city_day", "marts.mart_station_latest", "marts.dim_city", "marts.dim_date",
    "analysis.study_robustness", "analysis.study_yearly", "analysis.study_event", "analysis.study_placebo",
    "analysis.study_night",
]


def fetch() -> None:
    """Pull every source. One failing source must not stop the others from refreshing."""
    failed = []
    for step in (bulletins, live, openaq, weather):
        try:
            step.fetch()
        except Exception:
            name = step.__name__.split(".")[-1]
            log.exception("%s failed; continuing with data already on disk", name)
            failed.append(name)
    if failed:
        log.warning("sources not refreshed this run: %s", ", ".join(failed))


def dbt(*args: str) -> None:
    env = {**os.environ, "AQI_DB_PATH": DB_PATH.as_posix(), "PYTHONUTF8": "1"}
    folder = str(ROOT / "dbt")
    code = "import sys; from dbt.cli.main import cli; sys.exit(cli())"
    subprocess.run(
        [sys.executable, "-c", code, *args, "--project-dir", folder, "--profiles-dir", folder],
        check=True, env=env, cwd=folder,
    )


def build() -> None:
    load.load()
    dbt("source", "freshness")
    dbt("build", "--full-refresh")  # seeds, models and tests; any failed test stops the run


def study() -> None:
    from analysis import diwali_study, figures

    with duckdb.connect(str(DB_PATH)) as con:
        result = diwali_study.run(con)
        EXPORTS.mkdir(exist_ok=True)
        (EXPORTS / "study_result.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        for table in EXPORT_TABLES:
            path = EXPORTS / f"{table.split('.')[1]}.csv"
            con.execute(f"copy (select * from {table} order by all) to '{path.as_posix()}' (header, delimiter ',')")
        figures.draw(con, result)
    log.info("exports written to %s", EXPORTS)


def main() -> None:
    parser = argparse.ArgumentParser(prog="pipeline", description=__doc__)
    parser.add_argument("step", nargs="?", default="all", choices=["all", "fetch", "build", "study"])
    step = parser.parse_args().step
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    logging.getLogger("matplotlib").setLevel(logging.WARNING)
    if step in ("all", "fetch"):
        fetch()
    if step in ("all", "build"):
        build()
    if step in ("all", "study"):
        study()


if __name__ == "__main__":
    main()
