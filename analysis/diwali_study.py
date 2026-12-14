"""Causal study: did Diwali change Pune's AQI? Follows docs/STUDY_PLAN.md."""
import itertools
import json
import logging

import duckdb
import numpy as np
import pandas as pd
from scipy import stats

log = logging.getLogger(__name__)

BASELINE = (-14, -4)
WINDOW = (0, 3)
MIN_BASELINE_DAYS = 5
MIN_WINDOW_DAYS = 2
HOLDOUT_YEAR = 2026  # measured differently, so reported separately
WEATHER = ["temperature_c", "humidity_pct", "rain_log", "wind_kmh"]


def pct(log_effect: float) -> float:
    return float((np.exp(log_effect) - 1) * 100)


def city_changes(df, window=WINDOW, shift=0, outcome="log_aqi"):
    """Window mean minus baseline mean for each city-year that passes the coverage rule.

    `shift` moves the whole design by that many days, for placebo festivals.
    """
    day = df["event_day"] - shift
    keys = ["city", "study_role", "year"]
    base = df[day.between(*BASELINE)].groupby(keys)[outcome].agg(mean_base="mean", size_base="size")
    win = df[day.between(*window)].groupby(keys)[outcome].agg(mean_win="mean", size_win="size")
    m = base.join(win, how="inner")
    m = m[(m["size_base"] >= MIN_BASELINE_DAYS) & (m["size_win"] >= MIN_WINDOW_DAYS)]
    return (m["mean_win"] - m["mean_base"]).rename("change").reset_index()


def yearly_did(df, treated=("treated",), compare=True, **kwargs) -> pd.Series:
    """One difference-in-differences value per year."""
    c = city_changes(df, **kwargs)
    t = c[c["study_role"].isin(treated)].groupby("year")["change"].mean()
    if not compare:
        return t
    return (t - c[c["study_role"] == "comparison"].groupby("year")["change"].mean()).dropna()


def sign_flip_p(x) -> float:
    """Exact two-sided p-value: how often do random signs give a mean this large?"""
    x = np.asarray(x, dtype=float)
    signs = np.array(list(itertools.product([1, -1], repeat=len(x))))
    return float(np.mean(np.abs(signs @ x) >= abs(x.sum()) - 1e-12))


def summarise(x: pd.Series, name: str) -> dict:
    n, mean = len(x), x.mean()
    half = stats.t.ppf(0.975, n - 1) * x.std(ddof=1) / np.sqrt(n)
    return {
        "check": name,
        "years": n,
        "effect_pct": round(pct(mean), 1),
        "ci_low_pct": round(pct(mean - half), 1),
        "ci_high_pct": round(pct(mean + half), 1),
        "p_value": round(sign_flip_p(x), 4),
        "log_effect": round(float(mean), 4),
    }


def weather_adjust(df) -> pd.DataFrame:
    """Strip out the part of log AQI that weather explains, city by city.

    Compares days within the same city and season, and fits only on days outside the
    festival period, so fireworks cannot leak into the weather effect.
    """
    parts = []
    for _, d in df.groupby("city"):
        d = d.copy()
        quiet = d[~d["event_day"].between(-3, 7)]
        centred = quiet[["log_aqi", *WEATHER]] - quiet.groupby("year")[["log_aqi", *WEATHER]].transform("mean")
        slopes, *_ = np.linalg.lstsq(centred[WEATHER].to_numpy(), centred["log_aqi"].to_numpy(), rcond=None)
        d["log_aqi"] -= d[WEATHER].to_numpy() @ slopes
        parts.append(d)
    return pd.concat(parts)


def event_study(df) -> pd.DataFrame:
    """Pune minus comparison for each event day, relative to the baseline, across years."""
    base = df[df["event_day"].between(*BASELINE)].groupby(["city", "year"])["log_aqi"].agg(["mean", "size"])
    d = df.merge(base[base["size"] >= MIN_BASELINE_DAYS]["mean"].reset_index(), on=["city", "year"])
    d["rel"] = d["log_aqi"] - d["mean"]
    d = d[d["event_day"].between(-14, 10)]
    means = d.groupby(["study_role", "year", "event_day"])["rel"].mean().unstack("study_role")
    gap = (means["treated"] - means["comparison"]).dropna()
    rows = []
    for day, g in gap.groupby("event_day"):
        half = stats.t.ppf(0.975, len(g) - 1) * g.std(ddof=1) / np.sqrt(len(g))
        rows.append({
            "event_day": day, "years": len(g), "effect_pct": pct(g.mean()),
            "ci_low_pct": pct(g.mean() - half), "ci_high_pct": pct(g.mean() + half),
        })
    return pd.DataFrame(rows).round(1)


def placebo_tests(df, compare=True) -> pd.DataFrame:
    """Repeat the estimate on fake festival dates whose days never touch the real one."""
    shifts = [s for s in range(-42, 40, 3) if s + WINDOW[1] < -3 or s + BASELINE[0] > 7]
    rows = []
    for s in shifts:
        x = yearly_did(df, shift=s, compare=compare)
        if len(x) >= 5:
            rows.append({"shift_days": s, "effect_pct": round(pct(x.mean()), 1), "years": len(x), "log_effect": x.mean()})
    return pd.DataFrame(rows)


def diwali_night(con) -> pd.DataFrame:
    """Hour-by-hour PM2.5 in Pune on Diwali night against the seven nights before it.

    Uses the evening Maharashtra observed, which in 2024 and 2025 was a day after the
    national date. The main study's four-day window covers both.
    """
    return con.sql("""
        with hourly as (
            select f.year, median(h.value) as pm25,
                   date_diff('hour', f.maharashtra_date + interval 12 hour, h.hour_ist) as since_noon
            from staging.stg_openaq_hourly h
            join seeds.diwali_dates f on f.year = year(h.hour_ist)
            where h.city = 'Pune' and h.parameter = 'pm25'
            group by f.year, f.maharashtra_date, h.hour_ist
        )
        select year, (since_noon + 168) % 24 as hours_after_noon,
               round(max(pm25) filter (where since_noon >= 0), 1) as diwali_night,
               round(median(pm25) filter (where since_noon < 0), 1) as usual_night
        from hourly
        where since_noon between -168 and 23
        group by 1, 2
        order by 1, 2
    """).df()


def run(con: duckdb.DuckDBPyConnection) -> dict:
    full = con.sql("select * from marts.mart_diwali_window").df()
    full["rain_log"] = np.log1p(full["rain_mm"])
    main = full[full["year"] < HOLDOUT_YEAR]
    panel = ("treated", "treated_panel")
    adjusted = weather_adjust(main.dropna(subset=WEATHER))

    primary = yearly_did(main)
    checks = [
        summarise(primary, "Primary: Pune vs Kerala"),
        summarise(yearly_did(main, compare=False), "Pune alone, no comparison"),
        summarise(yearly_did(adjusted), "Weather-adjusted"),
        summarise(yearly_did(main, treated=panel), "Nine Maharashtra cities vs Kerala"),
        summarise(yearly_did(main, window=(1, 2)), "Window +1 to +2"),
        summarise(yearly_did(main, window=(0, 5)), "Window 0 to +5"),
    ]
    robustness = pd.DataFrame(checks)
    robustness.insert(0, "sort_order", range(1, len(robustness) + 1))

    yearly = primary.rename("log_effect").reset_index()
    yearly["sample"] = "Primary"
    later = yearly_did(full[full["year"] == HOLDOUT_YEAR]).rename("log_effect").reset_index()
    later["sample"] = "Out of sample"
    yearly = pd.concat([yearly, later], ignore_index=True)
    yearly["effect_pct"] = yearly["log_effect"].map(pct).round(1)

    placebo = placebo_tests(main)
    naive, naive_placebo = yearly_did(main, compare=False), placebo_tests(main, compare=False)
    loo = [pct(primary.drop(y).mean()) for y in primary.index]
    events = event_study(main)
    result = {
        "primary": checks[0],
        "significant_at_5pct": checks[0]["p_value"] < 0.05,
        "leave_one_out_range_pct": [round(min(loo), 1), round(max(loo), 1)],
        "placebo_dates": len(placebo),
        "placebo_at_least_as_large": int((placebo["log_effect"].abs() >= abs(primary.mean())).sum()),
        "pune_alone_placebo_max_pct": float(naive_placebo["effect_pct"].max()),
        "pune_alone_placebo_at_least_as_large": int((naive_placebo["log_effect"].abs() >= abs(naive.mean())).sum()),
        "out_of_sample": later[["year", "log_effect"]].assign(effect_pct=lambda d: d["log_effect"].map(pct).round(1))
                              [["year", "effect_pct"]].to_dict("records"),
    }
    tables = {
        "study_robustness": robustness, "study_yearly": yearly,
        "study_event": events, "study_placebo": placebo, "study_night": diwali_night(con),
    }
    con.execute("create schema if not exists analysis")
    for name, t in tables.items():
        con.register("t", t)
        con.execute(f"create or replace table analysis.{name} as select * from t")
        con.unregister("t")
    log.info("study: %s", json.dumps(result))
    return result
