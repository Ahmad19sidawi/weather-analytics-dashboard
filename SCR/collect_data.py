import sqlite3
from pathlib import Path
from datetime import timedelta
from zoneinfo import ZoneInfo

import requests
import pandas as pd


# =====================================================
# PROJECT CONFIGURATION
# =====================================================

BASE_DIR = Path(__file__).resolve().parent.parent

DB_PATH = BASE_DIR / "data" / "weather.db"

RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
AGGREGATED_DIR = BASE_DIR / "data" / "aggregated"

API_URL = "https://archive-api.open-meteo.com/v1/archive"

CITY = "Amman"
LATITUDE = 31.9539
LONGITUDE = 35.9106

TIMEZONE = "Asia/Amman"

START_DATE = "2026-01-01"

# Archive data may have a few days of publication delay.
LOCAL_TODAY = pd.Timestamp.now(
    tz=ZoneInfo(TIMEZONE)
).date()

END_DATE = (
    LOCAL_TODAY - timedelta(days=5)
).isoformat()

WEATHER_VARIABLES = [
    "temperature_2m_mean",
    "temperature_2m_max",
    "temperature_2m_min",
    "precipitation_sum",
    "wind_speed_10m_max",
    "relative_humidity_2m_mean"
]

DB_COLUMNS = [
    "time",
    "temperature_2m_mean",
    "temperature_2m_max",
    "temperature_2m_min",
    "precipitation_sum",
    "wind_speed_10m_max",
    "relative_humidity_2m_mean",
    "year",
    "month",
    "day_name"
]


# =====================================================
# 1. FETCH DATA FROM OPEN-METEO
# =====================================================

def fetch_weather_data():

    print("\n========== FETCHING WEATHER DATA ==========")

    print("City:", CITY)
    print("Start date:", START_DATE)
    print("End date:", END_DATE)

    if END_DATE < START_DATE:
        raise ValueError("Invalid date range.")

    params = {
        "latitude": LATITUDE,
        "longitude": LONGITUDE,
        "start_date": START_DATE,
        "end_date": END_DATE,
        "daily": WEATHER_VARIABLES,
        "timezone": TIMEZONE
    }

    response = requests.get(
        API_URL,
        params=params,
        timeout=120
    )

    response.raise_for_status()

    data = response.json()

    if "daily" not in data:
        raise ValueError(
            f"Daily weather data missing: {data}"
        )

    df = pd.DataFrame(data["daily"])

    required_columns = [
        "time",
        *WEATHER_VARIABLES
    ]

    missing_columns = [
        col for col in required_columns
        if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing API columns: {missing_columns}"
        )

    df["time"] = pd.to_datetime(
        df["time"]
    ).dt.strftime("%Y-%m-%d")

    df["year"] = pd.to_datetime(
        df["time"]
    ).dt.year

    df["month"] = pd.to_datetime(
        df["time"]
    ).dt.month

    df["day_name"] = pd.to_datetime(
        df["time"]
    ).dt.day_name()

    df = df[DB_COLUMNS]

    if df.empty:
        raise ValueError("API returned an empty dataset.")

    if df["time"].duplicated().any():
        raise ValueError("Duplicate dates returned by API.")

    print("\nFetched records:", len(df))
    print("First date:", df["time"].min())
    print("Last date:", df["time"].max())

    return df


# =====================================================
# 2. UPDATE SQLITE DATABASE SAFELY
# =====================================================

def update_database(df):

    print("\n========== UPDATING DATABASE ==========")

    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database not found: {DB_PATH}"
        )

    connection = sqlite3.connect(DB_PATH)

    try:

        cursor = connection.cursor()

        # Verify table exists.
        cursor.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            AND name = 'weather'
        """)

        if cursor.fetchone() is None:
            raise ValueError(
                "Table 'weather' does not exist."
            )

        # Verify table columns.
        cursor.execute(
            "PRAGMA table_info(weather)"
        )

        existing_columns = {
            row[1] for row in cursor.fetchall()
        }

        missing_columns = [
            col for col in DB_COLUMNS
            if col not in existing_columns
        ]

        if missing_columns:
            raise ValueError(
                f"Database columns missing: {missing_columns}"
            )

        # Check existing records.
        cursor.execute("""
            SELECT
                COUNT(*),
                COUNT(DISTINCT time),
                MIN(time),
                MAX(time)
            FROM weather
        """)

        before = cursor.fetchone()

        print("Records before update:", before[0])
        print("Existing date range:", before[2], "to", before[3])

        if before[0] != before[1]:
            raise ValueError(
                "Existing database contains duplicate dates. "
                "Stopping to protect the data."
            )

        inserted = 0
        updated = 0

        placeholders = ", ".join(
            ["?"] * len(DB_COLUMNS)
        )

        insert_sql = f"""
            INSERT INTO weather (
                {", ".join(DB_COLUMNS)}
            )
            VALUES ({placeholders})
        """

        update_sql = """
            UPDATE weather
            SET
                temperature_2m_mean = ?,
                temperature_2m_max = ?,
                temperature_2m_min = ?,
                precipitation_sum = ?,
                wind_speed_10m_max = ?,
                relative_humidity_2m_mean = ?,
                year = ?,
                month = ?,
                day_name = ?
            WHERE time = ?
        """

        # Begin transaction.
        cursor.execute("BEGIN")

        for row in df.itertuples(index=False, name=None):

            values = tuple(
                None if pd.isna(value) else value
                for value in row
            )

            date = values[0]

            update_values = (
                *values[1:],
                date
            )

            cursor.execute(
                update_sql,
                update_values
            )

            if cursor.rowcount == 0:

                cursor.execute(
                    insert_sql,
                    values
                )

                inserted += 1

            else:

                updated += 1

        connection.commit()

        cursor.execute("""
            SELECT
                COUNT(*),
                COUNT(DISTINCT time),
                MIN(time),
                MAX(time)
            FROM weather
        """)

        after = cursor.fetchone()

        print("\nDatabase update completed!")

        print("New records:", inserted)
        print("Updated records:", updated)

        print("Total records:", after[0])
        print("Unique dates:", after[1])

        print(
            "New database range:",
            after[2],
            "to",
            after[3]
        )

        if after[0] != after[1]:
            raise ValueError(
                "Database contains duplicate dates after update."
            )

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()


# =====================================================
# 3. EXPORT COMPLETE DATASET
# =====================================================

def export_complete_dataset():

    print("\n========== EXPORTING DATA ==========")

    connection = sqlite3.connect(DB_PATH)

    try:

        df = pd.read_sql_query("""
            SELECT *
            FROM weather
            ORDER BY time ASC
        """, connection)

    finally:

        connection.close()

    df["time"] = pd.to_datetime(df["time"])

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    # Export complete dataset, not only 2026.
    df.to_csv(
        RAW_DIR / "weather_data.csv",
        index=False
    )

    df.to_csv(
        PROCESSED_DIR / "weather_cleaned.csv",
        index=False
    )

    print("Complete raw CSV exported.")
    print("Complete processed CSV exported.")

    print("Total records:", len(df))

    return df


# =====================================================
# 4. REGENERATE AGGREGATED STATISTICS
# =====================================================

def generate_aggregations(df):

    print("\n========== GENERATING AGGREGATIONS ==========")

    AGGREGATED_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    yearly_avg = (
        df.groupby("year")["temperature_2m_mean"]
        .mean()
    )

    monthly_avg = (
        df.groupby("month")["temperature_2m_mean"]
        .mean()
    )

    daily_avg = (
        df.groupby("day_name")["temperature_2m_mean"]
        .mean()
    )

    yearly_rain = (
        df.groupby("year")["precipitation_sum"]
        .sum()
    )

    monthly_rain = (
        df.groupby("month")["precipitation_sum"]
        .mean()
    )

    daily_rain = (
        df.groupby("day_name")["precipitation_sum"]
        .mean()
    )

    yearly_wind = (
        df.groupby("year")["wind_speed_10m_max"]
        .mean()
    )

    monthly_wind = (
        df.groupby("month")["wind_speed_10m_max"]
        .mean()
    )

    daily_wind = (
        df.groupby("day_name")["wind_speed_10m_max"]
        .mean()
    )

    yearly_humidity = (
        df.groupby("year")["relative_humidity_2m_mean"]
        .mean()
    )

    monthly_humidity = (
        df.groupby("month")["relative_humidity_2m_mean"]
        .mean()
    )

    daily_humidity = (
        df.groupby("day_name")["relative_humidity_2m_mean"]
        .mean()
    )

    aggregations = {
        "yearly_avg.csv": yearly_avg,
        "monthly_avg.csv": monthly_avg,
        "daily_avg.csv": daily_avg,

        "yearly_rain.csv": yearly_rain,
        "monthly_rain.csv": monthly_rain,
        "daily_rain.csv": daily_rain,

        "yearly_wind.csv": yearly_wind,
        "monthly_wind.csv": monthly_wind,
        "daily_wind.csv": daily_wind,

        "yearly_humidity.csv": yearly_humidity,
        "monthly_humidity.csv": monthly_humidity,
        "daily_humidity.csv": daily_humidity
    }

    for filename, series in aggregations.items():

        series.to_csv(
            AGGREGATED_DIR / filename
        )

        print("Saved:", filename)

    print("\nAggregations completed!")


# =====================================================
# 5. DATA VALIDATION
# =====================================================

def validate_dataset(df):

    print("\n========== DATA VALIDATION ==========")

    print("Dataset shape:", df.shape)

    print("\nMissing values:")

    print(
        df.isnull().sum()
    )

    print("\nDuplicate dates:")

    print(
        df["time"].duplicated().sum()
    )

    print("\nTemperature range:")

    print(
        "Minimum:",
        df["temperature_2m_min"].min()
    )

    print(
        "Maximum:",
        df["temperature_2m_max"].max()
    )

    print("\nInvalid temperature records:")

    invalid_temp = df[
        df["temperature_2m_min"]
        > df["temperature_2m_max"]
    ]

    print(len(invalid_temp))

    print("\nInvalid humidity records:")

    invalid_humidity = df[
        (df["relative_humidity_2m_mean"] < 0)
        |
        (df["relative_humidity_2m_mean"] > 100)
    ]

    print(len(invalid_humidity))

    print("\nNegative wind records:")

    print(
        len(
            df[df["wind_speed_10m_max"] < 0]
        )
    )

    print("\nDataset date range:")

    print(df["time"].min())
    print(df["time"].max())


# =====================================================
# MAIN
# =====================================================

def main():

    print("\n========================================")
    print("       WEATHER ANALYTICS UPDATE")
    print("========================================")

    print("City:", CITY)

    # 1. Fetch 2026 data.
    new_data = fetch_weather_data()

    # 2. Safely update SQLite.
    update_database(new_data)

    # 3. Export complete historical dataset.
    complete_df = export_complete_dataset()

    # 4. Regenerate statistics.
    generate_aggregations(complete_df)

    # 5. Validate.
    validate_dataset(complete_df)

    print("\n========================================")
    print("       UPDATE COMPLETED SUCCESSFULLY")
    print("========================================")


if __name__ == "__main__":
    main()