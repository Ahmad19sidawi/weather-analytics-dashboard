#python
# WEATHER ANALYTICS - NO NWP / FAIR COMPARISON
# Historical weather features only.
# Uses exactly the same dates and chronological split as NWP.

import numpy as np
import pandas as pd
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
    ExtraTreesRegressor
)
from sklearn.model_selection import TimeSeriesSplit
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score,
    accuracy_score,
    precision_score,
    recall_score,
    f1_score
)
from xgboost import XGBRegressor


# -------------------- CONFIG --------------------

try:
    BASE_DIR = Path(__file__).resolve().parents[2]
except NameError:
    BASE_DIR = Path.cwd()

DATA_PATH = BASE_DIR / "data" / "processed" / "weather_cleaned.csv"
COMMON_DATES_PATH = BASE_DIR / "data" / "processed" / "nwp_model_dates.csv"

RESULTS_DIR = BASE_DIR / "data" / "processed"
MODELS_DIR = BASE_DIR / "models" / "no_nwp_fair"

RESULTS_DIR.mkdir(parents=True, exist_ok=True)
MODELS_DIR.mkdir(parents=True, exist_ok=True)

TARGETS = [
    "temperature_2m_mean",
    "temperature_2m_max",
    "temperature_2m_min",
    "precipitation_sum",
    "wind_speed_10m_max",
    "relative_humidity_2m_mean"
]

REG_TARGETS = [
    x for x in TARGETS if x != "precipitation_sum"
]

RANDOM_STATE = 42
RAIN_THRESHOLD = 0.1
N_LAGS = 7
N_SPLITS = 5

CLIP_RANGES = {
    "temperature_2m_mean": (-50, 60),
    "temperature_2m_max": (-50, 60),
    "temperature_2m_min": (-50, 60),
    "precipitation_sum": (0, np.inf),
    "wind_speed_10m_max": (0, np.inf),
    "relative_humidity_2m_mean": (0, 100),
}


# -------------------- LOAD DATA --------------------

print("[1/9] Loading observed weather data...")

weather = pd.read_csv(DATA_PATH)

weather["time"] = pd.to_datetime(
    weather["time"]
).dt.normalize()

weather = (
    weather.sort_values("time")
    .drop_duplicates("time")
    .reset_index(drop=True)
)

missing = [
    c for c in ["time"] + TARGETS
    if c not in weather.columns
]

if missing:
    raise ValueError(
        f"Missing columns in weather_cleaned.csv: {missing}"
    )

df = weather.copy()


# -------------------- FEATURE ENGINEERING --------------------

print("[2/9] Creating historical-only features...")

lag_features = []

for target in TARGETS:
    for lag in range(1, N_LAGS + 1):

        name = f"{target}_lag_{lag}"

        df[name] = df[target].shift(lag)

        lag_features.append(name)


# Rain features

prev_rain = df["precipitation_sum"].shift(1)

rain_features = []

for window in (3, 7, 14):

    name = f"rain_sum_last_{window}_days"

    df[name] = prev_rain.rolling(window).sum()

    rain_features.append(name)


df["rainy_days_last_7"] = (
    (prev_rain >= RAIN_THRESHOLD)
    .astype(float)
    .rolling(7)
    .sum()
)

rain_features.append("rainy_days_last_7")


# Wind features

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
    "wind_change_3_day"
]


# Seasonal features

doy = df["time"].dt.day_of_year

df["day_sin"] = np.sin(
    2 * np.pi * doy / 365.25
)

df["day_cos"] = np.cos(
    2 * np.pi * doy / 365.25
)

df["month_sin"] = np.sin(
    2 * np.pi * df["time"].dt.month / 12
)

df["month_cos"] = np.cos(
    2 * np.pi * df["time"].dt.month / 12
)

seasonal_features = [
    "day_sin",
    "day_cos",
    "month_sin",
    "month_cos"
]


general_features = (
    lag_features
    + rain_features
    + seasonal_features
)

wind_model_features = list(
    dict.fromkeys(
        general_features + wind_extra_features
    )
)

rain_model_features = list(general_features)

print("General features:", len(general_features))
print("Wind features:", len(wind_model_features))
print("Rain features:", len(rain_model_features))


# -------------------- ALIGN COMMON DATES --------------------

print("[3/9] Aligning with NWP common dates...")

all_features = list(
    dict.fromkeys(
        general_features + wind_extra_features
    )
)

df = df.dropna(
    subset=all_features + TARGETS
).copy()


if not COMMON_DATES_PATH.exists():

    raise FileNotFoundError(
        f"{COMMON_DATES_PATH} not found. "
        "Run the NWP script first."
    )


common = pd.read_csv(COMMON_DATES_PATH)

if "time" not in common.columns:

    raise ValueError(
        "nwp_model_dates.csv must contain a 'time' column."
    )


common_dates = pd.DatetimeIndex(
    pd.to_datetime(common["time"])
    .dt.normalize()
    .unique()
).sort_values()


df["time"] = pd.to_datetime(
    df["time"]
).dt.normalize()

df = (
    df[df["time"].isin(common_dates)]
    .sort_values("time")
    .reset_index(drop=True)
)


missing_dates = common_dates.difference(
    pd.DatetimeIndex(df["time"])
)

if len(missing_dates):

    raise ValueError(
        f"{len(missing_dates)} NWP comparison dates "
        "are missing from no-NWP data. "
        f"Examples: {list(missing_dates[:5])}"
    )


if len(df) != len(common_dates):

    raise ValueError(
        "Duplicate or mismatched dates: "
        "no-NWP rows != common dates."
    )


print(
    "Comparison period:",
    df["time"].min().date(),
    "to",
    df["time"].max().date()
)

print("Comparison records:", len(df))


# -------------------- CHRONOLOGICAL SPLIT --------------------

print("[4/9] Applying identical chronological split...")

split = int(len(df) * 0.80)

train_full = df.iloc[:split].copy()

test_df = df.iloc[split:].copy()


val_split = int(len(train_full) * 0.80)

train_sub = train_full.iloc[:val_split].copy()

val_df = train_full.iloc[val_split:].copy()


counts = (
    len(train_sub),
    len(val_df),
    len(train_full),
    len(test_df)
)

print(
    "train_sub / validation / train_full / test:",
    counts
)

print(
    "Test period:",
    test_df["time"].min().date(),
    "to",
    test_df["time"].max().date()
)


if counts != (458, 115, 573, 144):

    raise ValueError(
        f"Split mismatch. Expected "
        f"(458, 115, 573, 144), got {counts}. "
        "Do not compare until dates/split match."
    )


# -------------------- MODEL DEFINITIONS --------------------

def make_pipe(estimator):

    return Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
        ("model", estimator)
    ])


def make_regressors():

    return {

        "Linear Regression": make_pipe(
            LinearRegression()
        ),

        "Random Forest": make_pipe(
            RandomForestRegressor(
                n_estimators=300,
                max_depth=12,
                min_samples_leaf=3,
                random_state=RANDOM_STATE,
                n_jobs=-1
            )
        ),

        "Extra Trees": make_pipe(
            ExtraTreesRegressor(
                n_estimators=300,
                max_depth=14,
                min_samples_leaf=3,
                random_state=RANDOM_STATE,
                n_jobs=-1
            )
        ),

        "XGBoost": make_pipe(
            XGBRegressor(
                n_estimators=400,
                learning_rate=0.03,
                max_depth=4,
                subsample=0.8,
                colsample_bytree=0.8,
                min_child_weight=3,
                reg_lambda=2.0,
                objective="reg:squarederror",
                random_state=RANDOM_STATE,
                n_jobs=-1
            )
        )
    }


def metrics(y, pred):

    return (
        mean_absolute_error(y, pred),
        np.sqrt(mean_squared_error(y, pred)),
        r2_score(y, pred)
    )


def clip_pred(target, pred):

    lo, hi = CLIP_RANGES[target]

    return np.clip(pred, lo, hi)


validation_results = []
test_results = []
cv_results = []
prediction_rows = []

tscv = TimeSeriesSplit(
    n_splits=N_SPLITS
)


# -------------------- REGRESSION + CV --------------------

print(
    "[5/9] Running regression models and walk-forward CV..."
)

for target in REG_TARGETS:

    print("\n" + "=" * 60)

    print("TARGET:", target)

    feature_cols = (
        wind_model_features
        if target == "wind_speed_10m_max"
        else general_features
    )

    models = make_regressors()

    scores = {
        name: {
            "MAE": [],
            "RMSE": [],
            "R2": []
        }
        for name in list(models) + ["Persistence"]
    }


    # Walk-forward cross validation

    for train_idx, val_idx in tscv.split(train_sub):

        fold_train = train_sub.iloc[train_idx]

        fold_val = train_sub.iloc[val_idx]


        for name, base_model in models.items():

            model = clone(base_model)

            model.fit(
                fold_train[feature_cols],
                fold_train[target]
            )

            pred = clip_pred(
                target,
                model.predict(fold_val[feature_cols])
            )

            mae, rmse, r2 = metrics(
                fold_val[target],
                pred
            )

            scores[name]["MAE"].append(mae)

            scores[name]["RMSE"].append(rmse)

            scores[name]["R2"].append(r2)


        # Persistence baseline

        pred_persist = fold_val[
            f"{target}_lag_1"
        ]

        mae, rmse, r2 = metrics(
            fold_val[target],
            pred_persist
        )

        scores["Persistence"]["MAE"].append(mae)

        scores["Persistence"]["RMSE"].append(rmse)

        scores["Persistence"]["R2"].append(r2)


    # Save CV results

    for name, m in scores.items():

        cv_results.append({

            "Target": target,

            "Model": name,

            "MAE_mean": np.mean(m["MAE"]),

            "MAE_std": np.std(
                m["MAE"],
                ddof=1
            ),

            "RMSE_mean": np.mean(m["RMSE"]),

            "RMSE_std": np.std(
                m["RMSE"],
                ddof=1
            ),

            "R2_mean": np.mean(m["R2"]),

            "R2_std": np.std(
                m["R2"],
                ddof=1
            )
        })


        print(
            f"CV {name}: "
            f"MAE={np.mean(m['MAE']):.4f} "
            f"+/- {np.std(m['MAE'], ddof=1):.4f}"
        )


    # Validation persistence

    mae, rmse, r2 = metrics(
        val_df[target],
        val_df[f"{target}_lag_1"]
    )

    validation_results.append({

        "Target": target,

        "Model": "Persistence",

        "MAE": mae,

        "RMSE": rmse,

        "R2": r2
    })


    # Select best model using validation MAE

    best_name = None

    best_mae = np.inf


    for name, base_model in models.items():

        model = clone(base_model)

        model.fit(
            train_sub[feature_cols],
            train_sub[target]
        )

        pred = clip_pred(
            target,
            model.predict(val_df[feature_cols])
        )

        mae, rmse, r2 = metrics(
            val_df[target],
            pred
        )

        validation_results.append({

            "Target": target,

            "Model": name,

            "MAE": mae,

            "RMSE": rmse,

            "R2": r2
        })


        print(
            f"Validation {name}: "
            f"MAE={mae:.4f}, "
            f"RMSE={rmse:.4f}, "
            f"R2={r2:.4f}"
        )


        if mae < best_mae:

            best_name = name

            best_mae = mae


    print(
        "Selected on validation:",
        best_name
    )


    # Train final model on train_full

    final_model = clone(
        models[best_name]
    )

    final_model.fit(
        train_full[feature_cols],
        train_full[target]
    )


    # Test evaluation

    test_pred = clip_pred(
        target,
        final_model.predict(
            test_df[feature_cols]
        )
    )

    mae, rmse, r2 = metrics(
        test_df[target],
        test_pred
    )

    test_results.append({

        "Target": target,

        "Model": best_name,

        "MAE": mae,

        "RMSE": rmse,

        "R2": r2
    })


    # Persistence test baseline

    p_mae, p_rmse, p_r2 = metrics(
        test_df[target],
        test_df[f"{target}_lag_1"]
    )

    test_results.append({

        "Target": target,

        "Model": "Persistence",

        "MAE": p_mae,

        "RMSE": p_rmse,

        "R2": p_r2
    })


    # Save predictions

    for date, actual, predicted in zip(
        test_df["time"],
        test_df[target],
        test_pred
    ):

        prediction_rows.append({

            "time": date,

            "Target": target,

            "Actual": actual,

            "Predicted": predicted
        })


    # Save model

    joblib.dump({

        "model": final_model,

        "features": feature_cols,

        "target": target,

        "model_name": best_name,

        "data_source": "Historical observed weather only",

        "nwp_features": []

    }, MODELS_DIR / f"{target}_no_nwp_fair_model.pkl")


# -------------------- RAINFALL TWO-STAGE MODEL --------------------

print(
    "\n[6/9] Rainfall two-stage model..."
)


def make_rain_classifier():

    return make_pipe(
        RandomForestClassifier(
            n_estimators=400,
            max_depth=12,
            min_samples_leaf=3,
            class_weight="balanced_subsample",
            random_state=RANDOM_STATE,
            n_jobs=-1
        )
    )


def make_rain_regressor():

    return make_pipe(
        RandomForestRegressor(
            n_estimators=300,
            max_depth=12,
            min_samples_leaf=3,
            random_state=RANDOM_STATE,
            n_jobs=-1
        )
    )


def fit_rain(data):

    X = data[rain_model_features]

    y_class = (
        data["precipitation_sum"] >= RAIN_THRESHOLD
    ).astype(int)

    clf = make_rain_classifier()

    clf.fit(X, y_class)


    rainy = data[
        data["precipitation_sum"] >= RAIN_THRESHOLD
    ]

    if rainy.empty:

        raise ValueError(
            "No rainy samples in this training fold."
        )


    reg = make_rain_regressor()

    reg.fit(
        rainy[rain_model_features],
        np.log1p(
            rainy["precipitation_sum"]
        )
    )

    return clf, reg


def predict_rain(
    clf,
    reg,
    X,
    threshold
):

    proba = clf.predict_proba(X)[:, 1]

    amount = np.maximum(
        np.expm1(reg.predict(X)),
        0
    )

    return np.where(
        proba >= threshold,
        amount,
        0
    ), proba


# Rain CV

rain_cv_f1 = []
rain_cv_mae = []
rain_cv_rmse = []
rain_cv_r2 = []

rain_persist_f1 = []


for train_idx, val_idx in tscv.split(train_sub):

    fold_train = train_sub.iloc[train_idx]

    fold_val = train_sub.iloc[val_idx]


    clf_fold, reg_fold = fit_rain(
        fold_train
    )


    pred, proba = predict_rain(
        clf_fold,
        reg_fold,
        fold_val[rain_model_features],
        0.5
    )


    actual_cls = (
        fold_val["precipitation_sum"] >= RAIN_THRESHOLD
    ).astype(int)

    predicted_cls = (
        proba >= 0.5
    ).astype(int)


    rain_cv_f1.append(
        f1_score(
            actual_cls,
            predicted_cls,
            zero_division=0
        )
    )


    mae, rmse, r2 = metrics(
        fold_val["precipitation_sum"],
        pred
    )

    rain_cv_mae.append(mae)

    rain_cv_rmse.append(rmse)

    rain_cv_r2.append(r2)


    persist_cls = (
        fold_val["precipitation_sum_lag_1"]
        >= RAIN_THRESHOLD
    ).astype(int)


    rain_persist_f1.append(
        f1_score(
            actual_cls,
            persist_cls,
            zero_division=0
        )
    )


cv_results.append({

    "Target": "precipitation_sum",

    "Model": "Two Stage RF",

    "F1_mean": np.mean(rain_cv_f1),

    "F1_std": np.std(
        rain_cv_f1,
        ddof=1
    ),

    "MAE_mean": np.mean(rain_cv_mae),

    "MAE_std": np.std(
        rain_cv_mae,
        ddof=1
    ),

    "RMSE_mean": np.mean(rain_cv_rmse),

    "RMSE_std": np.std(
        rain_cv_rmse,
        ddof=1
    ),

    "R2_mean": np.mean(rain_cv_r2),

    "R2_std": np.std(
        rain_cv_r2,
        ddof=1
    )
})


cv_results.append({

    "Target": "precipitation_sum",

    "Model": "Persistence",

    "F1_mean": np.mean(rain_persist_f1),

    "F1_std": np.std(
        rain_persist_f1,
        ddof=1
    )
})


# Train rain model on train_sub

clf_sub, reg_sub = fit_rain(
    train_sub
)


# Tune threshold using validation

val_proba = clf_sub.predict_proba(
    val_df[rain_model_features]
)[:, 1]


val_actual_cls = (
    val_df["precipitation_sum"] >= RAIN_THRESHOLD
).astype(int)


best_threshold = 0.5

best_f1 = -1


for threshold in np.arange(
    0.10,
    0.91,
    0.01
):

    score = f1_score(
        val_actual_cls,
        (val_proba >= threshold).astype(int),
        zero_division=0
    )

    if score > best_f1:

        best_threshold = threshold

        best_f1 = score


val_rain_pred, _ = predict_rain(
    clf_sub,
    reg_sub,
    val_df[rain_model_features],
    best_threshold
)


mae, rmse, r2 = metrics(
    val_df["precipitation_sum"],
    val_rain_pred
)


validation_results.append({

    "Target": "precipitation_sum",

    "Model": "Two Stage RF",

    "MAE": mae,

    "RMSE": rmse,

    "R2": r2,

    "F1": best_f1
})


# Persistence validation

p_mae, p_rmse, p_r2 = metrics(
    val_df["precipitation_sum"],
    val_df["precipitation_sum_lag_1"]
)


validation_results.append({

    "Target": "precipitation_sum",

    "Model": "Persistence",

    "MAE": p_mae,

    "RMSE": p_rmse,

    "R2": p_r2
})


# Final rain model

clf_final, reg_final = fit_rain(
    train_full
)


test_rain_pred, test_proba = predict_rain(
    clf_final,
    reg_final,
    test_df[rain_model_features],
    best_threshold
)


test_actual_cls = (
    test_df["precipitation_sum"] >= RAIN_THRESHOLD
).astype(int)

test_pred_cls = (
    test_proba >= best_threshold
).astype(int)


rain_accuracy = accuracy_score(
    test_actual_cls,
    test_pred_cls
)

rain_precision = precision_score(
    test_actual_cls,
    test_pred_cls,
    zero_division=0
)

rain_recall = recall_score(
    test_actual_cls,
    test_pred_cls,
    zero_division=0
)

rain_f1 = f1_score(
    test_actual_cls,
    test_pred_cls,
    zero_division=0
)


rain_mae, rain_rmse, rain_r2 = metrics(
    test_df["precipitation_sum"],
    test_rain_pred
)


test_results.append({

    "Target": "precipitation_sum",

    "Model": "Two Stage RF",

    "MAE": rain_mae,

    "RMSE": rain_rmse,

    "R2": rain_r2,

    "F1": rain_f1,

    "Accuracy": rain_accuracy,

    "Precision": rain_precision,

    "Recall": rain_recall
})


# Rain persistence test

p_mae, p_rmse, p_r2 = metrics(
    test_df["precipitation_sum"],
    test_df["precipitation_sum_lag_1"]
)


test_results.append({

    "Target": "precipitation_sum",

    "Model": "Persistence",

    "MAE": p_mae,

    "RMSE": p_rmse,

    "R2": p_r2
})


rainy_mask = (
    test_df["precipitation_sum"] >= RAIN_THRESHOLD
)


if rainy_mask.any():

    print(
        "Rain MAE on actual rainy days:",
        mean_absolute_error(
            test_df.loc[
                rainy_mask,
                "precipitation_sum"
            ],
            test_rain_pred[
                rainy_mask.to_numpy()
            ]
        )
    )


for date, actual, predicted in zip(
    test_df["time"],
    test_df["precipitation_sum"],
    test_rain_pred
):

    prediction_rows.append({

        "time": date,

        "Target": "precipitation_sum",

        "Actual": actual,

        "Predicted": predicted
    })


joblib.dump({

    "classifier": clf_final,

    "regressor": reg_final,

    "features": rain_model_features,

    "target": "precipitation_sum",

    "rain_threshold": RAIN_THRESHOLD,

    "classification_threshold": float(best_threshold),

    "data_source": "Historical observed weather only",

    "nwp_features": []

}, MODELS_DIR / "precipitation_sum_no_nwp_fair_model.pkl")


print(
    "Rain threshold:",
    round(best_threshold, 2)
)

print(
    "Rain test Accuracy / Precision / Recall / F1:",
    rain_accuracy,
    rain_precision,
    rain_recall,
    rain_f1
)


# -------------------- SAVE OUTPUTS --------------------

print(
    "\n[7/9] Saving result files..."
)


test_results_df = pd.DataFrame(
    test_results
)

validation_df = pd.DataFrame(
    validation_results
)

cv_df = pd.DataFrame(
    cv_results
)

predictions_df = pd.DataFrame(
    prediction_rows
)


test_results_df.to_csv(
    RESULTS_DIR / "model_comparison_no_nwp_fair.csv",
    index=False
)

validation_df.to_csv(
    RESULTS_DIR / "validation_results_no_nwp_fair.csv",
    index=False
)

cv_df.to_csv(
    RESULTS_DIR / "model_cv_results_no_nwp_fair.csv",
    index=False
)

predictions_df.to_csv(
    RESULTS_DIR / "test_predictions_no_nwp_fair.csv",
    index=False
)


# Save comparison dates and split labels

split_labels = (
    ["train_sub"] * len(train_sub)
    + ["validation"] * len(val_df)
    + ["test"] * len(test_df)
)


pd.DataFrame({

    "time": df["time"],

    "split": split_labels

}).to_csv(
    RESULTS_DIR / "no_nwp_fair_comparison_dates.csv",
    index=False
)


# -------------------- FINAL RESULTS --------------------

print(
    "\n[8/9] FINAL TEST RESULTS"
)

print(
    test_results_df.to_string(index=False)
)


print(
    "\n[9/9] COMPLETED"
)

print(
    "Test results:",
    RESULTS_DIR / "model_comparison_no_nwp_fair.csv"
)

print(
    "Validation results:",
    RESULTS_DIR / "validation_results_no_nwp_fair.csv"
)

print(
    "CV results:",
    RESULTS_DIR / "model_cv_results_no_nwp_fair.csv"
)

print(
    "Predictions:",
    RESULTS_DIR / "test_predictions_no_nwp_fair.csv"
)

print(
    "Models:",
    MODELS_DIR
)

print(
    "\nNo NWP features were used. "
    "Comparison dates/split were strictly checked."
)
