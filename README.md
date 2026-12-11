# Weather Analytics Dashboard

An end-to-end weather analytics project focused on **Amman, Jordan**,
combining historical weather data, exploratory data analysis (EDA),
machine-learning evaluation, and an interactive web dashboard.

## Project Overview

The project brings together a data pipeline and a web application to
explore historical weather conditions, compare prediction approaches,
and view current weather and forecast information.

### Main capabilities

-   Historical weather data collection and storage.
-   Data cleaning, validation, and aggregation.
-   Exploratory analysis across daily, monthly, yearly, and seasonal
    views.
-   Interactive visualizations and a web dashboard.
-   Machine-learning experiments for temperature, precipitation,
    humidity, and wind.
-   Comparison of models using Numerical Weather Prediction (NWP) inputs
    and historical-only (No-NWP) inputs.
-   Live weather conditions and forecast views through the Open-Meteo
    API.

## Data Coverage

The local SQLite database contains **4,345 daily records**, covering:

-   **Start date:** 2015-01-01
-   **Latest date in the documented dataset:** 2026-11-23

The 2026 data is partial (year-to-date through November 23) and should
not be interpreted as a complete calendar year.

## Technology Stack

  -----------------------------------------------------------------------
  Area                                Technologies
  ----------------------------------- -----------------------------------
  Backend API                         Python, FastAPI

  Database                            SQLite

  Data analysis                       Python, Pandas, NumPy

  Machine learning                    Scikit-learn, XGBoost (where used
                                      by the saved models)

  Frontend                            React, Vite, JavaScript

  Visualization                       Recharts / Plotly (depending on the
                                      analysis component)

  Weather data                        Open-Meteo API

  Model artifacts                     Pickle (`.pkl`)
  -----------------------------------------------------------------------

> The exact packages and versions are defined by the project's
> dependency files.

## Repository Structure

``` text
Weather analysis/
├── backend/
│   ├── analytics.py
│   ├── database.py
│   ├── main.py
│   └── ml_service.py
├── data/
│   ├── aggregated/
│   ├── processed/
│   ├── raw/
│   └── weather.db
├── frontend/
│   ├── public/
│   ├── src/
│   ├── package.json
│   └── vite.config.js
├── models/
│   └── no_nwp_fair/
├── SCR/
│   ├── machine_learning/
│   ├── visualization/
│   ├── collect_data.py
│   └── database.py
├── requirements.txt
└── README.md
```

Some generated files and local environment folders (for example `.venv`
and `node_modules`) are intentionally not listed.

## Dashboard Sections

The dashboard is organized into nine main sections:

1.  **Overview** --- summary of the weather dataset and key indicators.
2.  **Live Weather** --- current conditions, hourly outlook, and a
    seven-day forecast view.
3.  **Temperature** --- temperature trends and related statistics.
4.  **Rainfall** --- precipitation patterns and summaries.
5.  **Wind & Humidity** --- wind and humidity analysis.
6.  **Historical Data** --- exploration of the historical records.
7.  **Machine Learning** --- prediction outputs from the project's ML
    service.
8.  **Model Performance** --- evaluation metrics for trained models.
9.  **NWP vs No-NWP** --- comparison of the two modeling tracks.

## Machine-Learning Approach

The project evaluates weather prediction models for these targets:

-   Mean, maximum, and minimum temperature
-   Precipitation
-   Mean relative humidity
-   Maximum wind speed

Two modeling tracks are maintained:

### NWP track

Uses numerical weather prediction features as model inputs.

### No-NWP fair track

Uses historical observations only, including lagged and rolling
features. This track is useful for assessing what can be predicted
without NWP inputs.

### Selected historical evaluation results

The following are recorded evaluation results from the project's
model-comparison outputs. MAE and RMSE are in the target's units.

  ---------------------------------------------------------------------------
  Target          NWP model             NWP MAE No-NWP fair   No-NWP fair MAE
                                                model        
  --------------- ------------ ---------------- ------------ ----------------
  Mean            XGBoost             0.4747 °C Linear              1.2652 °C
  temperature                                   Regression   

  Maximum         XGBoost             0.5798 °C Linear              1.6794 °C
  temperature                                   Regression   

  Minimum         Linear              0.6420 °C Linear              1.1014 °C
  temperature     Regression                    Regression   

  Maximum wind    Linear            2.0414 km/h Linear            3.1763 km/h
  speed           Regression                    Regression   

  Mean relative   XGBoost                3.4742 Linear                 9.9948
  humidity                           percentage Regression         percentage
                                         points                        points

  Precipitation   Two-Stage           0.3598 mm Two-Stage           0.6216 mm
                  Random                        Random       
                  Forest                        Forest       
  ---------------------------------------------------------------------------

These are historical test/evaluation metrics, not guarantees of future
forecast accuracy. Comparisons should be interpreted in the context of
each target, its units, and the evaluation protocol.

## Historical Climate Highlights

Seasonal summaries across the full historical dataset show:

  Season     Mean temperature   Total precipitation   Mean wind speed
  -------- ------------------ --------------------- -----------------
  Winter              8.46 °C            2,087.3 mm        18.83 km/h
  Spring             16.13 °C            1,032.9 mm        20.34 km/h
  Summer             25.14 °C               11.0 mm        20.13 km/h
  Autumn             19.62 °C              500.5 mm        16.47 km/h

These figures summarize the full historical period represented in the
database, not only 2026.

## Running the Project Locally

### 1. Backend

From the project root, activate the Python virtual environment and start
FastAPI:

``` powershell
cd "C:\Users\<YourUser>\Desktop\Weather analysis"
.\.venv\Scripts\Activate.ps1
uvicorn backend.main:app --reload
```

The backend is expected to be available at:

``` text
http://127.0.0.1:8000
```

### 2. Frontend

Open a second terminal:

``` powershell
cd "C:\Users\<YourUser>\Desktop\Weather analysis\frontend"
npm install
npm run dev
```

Open the local URL printed by Vite, commonly:

``` text
http://localhost:5173
```

### 3. Existing data and model files

The application uses the SQLite database at `data/weather.db` and saved
model artifacts under `models/`. Keep these paths and filenames
unchanged unless the corresponding backend configuration is updated.

## API and Data Notes

-   The backend exposes the dashboard's data and analytics through
    FastAPI endpoints.
-   Analytics endpoints include monthly climate profiles, seasonal
    statistics, year-month heatmaps, and weather correlations.
-   Live weather information is sourced separately from the historical
    SQLite dataset.
-   The project's ML service loads saved model artifacts and uses the
    latest available historical record for its prediction workflow.
-   A model-based prediction and an external provider's live forecast
    are different products; their source should always be identified
    clearly.

## Limitations and Responsible Interpretation

-   Historical patterns do not guarantee future weather.
-   The 2026 dataset ends on November 23, 2026, so 2026 annual
    statistics are year-to-date.
-   No-NWP wind performance is comparatively weak in the recorded
    evaluation and should be interpreted cautiously.
-   Live weather views depend on the availability and response of the
    external weather API.
-   Model performance can change when the training data, features, or
    evaluation period changes.

## Future Improvements

-   Automate scheduled historical data updates.
-   Monitor prediction errors as new observations become available.
-   Improve weaker model targets, particularly wind speed without NWP
    features.
-   Add prediction uncertainty and model explainability.
-   Expand the dashboard to additional locations.
-   Add reproducible experiment tracking and automated tests.

## Author

**Weather Analytics Dashboard**\
A personal data analytics and machine-learning project focused on
weather data for Amman, Jordan.

------------------------------------------------------------------------

*If you use or adapt this project, please retain clear attribution for
external data providers and document any changes to the data or model
pipeline.*
## Dashboard Preview

![Weather Analytics Dashboard](frontend/image.png)

