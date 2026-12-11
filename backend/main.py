import csv
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from backend.database import (
    get_all_weather,
    get_weather_summary,
    get_yearly_statistics,
    get_monthly_statistics,
    get_weekday_statistics,
)

from backend.analytics import (
    get_monthly_climate_profile,
    get_seasonal_statistics,
    get_year_month_heatmap,
    get_weather_correlations,
)

from backend.ml_service import predict_latest


# =====================================
# PROJECT PATHS
# =====================================

BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "processed"

NO_NWP_FILE = PROCESSED_DIR / "model_comparison_no_nwp_fair.csv"
NWP_FILE = PROCESSED_DIR / "model_comparison_nwp.csv"


# =====================================
# FASTAPI APPLICATION
# =====================================

app = FastAPI(
    title="Weather Analytics API",
    description="Backend API for Weather Analytics Dashboard",
    version="4.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =====================================
# CSV READER
# =====================================

def read_csv_file(file_path):

    if not file_path.exists():
        raise HTTPException(
            status_code=404,
            detail=f"File not found: {file_path.name}"
        )

    try:
        with open(
            file_path,
            "r",
            encoding="utf-8-sig",
            newline=""
        ) as file:

            reader = csv.DictReader(file)
            return list(reader)

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Error reading {file_path.name}: {str(error)}"
        )


def convert_number(value):

    if value is None or value.strip() == "":
        return None

    try:
        return float(value)

    except ValueError:
        return value


def process_model_rows(rows):

    processed = []

    for row in rows:

        item = {}

        for key, value in row.items():
            item[key] = convert_number(value)

        processed.append(item)

    return processed


# =====================================
# GENERAL API
# =====================================

@app.get("/")
def home():

    return {
        "project": "Weather Analytics",
        "message": "API is running successfully",
        "status": "success"
    }


@app.get("/api/health")
def health():

    return {
        "status": "healthy",
        "project": "Weather Analytics"
    }


# =====================================
# WEATHER DATABASE API
# =====================================

@app.get("/api/weather")
def weather_data():

    data = get_all_weather()

    return {
        "status": "success",
        "total_records": len(data),
        "data": data
    }


@app.get("/api/weather/summary")
def weather_summary():

    summary = get_weather_summary()

    return {
        "status": "success",
        "data": summary
    }


# =====================================
# BASIC STATISTICS API
# =====================================

@app.get("/api/statistics/yearly")
def yearly_statistics():

    data = get_yearly_statistics()

    return {
        "status": "success",
        "total_years": len(data),
        "data": data
    }


@app.get("/api/statistics/monthly")
def monthly_statistics(year: int = None):

    if year is not None and (year < 2015 or year > 2100):
        raise HTTPException(
            status_code=400,
            detail="Invalid year"
        )

    data = get_monthly_statistics(year)

    return {
        "status": "success",
        "year": year,
        "total_records": len(data),
        "data": data
    }


@app.get("/api/statistics/weekday")
def weekday_statistics():

    data = get_weekday_statistics()

    return {
        "status": "success",
        "total_days": len(data),
        "data": data
    }


# =====================================
# ADVANCED ANALYTICS API
# =====================================

@app.get("/api/analytics/monthly-profile")
def monthly_climate_profile():

    data = get_monthly_climate_profile()

    return {
        "status": "success",
        "total_months": len(data),
        "data": data
    }


@app.get("/api/analytics/seasonal")
def seasonal_analysis():

    data = get_seasonal_statistics()

    return {
        "status": "success",
        "total_seasons": len(data),
        "data": data
    }


@app.get("/api/analytics/heatmap")
def heatmap_analysis(
    metric: str = "temperature_2m_mean"
):

    try:
        data = get_year_month_heatmap(metric)

        return {
            "status": "success",
            **data
        }

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


@app.get("/api/analytics/correlation")
def correlation_analysis():

    data = get_weather_correlations()

    return {
        "status": "success",
        "data": data
    }


# =====================================
# MACHINE LEARNING API
# =====================================

@app.get("/api/models/no-nwp")
def no_nwp_results():

    rows = read_csv_file(NO_NWP_FILE)
    data = process_model_rows(rows)

    return {
        "status": "success",
        "source": "Historical Weather Data - No NWP",
        "total_records": len(data),
        "data": data
    }


@app.get("/api/models/nwp")
def nwp_results():

    rows = read_csv_file(NWP_FILE)
    data = process_model_rows(rows)

    return {
        "status": "success",
        "source": "Numerical Weather Prediction - NWP",
        "total_records": len(data),
        "data": data
    }


# =====================================
# NWP VS NO-NWP COMPARISON
# =====================================

@app.get("/api/models/comparison")
def model_comparison():

    no_nwp_rows = process_model_rows(
        read_csv_file(NO_NWP_FILE)
    )

    nwp_rows = process_model_rows(
        read_csv_file(NWP_FILE)
    )

    return {
        "status": "success",
        "no_nwp": no_nwp_rows,
        "nwp": nwp_rows
    }


# =====================================
# MACHINE LEARNING PREDICTIONS
# =====================================

@app.get("/api/ml/predict")
def get_ml_predictions():

    try:
        return predict_latest()

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=str(error)
        )