from datetime import datetime

import numpy as np
import pandas as pd
import pytest

from analysis.diwali_study import city_changes, pct, sign_flip_p, yearly_did
from pipeline.live import parse
from pipeline.openaq import to_hourly

FEED = b"""<AqIndex><Country id="India"><State id="Maharashtra"><City id="Pune">
<Station id="S1" lastupdate="14-12-2026 05:00:00" latitude="18.5" longitude="73.8">
<Pollutant_Index id="PM2.5" Avg="128"/><Pollutant_Index id="NH3" Avg="NA"/>
<Air_Quality_Index Value="153" Predominant_Parameter="PM10"/>
</Station></City></State></Country></AqIndex>"""


def test_live_feed_is_flattened_and_na_becomes_missing():
    df = parse(FEED, datetime(2026, 12, 14, 5, 10)).set_index("pollutant")
    assert df.loc["AQI", "sub_index"] == 153
    assert pd.isna(df.loc["NH3", "sub_index"])
    assert df.loc["PM2.5", "observed_at"] == datetime(2026, 12, 14, 5)


def test_hourly_average_drops_bad_values_and_labels_hours_by_their_end():
    raw = pd.DataFrame({
        "location_id": 1,
        "datetime": ["2026-11-09T15:15:00+05:30", "2026-11-09T16:00:00+05:30",
                     "2026-11-09T15:30:00+05:30", "2026-11-09T15:30:00+05:30"],
        "parameter": ["pm25", "pm25", "pm25", "no2"],
        "value": [10, 30, -999, 50],
    })
    out = to_hourly(raw)
    assert len(out) == 1
    assert out.loc[0, "hour_ist"] == pd.Timestamp("2026-11-09 16:00")
    assert out.loc[0, "value"] == 20


def simulate(effect, years=range(2017, 2025), seed=0):
    """Two cities sharing a seasonal trend; only the treated one gets the effect."""
    rng = np.random.default_rng(seed)
    rows = []
    for year in years:
        for city, role in (("T", "treated"), ("C", "comparison")):
            for day in range(-30, 20):
                bump = effect if role == "treated" and 0 <= day <= 3 else 0
                rows.append((city, role, year, day, 4.5 + 0.01 * day + bump + rng.normal(0, 0.02)))
    return pd.DataFrame(rows, columns=["city", "study_role", "year", "event_day", "log_aqi"])


def test_estimator_recovers_a_known_effect_and_ignores_the_shared_trend():
    assert yearly_did(simulate(0.25)).mean() == pytest.approx(0.25, abs=0.02)
    assert yearly_did(simulate(0.0)).mean() == pytest.approx(0.0, abs=0.02)


def test_city_years_with_thin_coverage_are_excluded():
    df = simulate(0.2)
    thin = (df["year"] == 2020) & (df["city"] == "T") & df["event_day"].between(-14, -7)
    assert 2020 not in city_changes(df[~thin]).query("city == 'T'")["year"].tolist()


def test_sign_flip_is_exact():
    assert sign_flip_p([1, 1, 1, 1, 1, 1]) == pytest.approx(2 / 64)
    assert sign_flip_p([1, -1]) == 1.0


def test_log_effect_converts_to_percent():
    assert pct(np.log(1.2)) == pytest.approx(20)
