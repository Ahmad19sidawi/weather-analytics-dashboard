import sqlite3
from pathlib import Path


# =====================================
# DATABASE CONFIGURATION
# =====================================

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "weather.db"


def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


# =====================================
# MONTHLY CLIMATE PROFILE
# Average of each calendar month across years
# =====================================

def get_monthly_climate_profile():

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                month,

                COUNT(*) AS total_days,

                ROUND(AVG(temperature_2m_mean), 2)
                    AS avg_temperature,

                ROUND(AVG(temperature_2m_max), 2)
                    AS avg_max_temperature,

                ROUND(AVG(temperature_2m_min), 2)
                    AS avg_min_temperature,

                ROUND(AVG(precipitation_sum), 2)
                    AS avg_daily_rainfall,

                ROUND(SUM(precipitation_sum), 2)
                    AS total_rainfall,

                ROUND(AVG(wind_speed_10m_max), 2)
                    AS avg_wind_speed,

                ROUND(AVG(relative_humidity_2m_mean), 2)
                    AS avg_humidity

            FROM weather

            GROUP BY month
            ORDER BY month
        """)

        return [dict(row) for row in cursor.fetchall()]

    finally:
        connection.close()


# =====================================
# SEASONAL ANALYSIS
# =====================================

def get_seasonal_statistics():

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                CASE
                    WHEN month IN (12, 1, 2) THEN 'Winter'
                    WHEN month IN (3, 4, 5) THEN 'Spring'
                    WHEN month IN (6, 7, 8) THEN 'Summer'
                    WHEN month IN (9, 10, 11) THEN 'Autumn'
                END AS season,

                COUNT(*) AS total_days,

                ROUND(AVG(temperature_2m_mean), 2)
                    AS avg_temperature,

                ROUND(MAX(temperature_2m_max), 2)
                    AS max_temperature,

                ROUND(MIN(temperature_2m_min), 2)
                    AS min_temperature,

                ROUND(SUM(precipitation_sum), 2)
                    AS total_rainfall,

                ROUND(AVG(wind_speed_10m_max), 2)
                    AS avg_wind_speed,

                ROUND(AVG(relative_humidity_2m_mean), 2)
                    AS avg_humidity,

                SUM(
                    CASE
                        WHEN precipitation_sum > 0 THEN 1
                        ELSE 0
                    END
                ) AS rainy_days

            FROM weather

            GROUP BY season

            ORDER BY
                CASE season
                    WHEN 'Winter' THEN 1
                    WHEN 'Spring' THEN 2
                    WHEN 'Summer' THEN 3
                    WHEN 'Autumn' THEN 4
                END
        """)

        return [dict(row) for row in cursor.fetchall()]

    finally:
        connection.close()


# =====================================
# YEAR-MONTH HEATMAP DATA
# =====================================

def get_year_month_heatmap(metric="temperature_2m_mean"):

    allowed_metrics = {
        "temperature_2m_mean",
        "temperature_2m_max",
        "temperature_2m_min",
        "precipitation_sum",
        "wind_speed_10m_max",
        "relative_humidity_2m_mean"
    }

    if metric not in allowed_metrics:
        raise ValueError("Unsupported metric")

    if metric == "precipitation_sum":
        aggregation = "SUM"
    else:
        aggregation = "AVG"

    connection = get_connection()

    try:
        cursor = connection.cursor()

        query = f"""
            SELECT
                year,
                month,
                COUNT(*) AS total_days,
                ROUND({aggregation}({metric}), 2) AS value

            FROM weather

            GROUP BY year, month

            ORDER BY year, month
        """

        cursor.execute(query)

        return {
            "metric": metric,
            "aggregation": aggregation,
            "data": [dict(row) for row in cursor.fetchall()]
        }

    finally:
        connection.close()


# =====================================
# CORRELATION ANALYSIS
# Pearson correlation coefficient
# =====================================

def get_weather_correlations():

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                temperature_2m_mean,
                temperature_2m_max,
                temperature_2m_min,
                precipitation_sum,
                wind_speed_10m_max,
                relative_humidity_2m_mean

            FROM weather

            WHERE
                temperature_2m_mean IS NOT NULL
                AND temperature_2m_max IS NOT NULL
                AND temperature_2m_min IS NOT NULL
                AND precipitation_sum IS NOT NULL
                AND wind_speed_10m_max IS NOT NULL
                AND relative_humidity_2m_mean IS NOT NULL
        """)

        rows = cursor.fetchall()

        columns = [
            "temperature_2m_mean",
            "temperature_2m_max",
            "temperature_2m_min",
            "precipitation_sum",
            "wind_speed_10m_max",
            "relative_humidity_2m_mean"
        ]

        values = {
            column: [row[column] for row in rows]
            for column in columns
        }

        def pearson(x, y):

            n = len(x)

            if n < 2:
                return None

            mean_x = sum(x) / n
            mean_y = sum(y) / n

            numerator = sum(
                (a - mean_x) * (b - mean_y)
                for a, b in zip(x, y)
            )

            denominator_x = sum(
                (a - mean_x) ** 2 for a in x
            ) ** 0.5

            denominator_y = sum(
                (b - mean_y) ** 2 for b in y
            ) ** 0.5

            denominator = denominator_x * denominator_y

            if denominator == 0:
                return None

            return round(numerator / denominator, 4)

        matrix = {}

        for column_x in columns:

            matrix[column_x] = {}

            for column_y in columns:

                matrix[column_x][column_y] = pearson(
                    values[column_x],
                    values[column_y]
                )

        return {
            "total_records": len(rows),
            "method": "Pearson Correlation",
            "variables": columns,
            "matrix": matrix
        }

    finally:
        connection.close()