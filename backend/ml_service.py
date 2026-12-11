import joblib
import sqlite3
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "weather.db"
MODEL_DIR = BASE_DIR / "models" / "no_nwp_fair"

TIMEZONE = "Asia/Amman"

TARGETS = [
    "temperature_2m_mean",
    "temperature_2m_max",
    "temperature_2m_min",
    "precipitation_sum",
    "relative_humidity_2m_mean",
    "wind_speed_10m_max",
]

# Same physical limits the training scripts apply during evaluation
# (CLIP_RANGES in train_model_no_nwp_fair.py). Applying them here keeps the
# runtime output consistent with the evaluated output.
CLIP_RANGES = {
    "temperature_2m_mean": (-50, 60),
    "temperature_2m_max": (-50, 60),
    "temperature_2m_min": (-50, 60),
    "precipitation_sum": (0, np.inf),
    "wind_speed_10m_max": (0, np.inf),
    "relative_humidity_2m_mean": (0, 100),
}

UNITS = {
    "temperature_2m_mean": "°C",
    "temperature_2m_max": "°C",
    "temperature_2m_min": "°C",
    "precipitation_sum": "mm",
    "relative_humidity_2m_mean": "%",
    "wind_speed_10m_max": "km/h",
}

# Longest look-back used by any feature (14-day rolling windows + shift(1)).
FEATURE_WINDOW_DAYS = 15


def load_weather_data():
    connection = sqlite3.connect(DB_PATH)

    try:
        df = pd.read_sql_query(
            """
            SELECT
                time,
                temperature_2m_mean,
                temperature_2m_max,
                temperature_2m_min,
                precipitation_sum,
                relative_humidity_2m_mean,
                wind_speed_10m_max
            FROM weather
            ORDER BY time ASC
            """,
            connection,
        )
    finally:
        connection.close()

    df["time"] = pd.to_datetime(df["time"])
    return df


def build_features(df):
    df = df.copy()

    lag_features = []

    for target in TARGETS:
        for lag in range(1, 8):
            name = f"{target}_lag_{lag}"
            df[name] = df[target].shift(lag)
            lag_features.append(name)

    prev_rain = df["precipitation_sum"].shift(1)

    rain_features = []

    for window in (3, 7, 14):
        name = f"rain_sum_last_{window}_days"
        df[name] = prev_rain.rolling(window).sum()
        rain_features.append(name)

    df["rainy_days_last_7"] = (
        (prev_rain >= 0.1)
        .astype(float)
        .rolling(7)
        .sum()
    )

    rain_features.append("rainy_days_last_7")

    prev_wind = df["wind_speed_10m_max"].shift(1)

    wind_extra_features = []

    for window in (3, 7, 14):
        name = f"wind_mean_last_{window}_days"
        df[name] = prev_wind.rolling(window).mean()
        wind_extra_features.append(name)

    df["wind_std_last_7_days"] = prev_wind.rolling(7).std()
    df["wind_max_last_7_days"] = prev_wind.rolling(7).max()
    df["wind_min_last_7_days"] = prev_wind.rolling(7).min()

    df["wind_change_1_day"] = (
        df["wind_speed_10m_max"].shift(1)
        - df["wind_speed_10m_max"].shift(2)
    )

    df["wind_change_3_day"] = (
        df["wind_speed_10m_max"].shift(1)
        - df["wind_speed_10m_max"].shift(4)
    )

    wind_extra_features += [
        "wind_std_last_7_days",
        "wind_max_last_7_days",
        "wind_min_last_7_days",
        "wind_change_1_day",
        "wind_change_3_day",
    ]

    doy = df["time"].dt.day_of_year

    df["day_sin"] = np.sin(2 * np.pi * doy / 365.25)
    df["day_cos"] = np.cos(2 * np.pi * doy / 365.25)

    df["month_sin"] = np.sin(
        2 * np.pi * df["time"].dt.month / 12
    )

    df["month_cos"] = np.cos(
        2 * np.pi * df["time"].dt.month / 12
    )

    general_features = (
        lag_features
        + rain_features
        + [
            "day_sin",
            "day_cos",
            "month_sin",
            "month_cos",
        ]
    )

    wind_features = list(
        dict.fromkeys(general_features + wind_extra_features)
    )

    return df, general_features, wind_features


@lru_cache(maxsize=None)
def _load_model_cached(model_path_str, modified_time):
    # modified_time is part of the cache key, so a re-saved model file
    # is loaded again automatically.
    return joblib.load(model_path_str)


def load_model(target):
    model_path = MODEL_DIR / f"{target}_no_nwp_fair_model.pkl"

    if not model_path.exists():
        raise FileNotFoundError(f"Model not found: {model_path.name}")

    return _load_model_cached(str(model_path), model_path.stat().st_mtime)


def _drop_incomplete_tail(df):
    """Remove trailing days whose observations are not complete yet.

    The archive can publish the newest days with missing values. The
    forecast is then issued from the last fully observed day instead of
    failing. Nothing is imputed.
    """
    complete = df[TARGETS].notna().all(axis=1)

    if not complete.any():
        raise ValueError("No fully observed day exists in the database.")

    last_complete = complete[complete].index[-1]
    return df.loc[:last_complete].reset_index(drop=True)


def _check_consecutive_days(df):
    """Lag features are row-based, so the feature window must contain
    consecutive calendar days. A missing date would silently turn lag_1
    into the wrong day."""
    window = df["time"].dt.normalize().iloc[-FEATURE_WINDOW_DAYS:]
    expected = pd.date_range(window.iloc[0], window.iloc[-1], freq="D")

    if len(window) != len(expected) or not (window.values == expected.values).all():
        missing = expected.difference(pd.DatetimeIndex(window))
        raise ValueError(
            "The last "
            f"{FEATURE_WINDOW_DAYS} days in the database are not consecutive. "
            f"Missing dates: {[d.strftime('%Y-%m-%d') for d in missing]}"
        )


def predict_latest():
    df = load_weather_data()

    if len(df) < FEATURE_WINDOW_DAYS:
        raise ValueError("Not enough historical weather records.")

    df["time"] = df["time"].dt.normalize()
    df = _drop_incomplete_tail(df)

    if len(df) < FEATURE_WINDOW_DAYS:
        raise ValueError("Not enough complete historical weather records.")

    _check_consecutive_days(df)

    # Determine the next prediction date
    last_date = df["time"].iloc[-1]
    prediction_date = last_date + pd.Timedelta(days=1)

    # Create a future row with unknown weather values
    future_row = {
        "time": prediction_date,
        **{target: np.nan for target in TARGETS},
    }

    # Append the future row to historical data
    df = pd.concat(
        [df, pd.DataFrame([future_row])],
        ignore_index=True,
    )

    # Build features using the same historical feature logic
    df, general_features, wind_features = build_features(df)

    # Select the future row, not the last observed day
    row = df.iloc[[-1]]

    results = []

    for target in TARGETS:
        saved = load_model(target)
        features = saved["features"]

        missing = [
            feature for feature in features
            if feature not in row.columns
        ]

        if missing:
            raise ValueError(
                f"Missing features for {target}: {missing}"
            )

        X = row[features]

        if X.isnull().any().any():
            raise ValueError(
                f"Missing feature values for {target}: "
                f"{X.columns[X.isnull().any()].tolist()}"
            )

        low, high = CLIP_RANGES[target]

        if target == "precipitation_sum":
            probability = float(
                saved["classifier"].predict_proba(X)[0, 1]
            )

            threshold = float(
                saved.get("classification_threshold", 0.5)
            )
            if probability >= threshold:
                # Regressor was trained on log1p(precipitation).
                # Reverse the transform to get millimetres.
                log_amount = float(
                    saved["regressor"].predict(X)[0]
                )
                amount = float(np.expm1(log_amount))
                amount = float(np.clip(amount, low, high))
            else:
                amount = 0.0

            results.append({
                "target": target,
                "prediction": round(amount, 2),
                # Kept for API compatibility. This is a classifier score
                # from a class-balanced Random Forest; it is NOT a
                # calibrated probability.
                "rain_probability": round(probability * 100, 2),
                "rain_probability_calibrated": False,
                "rain_predicted": probability >= threshold,
                "classification_threshold": round(threshold * 100, 2),
                "model_name": "Two Stage RF",
                "unit": UNITS[target],
            })

        else:
            model = saved["model"]
            raw_prediction = float(model.predict(X)[0])
            prediction = float(np.clip(raw_prediction, low, high))

            results.append({
                "target": target,
                "prediction": round(prediction, 2),
                "clipped": prediction != raw_prediction,
                "model_name": saved.get("model_name"),
                "unit": UNITS[target],
            })

    # Date context: the archive is published with a delay, so the
    # prediction date is usually in the past. Report that explicitly.
    now_local = datetime.now(ZoneInfo(TIMEZONE))
    today = pd.Timestamp(now_local.date())
    days_behind = int((today - prediction_date).days)

    values = {item["target"]: item["prediction"] for item in results}
    warnings = []

    if not (
        values["temperature_2m_min"]
        <= values["temperature_2m_mean"]
        <= values["temperature_2m_max"]
    ):
        warnings.append(
            "Predicted min/mean/max temperatures are not ordered "
            "(the three targets use independent models)."
        )

    return {
        "prediction_date": prediction_date.strftime("%Y-%m-%d"),
        "based_on_date": last_date.strftime("%Y-%m-%d"),
        "data_source": "Historical observed weather - No NWP",
        "models": results,
        # Added fields (existing keys above are unchanged)
        "horizon_days": 1,
        "generated_at": now_local.isoformat(timespec="seconds"),
        "today": today.strftime("%Y-%m-%d"),
        "days_behind_today": days_behind,
        "is_past": days_behind > 0,
        "warnings": warnings,
    }
