import sqlite3
from pathlib import Path


# =====================================================
# DATABASE CONFIGURATION
# =====================================================

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "weather.db"


# =====================================================
# DATABASE CONNECTION
# =====================================================

def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


# =====================================================
# ALL HISTORICAL WEATHER DATA
# =====================================================

def get_all_weather():

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT *
            FROM weather
            ORDER BY time ASC
        """)

        rows = cursor.fetchall()

        return [dict(row) for row in rows]

    finally:
        connection.close()


# =====================================================
# GENERAL WEATHER SUMMARY
# =====================================================

def get_weather_summary():

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                COUNT(*) AS total_records,
                MIN(time) AS first_date,
                MAX(time) AS last_date,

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
                    AS avg_humidity

            FROM weather
        """)

        return dict(cursor.fetchone())

    finally:
        connection.close()


# =====================================================
# YEARLY STATISTICS
# =====================================================

def get_yearly_statistics():

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                year,

                COUNT(*) AS total_days,

                MIN(time) AS first_date,
                MAX(time) AS last_date,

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

            GROUP BY year

            ORDER BY year ASC
        """)

        rows = cursor.fetchall()

        return [dict(row) for row in rows]

    finally:
        connection.close()


# =====================================================
# MONTHLY STATISTICS
# =====================================================

def get_monthly_statistics(year=None):

    connection = get_connection()

    try:
        cursor = connection.cursor()

        query = """
            SELECT
                year,
                month,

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
        """

        params = ()

        if year is not None:
            query += " WHERE year = ? "
            params = (year,)

        query += """
            GROUP BY year, month
            ORDER BY year ASC, month ASC
        """

        cursor.execute(query, params)

        rows = cursor.fetchall()

        return [dict(row) for row in rows]

    finally:
        connection.close()


# =====================================================
# DAILY STATISTICS BY DAY OF WEEK
# =====================================================

def get_weekday_statistics():

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                day_name,

                COUNT(*) AS total_days,

                ROUND(AVG(temperature_2m_mean), 2)
                    AS avg_temperature,

                ROUND(AVG(precipitation_sum), 2)
                    AS avg_rainfall,

                ROUND(AVG(wind_speed_10m_max), 2)
                    AS avg_wind_speed,

                ROUND(AVG(relative_humidity_2m_mean), 2)
                    AS avg_humidity

            FROM weather

            GROUP BY day_name

            ORDER BY
                CASE day_name
                    WHEN 'Monday' THEN 1
                    WHEN 'Tuesday' THEN 2
                    WHEN 'Wednesday' THEN 3
                    WHEN 'Thursday' THEN 4
                    WHEN 'Friday' THEN 5
                    WHEN 'Saturday' THEN 6
                    WHEN 'Sunday' THEN 7
                END
        """)

        rows = cursor.fetchall()

        return [dict(row) for row in rows]

    finally:
        connection.close()