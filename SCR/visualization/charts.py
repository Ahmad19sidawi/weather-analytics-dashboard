import pandas as pd
import plotly.express as px

# ==========================================
# 1. Load Processed Data
# ==========================================

df = pd.read_csv("data/processed/weather_cleaned.csv")

# ==========================================
# 2. Data Aggregation
# ==========================================

# Temperature
yearly_avg = df.groupby("year")["temperature_2m_mean"].mean()
monthly_avg = df.groupby("month")["temperature_2m_mean"].mean()
daily_avg = df.groupby("day_name")["temperature_2m_mean"].mean()

# Rainfall
yearly_rain = df.groupby("year")["precipitation_sum"].sum()
monthly_rain = df.groupby("month")["precipitation_sum"].mean()
daily_rain = df.groupby("day_name")["precipitation_sum"].mean()

# Wind Speed
yearly_wind = df.groupby("year")["wind_speed_10m_max"].mean()
monthly_wind = df.groupby("month")["wind_speed_10m_max"].mean()
daily_wind = df.groupby("day_name")["wind_speed_10m_max"].mean()

# Humidity
yearly_humidity = df.groupby("year")["relative_humidity_2m_mean"].mean()
monthly_humidity = df.groupby("month")["relative_humidity_2m_mean"].mean()
daily_humidity = df.groupby("day_name")["relative_humidity_2m_mean"].mean()


# ==========================================
# 3. Temperature Charts
# ==========================================

# Yearly Average Temperature
fig = px.line(
    yearly_avg,
    x=yearly_avg.index,
    y=yearly_avg.values,
    title="Yearly Average Temperature in Amman",
    labels={"x": "Year", "y": "Temperature (°C)"},
    markers=True
)
fig.show()

# Monthly Average Temperature
fig = px.line(
    monthly_avg,
    x=monthly_avg.index,
    y=monthly_avg.values,
    title="Monthly Average Temperature in Amman",
    labels={"x": "Month", "y": "Temperature (°C)"},
    markers=True
)
fig.show()

# Average Temperature by Day
fig = px.bar(
    daily_avg,
    x=daily_avg.index,
    y=daily_avg.values,
    title="Average Temperature by Day of Week",
    labels={"x": "Day", "y": "Temperature (°C)"}
)
fig.show()


# ==========================================
# 4. Rainfall Charts
# ==========================================

# Yearly Total Rainfall
fig = px.bar(
    yearly_rain,
    x=yearly_rain.index,
    y=yearly_rain.values,
    title="Yearly Total Rainfall in Amman",
    labels={"x": "Year", "y": "Rainfall (mm)"}
)
fig.show()

# Monthly Average Rainfall
fig = px.bar(
    monthly_rain,
    x=monthly_rain.index,
    y=monthly_rain.values,
    title="Monthly Average Rainfall in Amman",
    labels={"x": "Month", "y": "Rainfall (mm)"}
)
fig.show()

# Average Rainfall by Day
fig = px.bar(
    daily_rain,
    x=daily_rain.index,
    y=daily_rain.values,
    title="Average Rainfall by Day of Week",
    labels={"x": "Day", "y": "Rainfall (mm)"}
)
fig.show()


# ==========================================
# 5. Wind Speed Charts
# ==========================================

# Yearly Average Wind Speed
fig = px.line(
    yearly_wind,
    x=yearly_wind.index,
    y=yearly_wind.values,
    title="Yearly Average Wind Speed in Amman",
    labels={"x": "Year", "y": "Wind Speed (km/h)"},
    markers=True
)
fig.show()

# Monthly Average Wind Speed
fig = px.line(
    monthly_wind,
    x=monthly_wind.index,
    y=monthly_wind.values,
    title="Monthly Average Wind Speed in Amman",
    labels={"x": "Month", "y": "Wind Speed (km/h)"},
    markers=True
)
fig.show()

# Average Wind Speed by Day
fig = px.bar(
    daily_wind,
    x=daily_wind.index,
    y=daily_wind.values,
    title="Average Wind Speed by Day of Week",
    labels={"x": "Day", "y": "Wind Speed (km/h)"}
)
fig.show()


# ==========================================
# 6. Humidity Charts
# ==========================================

# Yearly Average Humidity
fig = px.line(
    yearly_humidity,
    x=yearly_humidity.index,
    y=yearly_humidity.values,
    title="Yearly Average Humidity in Amman",
    labels={"x": "Year", "y": "Humidity (%)"},
    markers=True
)
fig.show()

# Monthly Average Humidity
fig = px.line(
    monthly_humidity,
    x=monthly_humidity.index,
    y=monthly_humidity.values,
    title="Monthly Average Humidity in Amman",
    labels={"x": "Month", "y": "Humidity (%)"},
    markers=True
)
fig.show()

# Average Humidity by Day
fig = px.bar(
    daily_humidity,
    x=daily_humidity.index,
    y=daily_humidity.values,
    title="Average Humidity by Day of Week",
    labels={"x": "Day", "y": "Humidity (%)"}
)
fig.show()


# ==========================================
# 7. Scatter Plots
# ==========================================

# Temperature vs Humidity
fig = px.scatter(
    df,
    x="temperature_2m_mean",
    y="relative_humidity_2m_mean",
    title="Temperature vs Humidity in Amman",
    labels={
        "temperature_2m_mean": "Temperature (°C)",
        "relative_humidity_2m_mean": "Humidity (%)"
    }
)
fig.show()

# Temperature vs Wind Speed
fig = px.scatter(
    df,
    x="temperature_2m_mean",
    y="wind_speed_10m_max",
    title="Temperature vs Wind Speed in Amman",
    labels={
        "temperature_2m_mean": "Temperature (°C)",
        "wind_speed_10m_max": "Wind Speed (km/h)"
    }
)
fig.show()

# Temperature vs Rainfall
fig = px.scatter(
    df,
    x="temperature_2m_mean",
    y="precipitation_sum",
    title="Temperature vs Rainfall in Amman",
    labels={
        "temperature_2m_mean": "Temperature (°C)",
        "precipitation_sum": "Rainfall (mm)"
    }
)
fig.show()


# ==========================================
# 8. Histograms
# ==========================================

# Temperature Distribution
fig = px.histogram(
    df,
    x="temperature_2m_mean",
    title="Temperature Distribution in Amman",
    labels={"temperature_2m_mean": "Temperature (°C)"},
    nbins=30
)
fig.show()

# Rainfall Distribution
fig = px.histogram(
    df,
    x="precipitation_sum",
    title="Rainfall Distribution in Amman",
    labels={"precipitation_sum": "Rainfall (mm)"},
    nbins=30
)
fig.show()

# Wind Speed Distribution
fig = px.histogram(
    df,
    x="wind_speed_10m_max",
    title="Wind Speed Distribution in Amman",
    labels={"wind_speed_10m_max": "Wind Speed (km/h)"},
    nbins=30
)
fig.show()

# Humidity Distribution
fig = px.histogram(
    df,
    x="relative_humidity_2m_mean",
    title="Humidity Distribution in Amman",
    labels={"relative_humidity_2m_mean": "Humidity (%)"},
    nbins=30
)
fig.show()


# ==========================================
# 9. Additional Time Series Charts
# ==========================================

# Maximum vs Minimum Temperature
fig = px.line(
    df,
    x="time",
    y=["temperature_2m_max", "temperature_2m_min"],
    title="Maximum vs Minimum Temperature",
    labels={
        "time": "Date",
        "value": "Temperature (°C)",
        "variable": "Temperature Type"
    }
)
fig.show()

# Daily Humidity Over Time
fig = px.line(
    df,
    x="time",
    y="relative_humidity_2m_mean",
    title="Daily Humidity Over Time",
    labels={
        "time": "Date",
        "relative_humidity_2m_mean": "Humidity (%)"
    }
)
fig.show()


# ==========================================
# 10. Heatmap
# ==========================================

heatmap_data = df.pivot_table(
    index="year",
    columns="month",
    values="temperature_2m_mean",
    aggfunc="mean"
)

fig = px.imshow(
    heatmap_data,
    labels={
        "x": "Month",
        "y": "Year",
        "color": "Temperature (°C)"
    },
    title="Yearly Monthly Temperature Heatmap",
    text_auto=".1f"
)

fig.show()


print("\nAll Charts Generated Successfully!")