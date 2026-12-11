import sqlite3
import pandas as pd
import os

# ==========================================
# 1. Database Configuration
# ==========================================

DATABASE_PATH = "data/weather.db"
CSV_PATH = "data/processed/weather_cleaned.csv"


# ==========================================
# 2. Load Processed Data
# ==========================================

df = pd.read_csv(CSV_PATH)

print("CSV Data Loaded Successfully!")
print("\nDataset Shape:")
print(df.shape)


# ==========================================
# 3. Create Database Connection
# ==========================================

os.makedirs("data", exist_ok=True)

conn = sqlite3.connect(DATABASE_PATH)

print("\nDatabase Connected Successfully!")


# ==========================================
# 4. Create Weather Table
# ==========================================

df.to_sql(
    "weather",
    conn,
    if_exists="replace",
    index=False
)

print("\nWeather Table Created Successfully!")


# ==========================================
# 5. Check Database Records
# ==========================================

cursor = conn.cursor()

cursor.execute("SELECT COUNT(*) FROM weather")

total_records = cursor.fetchone()[0]

print("\nTotal Records in Database:")
print(total_records)


# ==========================================
# 6. Retrieve First 5 Records
# ==========================================

query = "SELECT * FROM weather LIMIT 5"

result = pd.read_sql_query(query, conn)

print("\nFirst 5 Records:")
print(result)


# ==========================================
# 7. Database Table Information
# ==========================================

cursor.execute("PRAGMA table_info(weather)")

columns = cursor.fetchall()

print("\nDatabase Table Columns:")

for column in columns:
    print(column[1], "-", column[2])


# ==========================================
# 8. Yearly Average Temperature
# ==========================================

query = """
SELECT
    year,
    AVG(temperature_2m_mean) AS yearly_avg_temperature
FROM weather
GROUP BY year
ORDER BY year
"""

result = pd.read_sql_query(query, conn)

print("\nYearly Average Temperature:")
print(result)


# ==========================================
# 9. Monthly Average Temperature
# ==========================================

query = """
SELECT
    month,
    AVG(temperature_2m_mean) AS monthly_avg_temperature
FROM weather
GROUP BY month
ORDER BY month
"""

result = pd.read_sql_query(query, conn)

print("\nMonthly Average Temperature:")
print(result)


# ==========================================
# 10. Daily Average Temperature
# ==========================================

query = """
SELECT
    day_name,
    AVG(temperature_2m_mean) AS daily_avg_temperature
FROM weather
GROUP BY day_name
ORDER BY day_name
"""

result = pd.read_sql_query(query, conn)

print("\nAverage Temperature by Day:")
print(result)


# ==========================================
# 11. Hottest Day
# ==========================================

query = """
SELECT *
FROM weather
ORDER BY temperature_2m_mean DESC
LIMIT 1
"""

result = pd.read_sql_query(query, conn)

print("\nHottest Day:")
print(result)


# ==========================================
# 12. Coldest Day
# ==========================================

query = """
SELECT *
FROM weather
ORDER BY temperature_2m_mean ASC
LIMIT 1
"""

result = pd.read_sql_query(query, conn)

print("\nColdest Day:")
print(result)


# ==========================================
# 13. Yearly Total Rainfall
# ==========================================

query = """
SELECT
    year,
    SUM(precipitation_sum) AS yearly_total_rainfall
FROM weather
GROUP BY year
ORDER BY year
"""

result = pd.read_sql_query(query, conn)

print("\nYearly Total Rainfall:")
print(result)


# ==========================================
# 14. Monthly Average Rainfall
# ==========================================

query = """
SELECT
    month,
    AVG(precipitation_sum) AS monthly_avg_rainfall
FROM weather
GROUP BY month
ORDER BY month
"""

result = pd.read_sql_query(query, conn)

print("\nMonthly Average Rainfall:")
print(result)


# ==========================================
# 15. Daily Average Rainfall
# ==========================================

query = """
SELECT
    day_name,
    AVG(precipitation_sum) AS daily_avg_rainfall
FROM weather
GROUP BY day_name
ORDER BY day_name
"""

result = pd.read_sql_query(query, conn)

print("\nAverage Rainfall by Day:")
print(result)


# ==========================================
# 16. Yearly Average Wind Speed
# ==========================================

query = """
SELECT
    year,
    AVG(wind_speed_10m_max) AS yearly_avg_wind
FROM weather
GROUP BY year
ORDER BY year
"""

result = pd.read_sql_query(query, conn)

print("\nYearly Average Wind Speed:")
print(result)


# ==========================================
# 17. Monthly Average Wind Speed
# ==========================================

query = """
SELECT
    month,
    AVG(wind_speed_10m_max) AS monthly_avg_wind
FROM weather
GROUP BY month
ORDER BY month
"""

result = pd.read_sql_query(query, conn)

print("\nMonthly Average Wind Speed:")
print(result)


# ==========================================
# 18. Daily Average Wind Speed
# ==========================================

query = """
SELECT
    day_name,
    AVG(wind_speed_10m_max) AS daily_avg_wind
FROM weather
GROUP BY day_name
ORDER BY day_name
"""

result = pd.read_sql_query(query, conn)

print("\nAverage Wind Speed by Day:")
print(result)


# ==========================================
# 19. Yearly Average Humidity
# ==========================================

query = """
SELECT
    year,
    AVG(relative_humidity_2m_mean) AS yearly_avg_humidity
FROM weather
GROUP BY year
ORDER BY year
"""

result = pd.read_sql_query(query, conn)

print("\nYearly Average Humidity:")
print(result)


# ==========================================
# 20. Monthly Average Humidity
# ==========================================

query = """
SELECT
    month,
    AVG(relative_humidity_2m_mean) AS monthly_avg_humidity
FROM weather
GROUP BY month
ORDER BY month
"""

result = pd.read_sql_query(query, conn)

print("\nMonthly Average Humidity:")
print(result)


# ==========================================
# 21. Daily Average Humidity
# ==========================================

query = """
SELECT
    day_name,
    AVG(relative_humidity_2m_mean) AS daily_avg_humidity
FROM weather
GROUP BY day_name
ORDER BY day_name
"""

result = pd.read_sql_query(query, conn)

print("\nAverage Humidity by Day:")
print(result)


# ==========================================
# 22. Close Database Connection
# ==========================================

conn.close()

print("\nDatabase Connection Closed Successfully!")
print("\nAll SQL Queries Executed Successfully!")