"""
WeatherLab - read-only audit checks.

Run from the project root (the folder that contains backend/, data/, models/):

    python audit_checks.py

This script only READS:
  - data/weather.db                (opened in SQLite read-only mode)
  - data/raw/nwp_previous_runs_daily.csv
  - data/processed/*.csv           (result and split files)
  - models/no_nwp_fair/*.pkl       (through backend/ml_service.py)

It writes nothing, trains nothing and changes no model or table.
"""

import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "data" / "weather.db"
RAW = ROOT / "data" / "raw"
PROC = ROOT / "data" / "processed"

sys.path.insert(0, str(ROOT / "backend"))

TARGETS = [
    "temperature_2m_mean",
    "temperature_2m_max",
    "temperature_2m_min",
    "precipitation_sum",
    "relative_humidity_2m_mean",
    "wind_speed_10m_max",
]

pd.set_option("display.width", 160)


def section(title):
    print("\n" + "=" * 72)
    print(title)
    print("=" * 72)


def calendar_gaps(dates):
    dates = pd.DatetimeIndex(pd.to_datetime(dates)).normalize().unique()
    full = pd.date_range(dates.min(), dates.max(), freq="D")
    return full.difference(dates)


# ----------------------------------------------------------------------
# 1. DATABASE
# ----------------------------------------------------------------------

section("1. DATABASE (read-only)")

con = sqlite3.connect(f"file:{DB_PATH.as_posix()}?mode=ro", uri=True)
try:
    schema = con.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='weather'"
    ).fetchone()
    print("Table schema:\n", schema[0] if schema else "TABLE 'weather' NOT FOUND")

    indexes = con.execute(
        "SELECT name, sql FROM sqlite_master WHERE type='index' AND tbl_name='weather'"
    ).fetchall()
    print("\nIndexes on weather:", indexes or "none (no UNIQUE constraint on time)")

    formats = pd.read_sql_query(
        """
        SELECT length(time) AS text_length, COUNT(*) AS rows,
               MIN(time) AS first, MAX(time) AS last
        FROM weather GROUP BY length(time)
        """,
        con,
    )
    print("\n'time' text formats (more than one row here = mixed formats):")
    print(formats.to_string(index=False))

    db = pd.read_sql_query("SELECT * FROM weather ORDER BY time", con)
finally:
    con.close()

db["date"] = pd.to_datetime(db["time"]).dt.normalize()
print("\nRows:", len(db), "| unique calendar dates:", db["date"].nunique())

gaps = calendar_gaps(db["date"])
print("Missing calendar dates:", len(gaps), [d.date().isoformat() for d in gaps[:15]])

print("\nNull values per target (whole table):")
print(db[TARGETS].isna().sum().to_string())

print("\nNull values per target (last 30 rows):")
print(db.tail(30)[TARGETS].isna().sum().to_string())

today = pd.Timestamp.now(tz="Asia/Amman").tz_localize(None).normalize()
last = db["date"].max()
print(f"\nLast stored date: {last.date()} | today (Amman): {today.date()} "
      f"| delay: {(today - last).days} days")

bad = db[
    (db["temperature_2m_min"] > db["temperature_2m_max"])
    | (db["relative_humidity_2m_mean"] < 0)
    | (db["relative_humidity_2m_mean"] > 100)
    | (db["precipitation_sum"] < 0)
    | (db["wind_speed_10m_max"] < 0)
]
print("Physically invalid rows:", len(bad))


# ----------------------------------------------------------------------
# 2. NWP DAILY FEATURES - gaps change the meaning of lag features
# ----------------------------------------------------------------------

section("2. NWP DAILY FEATURE FILE")

nwp_path = RAW / "nwp_previous_runs_daily.csv"
if nwp_path.exists():
    nwp = pd.read_csv(nwp_path, parse_dates=["time"])
    nwp_gaps = calendar_gaps(nwp["time"])
    print("Rows:", len(nwp), "| range:", nwp["time"].min().date(), "to", nwp["time"].max().date())
    print("Missing calendar dates in NWP file:", len(nwp_gaps),
          [d.date().isoformat() for d in nwp_gaps[:15]])
    print("If this is > 0, train_model.py computes lag_1 ACROSS the gap "
          "(lags are built after the inner merge).")
    print("\nNull values per NWP column:")
    print(nwp.drop(columns=["time"]).isna().sum().to_string())
else:
    print("Not found:", nwp_path)


# ----------------------------------------------------------------------
# 3. EXPERIMENT FILES - same dates and same test period?
# ----------------------------------------------------------------------

section("3. NWP vs NO-NWP: SAME DATES AND TEST PERIOD?")

nwp_dates_path = PROC / "nwp_model_dates.csv"
fair_dates_path = PROC / "no_nwp_fair_comparison_dates.csv"

if nwp_dates_path.exists() and fair_dates_path.exists():
    nwp_dates = pd.to_datetime(pd.read_csv(nwp_dates_path)["time"]).dt.normalize()
    split = int(len(nwp_dates) * 0.80)
    nwp_test = nwp_dates.iloc[split:].reset_index(drop=True)

    fair = pd.read_csv(fair_dates_path, parse_dates=["time"])
    fair_test = fair.loc[fair["split"] == "test", "time"].dt.normalize().reset_index(drop=True)

    print("NWP test period   :", nwp_test.min().date(), "to", nwp_test.max().date(), f"({len(nwp_test)} days)")
    print("No-NWP test period:", fair_test.min().date(), "to", fair_test.max().date(), f"({len(fair_test)} days)")
    print("Identical test dates:", nwp_test.equals(fair_test))
    print("Calendar gaps inside the common dates:", len(calendar_gaps(nwp_dates)))
else:
    print("Date files not found; skipped.")

for name in ("model_comparison_nwp.csv", "model_comparison_no_nwp_fair.csv"):
    path = PROC / name
    if path.exists():
        print(f"\n{name}:")
        print(pd.read_csv(path).to_string(index=False))


# ----------------------------------------------------------------------
# 4. SERVICE PARITY - does ml_service.predict_latest() reproduce the
#    stored test predictions? (covers the log1p / expm1 question and
#    feature-engineering parity, without retraining)
# ----------------------------------------------------------------------

section("4. SERVICE vs EVALUATION PARITY (no retraining)")

import ml_service  # noqa: E402  (backend/ml_service.py)

pred_path = PROC / "test_predictions_no_nwp_fair.csv"
if not (pred_path.exists() and fair_dates_path.exists()):
    print("Stored test predictions not found; skipped.")
else:
    stored = pd.read_csv(pred_path, parse_dates=["time"])
    stored["time"] = stored["time"].dt.normalize()

    history = ml_service.load_weather_data()
    history["time"] = history["time"].dt.normalize()

    fair = pd.read_csv(fair_dates_path, parse_dates=["time"])
    test_days = fair.loc[fair["split"] == "test", "time"].dt.normalize().tolist()
    rain_actual = stored[stored["Target"] == "precipitation_sum"].set_index("time")["Actual"]
    rainy_days = [d for d in test_days if rain_actual.get(d, 0) >= 0.1][:6]
    dry_days = [d for d in test_days if rain_actual.get(d, 0) < 0.1][:6]
    sample = sorted(set(rainy_days + dry_days))

    original_loader = ml_service.load_weather_data
    rows = []
    try:
        for day in sample:
            past = history[history["time"] < day].copy()
            ml_service.load_weather_data = lambda frame=past: frame.copy()
            try:
                out = ml_service.predict_latest()
            except Exception as exc:  # report and continue
                print(f"{day.date()}: service raised {type(exc).__name__}: {exc}")
                continue

            if out["prediction_date"] != day.strftime("%Y-%m-%d"):
                print(f"{day.date()}: service predicted {out['prediction_date']} "
                      "(date gap in the database?)")
                continue

            for item in out["models"]:
                match = stored[(stored["time"] == day) & (stored["Target"] == item["target"])]
                rows.append({
                    "date": day.date(),
                    "target": item["target"],
                    "service": item["prediction"],
                    "evaluation": round(float(match["Predicted"].iloc[0]), 2) if len(match) else np.nan,
                    "actual": float(match["Actual"].iloc[0]) if len(match) else np.nan,
                    "rain_prob_%": item.get("rain_probability"),
                })
    finally:
        ml_service.load_weather_data = original_loader

    if rows:
        res = pd.DataFrame(rows)
        res["abs_diff"] = (res["service"] - res["evaluation"]).abs()
        print(res.to_string(index=False))
        print("\nMax |service - evaluation| per target (rounding tolerance = 0.01):")
        print(res.groupby("target")["abs_diff"].max().to_string())
        rain = res[res["target"] == "precipitation_sum"]
        if len(rain) and rain["abs_diff"].max() > 0.011:
            print("\n>>> RAIN MISMATCH: check the inverse transform and threshold path.")
        else:
            print("\nRain path matches the evaluation (expm1 + threshold applied correctly).")


# ----------------------------------------------------------------------
# 5. CURRENT LIVE OUTPUT - validity and date freshness
# ----------------------------------------------------------------------

section("5. CURRENT predict_latest() OUTPUT")

try:
    out = ml_service.predict_latest()
    values = {m["target"]: m["prediction"] for m in out["models"]}
    print(out)
    pred_day = pd.Timestamp(out["prediction_date"])
    print(f"\nPrediction date {pred_day.date()} vs today {today.date()}: "
          f"{(today - pred_day).days} days in the past" if pred_day < today else "\nPrediction date is today or later.")
    checks = {
        "Tmin <= Tmean <= Tmax": values["temperature_2m_min"] <= values["temperature_2m_mean"] <= values["temperature_2m_max"],
        "0 <= humidity <= 100": 0 <= values["relative_humidity_2m_mean"] <= 100,
        "wind >= 0": values["wind_speed_10m_max"] >= 0,
        "rain >= 0": values["precipitation_sum"] >= 0,
    }
    for name, ok in checks.items():
        print(("OK   " if ok else "FAIL ") + name)
except Exception as exc:
    print("predict_latest() raised", type(exc).__name__, exc)

print("\nDone. Nothing was written.")
