#============================================================
# WEATHER ANALYTICS - NWP + MACHINE LEARNING
# Daily forecasting with leakage-safe temporal evaluation
# ============================================================

import requests
import pandas as pd
import numpy as np
import joblib

from pathlib import Path
from sklearn.base import clone
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import (
    RandomForestRegressor,
    RandomForestClassifier,
    ExtraTreesRegressor,
)
from sklearn.model_selection import TimeSeriesSplit
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score,
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
)
from xgboost import XGBRegressor


# ============================================================
# 0. PATHS AND CONFIGURATION
# ============================================================

try:
    BASE_DIR = Path(__file__).resolve().parents[2]
except NameError:
    BASE_DIR = Path.cwd()

DATA_PATH = BASE_DIR / "data" / "processed" / "weather_cleaned.csv"
RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
MODELS_DIR = BASE_DIR / "models"

NWP_CACHE_PATH = RAW_DIR / "nwp_previous_runs_hourly.csv"
NWP_DAILY_PATH = RAW_DIR / "nwp_previous_runs_daily.csv"
DATES_PATH = PROCESSED_DIR / "nwp_model_dates.csv"

TEST_RESULTS_PATH = PROCESSED_DIR / "model_comparison_nwp.csv"
VALIDATION_RESULTS_PATH = PROCESSED_DIR / "validation_results_nwp.csv"
CV_RESULTS_PATH = PROCESSED_DIR / "model_cv_results_nwp.csv"

for folder in (RAW_DIR, PROCESSED_DIR, MODELS_DIR):
    folder.mkdir(parents=True, exist_ok=True)

LATITUDE = 31.95
LONGITUDE = 35.91
TIMEZONE = "Asia/Amman"

NWP_START_DATE = "2024-01-01"
FORCE_NWP_REFRESH = False  # After first successful run, change to False.

RANDOM_STATE = 42
N_LAGS = 7
N_SPLITS = 5
RAIN_THRESHOLD = 0.1

TARGETS = [
    "temperature_2m_mean",
    "temperature_2m_max",
    "temperature_2m_min",
    "precipitation_sum",
    "wind_speed_10m_max",
    "relative_humidity_2m_mean",
]
REG_TARGETS = [x for x in TARGETS if x != "precipitation_sum"]

CLIP_RANGES = {
    "temperature_2m_mean": (-50, 60),
    "temperature_2m_max": (-50, 60),
    "temperature_2m_min": (-50, 60),
    "precipitation_sum": (0, np.inf),
    "wind_speed_10m_max": (0, np.inf),
    "relative_humidity_2m_mean": (0, 100),
}

NWP_URL = "https://previous-runs-api.open-meteo.com/v1/forecast"

# These variable names are listed by the Open-Meteo Previous Runs API.
NWP_VARIABLES = [
    "temperature_2m_previous_day1",
    "relative_humidity_2m_previous_day1",
    "dew_point_2m_previous_day1",
    "precipitation_previous_day1",
    "pressure_msl_previous_day1",
    "cloud_cover_previous_day1",
    "wind_speed_10m_previous_day1",
    "wind_direction_10m_previous_day1",
]


# ============================================================
# 1. LOAD OBSERVED DAILY DATA
# ============================================================

print("\n[1/10] Loading observed weather data...")

weather = pd.read_csv(DATA_PATH)
weather["time"] = pd.to_datetime(weather["time"]).dt.normalize()
weather = (
    weather.sort_values("time")
    .drop_duplicates("time")
    .reset_index(drop=True)
)

missing_targets = [c for c in TARGETS if c not in weather.columns]
if missing_targets:
    raise ValueError(f"Missing target columns: {missing_targets}")

print("Observed data shape:", weather.shape)
print("Observed period:", weather.time.min().date(), "to", weather.time.max().date())


# ============================================================
# 2. DOWNLOAD OR LOAD PREVIOUS-RUNS NWP
# ============================================================

def download_nwp_hourly():
    start = max(weather["time"].min(), pd.Timestamp(NWP_START_DATE))
    end = weather["time"].max()

    params = {
        "latitude": LATITUDE,
        "longitude": LONGITUDE,
        "start_date": start.strftime("%Y-%m-%d"),
        "end_date": end.strftime("%Y-%m-%d"),
        "hourly": ",".join(NWP_VARIABLES),
        "timezone": TIMEZONE,
        "wind_speed_unit": "kmh",
        "models": "best_match",
    }

    print("\nRequesting Open-Meteo Previous Runs API...")
    response = requests.get(NWP_URL, params=params, timeout=240)
    response.raise_for_status()
    payload = response.json()

    if "hourly" not in payload or "time" not in payload["hourly"]:
        raise RuntimeError(f"Unexpected API response: {payload}")

    hourly = pd.DataFrame(payload["hourly"])
    hourly["time"] = pd.to_datetime(hourly["time"])

    print("NWP hourly shape:", hourly.shape)
    print("NWP variables actually returned:")
    for col in hourly.columns:
        if col != "time":
            print("  -", col)

    # Required NWP predictors for the two most difficult targets.
    required = [
        "wind_speed_10m_previous_day1",
        "precipitation_previous_day1",
    ]
    missing = [c for c in required if c not in hourly.columns]
    if missing:
        raise RuntimeError(
            "API did not return required variables: "
            f"{missing}. Check API variable availability."
        )

    hourly.to_csv(NWP_CACHE_PATH, index=False)
    print("Saved hourly NWP cache:", NWP_CACHE_PATH)
    return hourly


if FORCE_NWP_REFRESH or not NWP_CACHE_PATH.exists():
    nwp_hourly = download_nwp_hourly()
else:
    print("\nLoading cached hourly NWP...")
    nwp_hourly = pd.read_csv(NWP_CACHE_PATH, parse_dates=["time"])
    print("Cached NWP shape:", nwp_hourly.shape)


# ============================================================
# 3. AGGREGATE HOURLY NWP TO DAILY FEATURES
# ============================================================

print("\n[3/10] Aggregating hourly NWP forecasts to daily features...")

nwp_hourly["time"] = pd.to_datetime(nwp_hourly["time"])
nwp_hourly["date"] = nwp_hourly["time"].dt.normalize()

# Circular encoding prevents the 0/360-degree direction discontinuity.
direction_col = "wind_direction_10m_previous_day1"
if direction_col in nwp_hourly.columns:
    radians = np.deg2rad(nwp_hourly[direction_col])
    nwp_hourly["wind_direction_sin"] = np.sin(radians)
    nwp_hourly["wind_direction_cos"] = np.cos(radians)

aggregation = {}

def add_aggregation(source, operations):
    if source in nwp_hourly.columns:
        aggregation[source] = operations

add_aggregation("temperature_2m_previous_day1", ["mean", "max", "min"])
add_aggregation("relative_humidity_2m_previous_day1", ["mean"])
add_aggregation("dew_point_2m_previous_day1", ["mean"])
add_aggregation("precipitation_previous_day1", ["sum"])
add_aggregation("pressure_msl_previous_day1", ["mean"])
add_aggregation("cloud_cover_previous_day1", ["mean"])
add_aggregation("wind_speed_10m_previous_day1", ["mean", "max"])
add_aggregation("wind_direction_sin", ["mean"])
add_aggregation("wind_direction_cos", ["mean"])

if not aggregation:
    raise RuntimeError("No usable NWP variables were returned.")

nwp_daily = nwp_hourly.groupby("date").agg(aggregation)
nwp_daily.columns = ["_".join(map(str, c)) for c in nwp_daily.columns]
nwp_daily = nwp_daily.reset_index().rename(columns={"date": "time"})

rename_map = {
    "temperature_2m_previous_day1_mean": "nwp_temperature_mean",
    "temperature_2m_previous_day1_max": "nwp_temperature_max",
    "temperature_2m_previous_day1_min": "nwp_temperature_min",
    "relative_humidity_2m_previous_day1_mean": "nwp_humidity_mean",
    "dew_point_2m_previous_day1_mean": "nwp_dew_point_mean",
    "precipitation_previous_day1_sum": "nwp_precipitation_sum",
    "pressure_msl_previous_day1_mean": "nwp_pressure_msl_mean",
    "cloud_cover_previous_day1_mean": "nwp_cloud_cover_mean",
    "wind_speed_10m_previous_day1_mean": "nwp_wind_speed_mean",
    "wind_speed_10m_previous_day1_max": "nwp_wind_speed_max",
    "wind_direction_sin_mean": "nwp_wind_direction_sin",
    "wind_direction_cos_mean": "nwp_wind_direction_cos",
}
nwp_daily = nwp_daily.rename(columns=rename_map)
nwp_daily.to_csv(NWP_DAILY_PATH, index=False)

nwp_features = [c for c in nwp_daily.columns if c != "time"]
print("Daily NWP shape:", nwp_daily.shape)
print("Daily NWP features:", nwp_features)


# ============================================================
# 4. MERGE BY VALID DATE
# ============================================================

print("\n[4/10] Merging observed data and NWP forecasts...")

df = weather.merge(nwp_daily, on="time", how="inner")
df = df.sort_values("time").reset_index(drop=True)

if df.empty:
    raise RuntimeError("No overlapping dates between observations and NWP.")

print("Merged data shape:", df.shape)
print("Merged period:", df.time.min().date(), "to", df.time.max().date())


# ============================================================
# 5. PAST-ONLY LAGS AND ROLLING FEATURES
# ============================================================

print("\n[5/10] Building past-only features...")

lag_features = []
for target in TARGETS:
    for lag in range(1, N_LAGS + 1):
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
    (prev_rain >= RAIN_THRESHOLD).astype(float).rolling(7).sum()
)
rain_features.append("rainy_days_last_7")

prev_wind = df["wind_speed_10m_max"].shift(1)
wind_features = []

for window in (3, 7, 14):
    name = f"wind_mean_last_{window}_days"
    df[name] = prev_wind.rolling(window).mean()
    wind_features.append(name)

df["wind_std_last_7_days"] = prev_wind.rolling(7).std()
df["wind_max_last_7_days"] = prev_wind.rolling(7).max()
df["wind_min_last_7_days"] = prev_wind.rolling(7).min()
df["wind_change_1_day"] = (
    df["wind_speed_10m_max"].shift(1)
    - df["wind_speed_10m_max"].shift(2)
)
wind_features += [
    "wind_std_last_7_days",
    "wind_max_last_7_days",
    "wind_min_last_7_days",
    "wind_change_1_day",
]

# Calendar features are known in advance.
day_of_year = df["time"].dt.day_of_year
df["day_sin"] = np.sin(2 * np.pi * day_of_year / 365.25)
df["day_cos"] = np.cos(2 * np.pi * day_of_year / 365.25)
df["month_sin"] = np.sin(2 * np.pi * df["time"].dt.month / 12)
df["month_cos"] = np.cos(2 * np.pi * df["time"].dt.month / 12)
seasonal_features = ["day_sin", "day_cos", "month_sin", "month_cos"]

general_features = list(dict.fromkeys(
    lag_features + rain_features + seasonal_features + nwp_features
))
wind_model_features = list(dict.fromkeys(general_features + wind_features))
rain_model_features = list(general_features)


# ============================================================
# 6. DROP INVALID ROLLING/LAG ROWS AND SAVE COMMON DATES
# ============================================================

print("\n[6/10] Removing rows with unavailable lag/rolling history...")

# Requested correction: include lag, rain rolling, wind rolling, and targets.
# NWP missing values are intentionally NOT dropped; imputation is fit on
# training folds only through the sklearn Pipeline.
df = df.dropna(
    subset=lag_features + rain_features + wind_features + TARGETS
).reset_index(drop=True)

if df.empty:
    raise RuntimeError("No rows remain after lag/rolling feature cleanup.")

# The old model must be filtered to these exact valid dates for fair comparison.
df[["time"]].to_csv(DATES_PATH, index=False)

print("Final dataset shape:", df.shape)
print("Saved common comparison dates:", DATES_PATH)
print("Comparison period:", df.time.min().date(), "to", df.time.max().date())
print("General features:", len(general_features))
print("Wind features:", len(wind_model_features))
print("Rain features:", len(rain_model_features))


# ============================================================
# 7. CHRONOLOGICAL TRAIN / VALIDATION / TEST SPLIT
# ============================================================

split = int(len(df) * 0.80)
train_full = df.iloc[:split].copy()
test_df = df.iloc[split:].copy()

val_split = int(len(train_full) * 0.80)
train_sub = train_full.iloc[:val_split].copy()
val_df = train_full.iloc[val_split:].copy()

print("\nChronological split:")
print("train_sub:", len(train_sub))
print("validation:", len(val_df))
print("train_full:", len(train_full))
print("test:", len(test_df))
print("Test period:", test_df.time.min().date(), "to", test_df.time.max().date())

if len(train_sub) <= N_SPLITS:
    raise RuntimeError("Not enough training records for TimeSeriesSplit.")


# ============================================================
# 8. MODELS, PIPELINES, AND METRICS
# ============================================================

def make_pipeline(estimator):
    # Imputer and scaler are fitted separately inside each training fold.
    return Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
        ("model", estimator),
    ])


def make_regressors():
    return {
        "Linear Regression": make_pipeline(LinearRegression()),
        "Random Forest": make_pipeline(RandomForestRegressor(
            n_estimators=350, max_depth=12, min_samples_leaf=3,
            max_features=0.8, random_state=RANDOM_STATE, n_jobs=-1
        )),
        "Extra Trees": make_pipeline(ExtraTreesRegressor(
            n_estimators=350, max_depth=14, min_samples_leaf=3,
            max_features=0.8, random_state=RANDOM_STATE, n_jobs=-1
        )),
        "XGBoost": make_pipeline(XGBRegressor(
            n_estimators=450, learning_rate=0.03, max_depth=4,
            subsample=0.8, colsample_bytree=0.8, min_child_weight=3,
            reg_lambda=2.0, objective="reg:squarederror",
            random_state=RANDOM_STATE, n_jobs=-1
        )),
    }


def clip_prediction(target, values):
    low, high = CLIP_RANGES[target]
    return np.clip(values, low, high)


def regression_metrics(y_true, y_pred):
    return (
        mean_absolute_error(y_true, y_pred),
        np.sqrt(mean_squared_error(y_true, y_pred)),
        r2_score(y_true, y_pred),
    )


validation_results = []
test_results = []
cv_results = []
selected_models = {}


# ============================================================
# 9. TIME SERIES CROSS-VALIDATION + VALIDATION SELECTION
# ============================================================

print("\n[9/10] Running walk-forward TimeSeriesSplit...")

tscv = TimeSeriesSplit(n_splits=N_SPLITS)

for target in REG_TARGETS:
    print("\n" + "=" * 65)
    print("TARGET:", target)
    print("=" * 65)

    target_features = (
        wind_model_features
        if target == "wind_speed_10m_max"
        else general_features
    )
    candidates = make_regressors()

    fold_scores = {
        name: {"MAE": [], "RMSE": [], "R2": []}
        for name in list(candidates) + ["Persistence"]
    }

    X_train = train_sub[target_features]
    y_train = train_sub[target]

    for fold, (fit_idx, val_idx) in enumerate(tscv.split(X_train), start=1):
        X_fit = X_train.iloc[fit_idx]
        X_fold_val = X_train.iloc[val_idx]
        y_fit = y_train.iloc[fit_idx]
        y_fold_val = y_train.iloc[val_idx]

        for name, base_model in candidates.items():
            model = clone(base_model)
            model.fit(X_fit, y_fit)
            pred = clip_prediction(target, model.predict(X_fold_val))
            mae, rmse, r2 = regression_metrics(y_fold_val, pred)
            fold_scores[name]["MAE"].append(mae)
            fold_scores[name]["RMSE"].append(rmse)
            fold_scores[name]["R2"].append(r2)

        # Persistence predicts the target using the previous observed day.
        persistence = train_sub.iloc[val_idx][f"{target}_lag_1"]
        mae, rmse, r2 = regression_metrics(y_fold_val, persistence)
        fold_scores["Persistence"]["MAE"].append(mae)
        fold_scores["Persistence"]["RMSE"].append(rmse)
        fold_scores["Persistence"]["R2"].append(r2)

    for name, metrics in fold_scores.items():
        row = {"Target": target, "Model": name}
        for metric in ("MAE", "RMSE", "R2"):
            values = metrics[metric]
            row[f"{metric}_mean"] = float(np.mean(values))
            row[f"{metric}_std"] = float(np.std(values, ddof=1))
        cv_results.append(row)
        print(
            f"CV {name}: "
            f"MAE={row['MAE_mean']:.4f} ± {row['MAE_std']:.4f}; "
            f"RMSE={row['RMSE_mean']:.4f} ± {row['RMSE_std']:.4f}; "
            f"R2={row['R2_mean']:.4f} ± {row['R2_std']:.4f}"
        )

    # Select candidate using the separate validation block only.
    persistence_pred = val_df[f"{target}_lag_1"]
    p_mae, p_rmse, p_r2 = regression_metrics(val_df[target], persistence_pred)
    validation_results.append({
        "Target": target, "Model": "Persistence",
        "MAE": p_mae, "RMSE": p_rmse, "R2": p_r2,
    })

    best_name = None
    best_mae = float("inf")

    for name, base_model in candidates.items():
        model = clone(base_model)
        model.fit(train_sub[target_features], train_sub[target])
        pred = clip_prediction(target, model.predict(val_df[target_features]))
        mae, rmse, r2 = regression_metrics(val_df[target], pred)
        validation_results.append({
            "Target": target, "Model": name,
            "MAE": mae, "RMSE": rmse, "R2": r2,
        })
        print(
            f"Validation {name}: MAE={mae:.4f}, "
            f"RMSE={rmse:.4f}, R2={r2:.4f}"
        )
        if mae < best_mae:
            best_mae = mae
            best_name = name

    selected_models[target] = best_name
    print("Selected on validation:", best_name)

    # Refit only the selected model on all pre-test data.
    final_model = clone(candidates[best_name])
    final_model.fit(train_full[target_features], train_full[target])

    # Test is evaluated once, after model selection is complete.
    test_pred = clip_prediction(
        target, final_model.predict(test_df[target_features])
    )
    mae, rmse, r2 = regression_metrics(test_df[target], test_pred)
    test_results.append({
        "Target": target, "Model": best_name,
        "MAE": mae, "RMSE": rmse, "R2": r2,
    })

    p_test = test_df[f"{target}_lag_1"]
    p_mae, p_rmse, p_r2 = regression_metrics(test_df[target], p_test)
    test_results.append({
        "Target": target, "Model": "Persistence",
        "MAE": p_mae, "RMSE": p_rmse, "R2": p_r2,
    })

    joblib.dump({
        "model": final_model,
        "features": target_features,
        "target": target,
        "model_name": best_name,
        "nwp_features": nwp_features,
        "nwp_source": "Open-Meteo Previous Runs API",
        "lead_time": "previous_day1 (24 hours)",
    }, MODELS_DIR / f"{target}_nwp_model.pkl")


# ============================================================
# 10. RAIN TWO-STAGE MODEL, F1 THRESHOLD, CV, AND TEST
# ============================================================

print("\n" + "=" * 65)
print("RAINFALL TWO-STAGE MODEL")
print("=" * 65)


def make_rain_classifier():
    return Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
        ("model", RandomForestClassifier(
            n_estimators=400, max_depth=12, min_samples_leaf=3,
            class_weight="balanced_subsample",
            random_state=RANDOM_STATE, n_jobs=-1
        )),
    ])


def make_rain_regressor():
    return Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
        ("model", RandomForestRegressor(
            n_estimators=350, max_depth=12, min_samples_leaf=3,
            random_state=RANDOM_STATE, n_jobs=-1
        )),
    ])


def fit_rain_models(data):
    X = data[rain_model_features]
    y_class = (data["precipitation_sum"] >= RAIN_THRESHOLD).astype(int)

    classifier = make_rain_classifier()
    classifier.fit(X, y_class)

    rainy = data[data["precipitation_sum"] >= RAIN_THRESHOLD]
    if rainy.empty:
        raise RuntimeError("No rainy samples in this training fold.")

    regressor = make_rain_regressor()
    regressor.fit(
        rainy[rain_model_features],
        np.log1p(rainy["precipitation_sum"]),
    )
    return classifier, regressor


def predict_rain(classifier, regressor, X, threshold):
    probability = classifier.predict_proba(X)[:, 1]
    amount = np.maximum(np.expm1(regressor.predict(X)), 0.0)
    prediction = np.where(probability >= threshold, amount, 0.0)
    return prediction, probability


# Walk-forward CV for rainfall.
rain_cv_f1, rain_cv_mae, rain_cv_rmse, rain_cv_r2 = [], [], [], []
rain_persistence_f1 = []

for fold, (fit_idx, val_idx) in enumerate(tscv.split(train_sub), start=1):
    fold_train = train_sub.iloc[fit_idx]
    fold_val = train_sub.iloc[val_idx]

    fold_clf, fold_reg = fit_rain_models(fold_train)
    fold_pred, fold_prob = predict_rain(
        fold_clf, fold_reg, fold_val[rain_model_features], 0.5
    )

    actual_class = (
        fold_val["precipitation_sum"] >= RAIN_THRESHOLD
    ).astype(int)
    predicted_class = (fold_prob >= 0.5).astype(int)

    rain_cv_f1.append(f1_score(
        actual_class, predicted_class, zero_division=0
    ))
    mae, rmse, r2 = regression_metrics(
        fold_val["precipitation_sum"], fold_pred
    )
    rain_cv_mae.append(mae)
    rain_cv_rmse.append(rmse)
    rain_cv_r2.append(r2)

    persistence_class = (
        fold_val["precipitation_sum_lag_1"] >= RAIN_THRESHOLD
    ).astype(int)
    rain_persistence_f1.append(f1_score(
        actual_class, persistence_class, zero_division=0
    ))

cv_results.append({
    "Target": "precipitation_sum",
    "Model": "Two Stage RF",
    "F1_mean": np.mean(rain_cv_f1),
    "F1_std": np.std(rain_cv_f1, ddof=1),
    "MAE_mean": np.mean(rain_cv_mae),
    "MAE_std": np.std(rain_cv_mae, ddof=1),
    "RMSE_mean": np.mean(rain_cv_rmse),
    "RMSE_std": np.std(rain_cv_rmse, ddof=1),
    "R2_mean": np.mean(rain_cv_r2),
    "R2_std": np.std(rain_cv_r2, ddof=1),
})
cv_results.append({
    "Target": "precipitation_sum",
    "Model": "Persistence",
    "F1_mean": np.mean(rain_persistence_f1),
    "F1_std": np.std(rain_persistence_f1, ddof=1),
})

print(
    f"Rain CV F1: {np.mean(rain_cv_f1):.4f} "
    f"± {np.std(rain_cv_f1, ddof=1):.4f}"
)

# Fit on train_sub; tune threshold using validation F1 only.
rain_clf_sub, rain_reg_sub = fit_rain_models(train_sub)
val_probability = rain_clf_sub.predict_proba(
    val_df[rain_model_features]
)[:, 1]
val_actual_class = (
    val_df["precipitation_sum"] >= RAIN_THRESHOLD
).astype(int)

best_threshold, best_f1 = 0.5, -1.0
for threshold in np.arange(0.10, 0.91, 0.01):
    pred_class = (val_probability >= threshold).astype(int)
    score = f1_score(val_actual_class, pred_class, zero_division=0)
    if score > best_f1:
        best_f1, best_threshold = score, threshold

print("Selected rainfall threshold:", round(best_threshold, 2))
print("Validation rainfall F1:", round(best_f1, 4))

val_rain_pred, _ = predict_rain(
    rain_clf_sub, rain_reg_sub,
    val_df[rain_model_features], best_threshold
)
v_mae, v_rmse, v_r2 = regression_metrics(
    val_df["precipitation_sum"], val_rain_pred
)
validation_results.append({
    "Target": "precipitation_sum",
    "Model": "Two Stage RF",
    "MAE": v_mae, "RMSE": v_rmse, "R2": v_r2, "F1": best_f1,
})

val_persistence = val_df["precipitation_sum_lag_1"]
p_mae, p_rmse, p_r2 = regression_metrics(
    val_df["precipitation_sum"], val_persistence
)
validation_results.append({
    "Target": "precipitation_sum",
    "Model": "Persistence",
    "MAE": p_mae, "RMSE": p_rmse, "R2": p_r2,
})

# Refit on train_full, then evaluate test exactly once.
rain_clf_final, rain_reg_final = fit_rain_models(train_full)
test_rain_pred, test_rain_prob = predict_rain(
    rain_clf_final, rain_reg_final,
    test_df[rain_model_features], best_threshold
)

test_actual_class = (
    test_df["precipitation_sum"] >= RAIN_THRESHOLD
).astype(int)
test_pred_class = (test_rain_prob >= best_threshold).astype(int)

test_accuracy = accuracy_score(test_actual_class, test_pred_class)
test_precision = precision_score(
    test_actual_class, test_pred_class, zero_division=0
)
test_recall = recall_score(
    test_actual_class, test_pred_class, zero_division=0
)
test_f1 = f1_score(
    test_actual_class, test_pred_class, zero_division=0
)

print("\nRain classification TEST:")
print("Accuracy :", test_accuracy)
print("Precision:", test_precision)
print("Recall   :", test_recall)
print("F1       :", test_f1)

r_mae, r_rmse, r_r2 = regression_metrics(
    test_df["precipitation_sum"], test_rain_pred
)
test_results.append({
    "Target": "precipitation_sum",
    "Model": "Two Stage RF",
    "MAE": r_mae, "RMSE": r_rmse, "R2": r_r2, "F1": test_f1,
})

rain_persistence_test = test_df["precipitation_sum_lag_1"]
p_mae, p_rmse, p_r2 = regression_metrics(
    test_df["precipitation_sum"], rain_persistence_test
)
test_results.append({
    "Target": "precipitation_sum",
    "Model": "Persistence",
    "MAE": p_mae, "RMSE": p_rmse, "R2": p_r2,
})

rainy_mask = test_df["precipitation_sum"] >= RAIN_THRESHOLD
if rainy_mask.any():
    rainy_mae = mean_absolute_error(
        test_df.loc[rainy_mask, "precipitation_sum"],
        test_rain_pred[rainy_mask.to_numpy()],
    )
    print("MAE on actual rainy days:", rainy_mae)

joblib.dump({
    "classifier": rain_clf_final,
    "regressor": rain_reg_final,
    "features": rain_model_features,
    "target": "precipitation_sum",
    "rain_threshold": RAIN_THRESHOLD,
    "classification_threshold": float(best_threshold),
    "nwp_features": nwp_features,
    "nwp_source": "Open-Meteo Previous Runs API",
    "lead_time": "previous_day1 (24 hours)",
}, MODELS_DIR / "precipitation_sum_nwp_model.pkl")


# ============================================================
# 11. SAVE RESULTS AND PRINT FULL TABLES
# ============================================================

validation_df = pd.DataFrame(validation_results)
test_results_df = pd.DataFrame(test_results)
cv_df = pd.DataFrame(cv_results)

validation_df.to_csv(VALIDATION_RESULTS_PATH, index=False)
test_results_df.to_csv(TEST_RESULTS_PATH, index=False)
cv_df.to_csv(CV_RESULTS_PATH, index=False)

print("\n" + "=" * 75)
print("MODEL COMPARISON - TEST")
print("=" * 75)
print(test_results_df.to_string(index=False))

print("\n" + "=" * 75)
print("VALIDATION RESULTS")
print("=" * 75)
print(validation_df.to_string(index=False))

print("\n" + "=" * 75)
print("TIME SERIES CROSS-VALIDATION (MEAN ± STD)")
print("=" * 75)
print(cv_df.to_string(index=False))

print("\nSaved files:")
print("Test:", TEST_RESULTS_PATH)
print("Validation:", VALIDATION_RESULTS_PATH)
print("CV:", CV_RESULTS_PATH)
print("Common dates:", DATES_PATH)
print("Hourly NWP cache:", NWP_CACHE_PATH)
print("Daily NWP:", NWP_DAILY_PATH)
print("Models:", MODELS_DIR)
print("\nTRAINING COMPLETED.")