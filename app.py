from __future__ import annotations

from pathlib import Path
import requests
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ============================================================
# CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Weather Intelligence | Amman",
    page_icon="🌤️",
    layout="wide",
    initial_sidebar_state="expanded",
)

BASE_DIR = Path(__file__).resolve().parent

DATA_PATHS = [
    BASE_DIR / "data" / "processed" / "weather_cleaned.csv",
    BASE_DIR / "data" / "weather_cleaned.csv",
    BASE_DIR / "weather_cleaned.csv",
]

LAT = 31.9539
LON = 35.9106

CITY = "Amman, Jordan"
TIMEZONE = "Asia/Amman"


# ============================================================
# CUSTOM DESIGN
# ============================================================

st.markdown("""
<style>

@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');

:root {
    --bg: #080f1d;
    --panel: rgba(18,30,51,.78);
    --line: rgba(255,255,255,.10);
    --muted: #9aabc4;
    --text: #edf4ff;
    --accent: #70d6ff;
}

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

.stApp {
    background:
        radial-gradient(ellipse at 80% 0%, #18365a 0%, transparent 35%),
        radial-gradient(ellipse at 0% 35%, #14294a 0%, transparent 35%),
        linear-gradient(135deg,#070d18,#0c1729 55%,#101d32);
    color: var(--text);
}

.block-container {
    max-width: 1500px;
    padding-top: 1.6rem;
    padding-bottom: 3rem;
}

[data-testid="stSidebar"] {
    background: rgba(7,14,27,.94);
    border-right: 1px solid var(--line);
}

[data-testid="stSidebar"] * {
    color: #eaf2ff;
}

h1, h2, h3 {
    color: #f4f8ff !important;
    letter-spacing: -.04em;
}

p, label {
    color: var(--muted);
}

/* HERO WEATHER CARD */

.hero {
    padding: 30px 34px;
    border-radius: 28px;
    border: 1px solid rgba(255,255,255,.16);
    background: linear-gradient(
        115deg,
        rgba(40,91,139,.78),
        rgba(19,38,68,.86) 55%,
        rgba(34,54,89,.76)
    );
    box-shadow: 0 24px 70px rgba(0,0,0,.28);
    backdrop-filter: blur(16px);
}

.hero-kicker {
    color: #b9d9f4;
    font-size: 12px;
    font-weight: 800;
    letter-spacing: .16em;
    text-transform: uppercase;
}

.hero-temp {
    font-size: clamp(58px,8vw,90px);
    line-height: 1;
    font-weight: 800;
    letter-spacing: -.08em;
    color: white;
}

.hero-desc {
    color: #d9eaff;
    font-size: 19px;
    font-weight: 600;
}

.hero-sub {
    color: #b4c9e2;
    font-size: 13px;
}

/* METRIC CARDS */

.metric {
    background: var(--panel);
    border: 1px solid var(--line);
    border-radius: 20px;
    padding: 19px 20px;
    min-height: 112px;
    box-shadow: 0 12px 35px rgba(0,0,0,.13);
    backdrop-filter: blur(16px);
}

.metric-label {
    color: #9fb1ca;
    font-size: 12px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: .08em;
}

.metric-value {
    color: #f4f8ff;
    font-size: 27px;
    font-weight: 800;
    margin-top: 8px;
    letter-spacing: -.04em;
}

.metric-note {
    color: #8fa5c2;
    font-size: 12px;
    margin-top: 2px;
}

/* GENERAL PANELS */

.panel {
    background: rgba(15,27,46,.72);
    border: 1px solid var(--line);
    border-radius: 23px;
    padding: 22px;
    box-shadow: 0 16px 45px rgba(0,0,0,.16);
    backdrop-filter: blur(16px);
}

.section-eyebrow {
    color: #75d5ff;
    text-transform: uppercase;
    letter-spacing: .16em;
    font-size: 11px;
    font-weight: 800;
}

.section-title {
    color: #f3f7ff;
    font-size: 25px;
    font-weight: 800;
    letter-spacing: -.04em;
    margin: 4px 0 15px;
}

/* HOURLY CARDS */

.hour-card {
    background: rgba(255,255,255,.055);
    border: 1px solid rgba(255,255,255,.09);
    border-radius: 16px;
    padding: 13px 9px;
    text-align: center;
    min-height: 120px;
}

.hour-time {
    color: #9db1cc;
    font-size: 11px;
}

.hour-icon {
    font-size: 23px;
    margin: 8px 0;
}

.hour-temp {
    color: #f4f8ff;
    font-size: 18px;
    font-weight: 800;
}

.small-muted {
    color: #9aabc4;
    font-size: 12px;
}

.stButton>button {
    border-radius: 12px;
    border: 1px solid rgba(255,255,255,.16);
    background: rgba(112,214,255,.12);
    color: #eaf7ff;
    font-weight: 700;
}

.stButton>button:hover {
    border-color: #70d6ff;
    color: white;
}

hr {
    border-color: rgba(255,255,255,.09);
}

@media (prefers-reduced-transparency: reduce) {
    .hero, .metric, .panel {
        backdrop-filter: none;
        background: #14243b;
    }
}

@media (prefers-reduced-motion: reduce) {
    *, *::before, *::after {
        animation: none !important;
        transition: none !important;
    }
}

</style>
""", unsafe_allow_html=True)


# ============================================================
# LIVE WEATHER API
# ============================================================

@st.cache_data(ttl=600, show_spinner=False)
def get_live_weather():

    url = "https://api.open-meteo.com/v1/forecast"

    params = {

        "latitude": LAT,
        "longitude": LON,

        "current": ",".join([
            "temperature_2m",
            "relative_humidity_2m",
            "apparent_temperature",
            "is_day",
            "precipitation",
            "rain",
            "showers",
            "snowfall",
            "weather_code",
            "cloud_cover",
            "pressure_msl",
            "wind_speed_10m",
            "wind_direction_10m",
            "wind_gusts_10m"
        ]),

        "hourly": ",".join([
            "temperature_2m",
            "relative_humidity_2m",
            "precipitation_probability",
            "precipitation",
            "weather_code",
            "wind_speed_10m"
        ]),

        "daily": ",".join([
            "weather_code",
            "temperature_2m_max",
            "temperature_2m_min",
            "sunrise",
            "sunset",
            "precipitation_sum",
            "precipitation_probability_max",
            "wind_speed_10m_max"
        ]),

        "forecast_days": 7,
        "timezone": TIMEZONE,
        "temperature_unit": "celsius",
        "wind_speed_unit": "kmh",
        "precipitation_unit": "mm",
    }

    response = requests.get(
        url,
        params=params,
        timeout=25
    )

    response.raise_for_status()

    return response.json()


# ============================================================
# LOAD HISTORICAL DATA
# ============================================================

@st.cache_data(show_spinner=False)
def load_history():

    for path in DATA_PATHS:

        if path.exists():

            df = pd.read_csv(path)

            if "time" not in df.columns:
                continue

            df["time"] = pd.to_datetime(
                df["time"],
                errors="coerce"
            )

            df = df.dropna(
                subset=["time"]
            ).sort_values("time")

            return df, str(path.relative_to(BASE_DIR))

    return pd.DataFrame(), None


# ============================================================
# WEATHER CONDITIONS
# ============================================================

def weather_info(code, is_day=True):

    code = int(code) if pd.notna(code) else -1

    mapping = {

        0: ("Clear sky", "☀️" if is_day else "🌙"),
        1: ("Mainly clear", "🌤️" if is_day else "🌙"),
        2: ("Partly cloudy", "⛅"),
        3: ("Overcast", "☁️"),

        45: ("Fog", "🌫️"),
        48: ("Depositing rime fog", "🌫️"),

        51: ("Light drizzle", "🌦️"),
        53: ("Drizzle", "🌦️"),
        55: ("Heavy drizzle", "🌧️"),

        56: ("Freezing drizzle", "🌧️"),
        57: ("Heavy freezing drizzle", "🌧️"),

        61: ("Slight rain", "🌦️"),
        63: ("Moderate rain", "🌧️"),
        65: ("Heavy rain", "🌧️"),

        66: ("Freezing rain", "🌧️"),
        67: ("Heavy freezing rain", "🌧️"),

        71: ("Slight snow", "🌨️"),
        73: ("Moderate snow", "❄️"),
        75: ("Heavy snow", "❄️"),

        77: ("Snow grains", "❄️"),

        80: ("Rain showers", "🌦️"),
        81: ("Moderate rain showers", "🌧️"),
        82: ("Violent rain showers", "⛈️"),

        85: ("Snow showers", "🌨️"),
        86: ("Heavy snow showers", "❄️"),

        95: ("Thunderstorm", "⛈️"),
        96: ("Thunderstorm with hail", "⛈️"),
        99: ("Heavy thunderstorm with hail", "⛈️"),

    }

    return mapping.get(
        code,
        ("Conditions unavailable", "🌡️")
    )


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def fmt_time(value, fmt="%H:%M"):

    try:
        return pd.to_datetime(value).strftime(fmt)

    except Exception:
        return "—"


def metric_card(label, value, note=""):

    st.markdown(
        f"""
        <div class="metric">

            <div class="metric-label">
                {label}
            </div>

            <div class="metric-value">
                {value}
            </div>

            <div class="metric-note">
                {note}
            </div>

        </div>
        """,
        unsafe_allow_html=True
    )


def section_heading(eyebrow, title):

    st.markdown(
        f"""
        <div class="section-eyebrow">
            {eyebrow}
        </div>

        <div class="section-title">
            {title}
        </div>
        """,
        unsafe_allow_html=True
    )


def chart_layout(fig, height=340):

    fig.update_layout(

        height=height,

        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",

        font=dict(
            color="#b8c8dc",
            family="DM Sans"
        ),

        margin=dict(
            l=10,
            r=10,
            t=30,
            b=10
        ),

        legend=dict(
            orientation="h",
            y=1.12,
            x=0
        ),

        xaxis=dict(
            gridcolor="rgba(255,255,255,.07)"
        ),

        yaxis=dict(
            gridcolor="rgba(255,255,255,.07)"
        )
    )

    return fig


# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:

    st.markdown("## 🌐 WEATHER INTEL")

    st.caption("AMMAN • ANALYTICS PLATFORM")

    st.markdown("---")

    page = st.radio(

        "WORKSPACE",

        [
            "Overview",
            "Live Weather",
            "Temperature",
            "Rainfall",
            "Wind & Humidity",
            "Historical Data"
        ]

    )

    st.markdown("---")

    st.markdown("**DATA SOURCES**")

    st.caption(
        "Historical observations · Open-Meteo live forecast"
    )

    st.caption("Location: Amman, Jordan")

    if st.button(
        "↻ Refresh live weather",
        use_container_width=True
    ):

        get_live_weather.clear()
        st.rerun()


# ============================================================
# MAIN HEADER
# ============================================================

st.markdown("# Weather Intelligence")

st.markdown(
    """
    <div class="small-muted">
        Amman, Jordan · Historical analytics and live atmospheric conditions
    </div>
    """,
    unsafe_allow_html=True
)

st.write("")


# ============================================================
# LOAD DATA
# ============================================================

history, history_source = load_history()

try:

    live = get_live_weather()
    live_error = None

except Exception as exc:

    live = None
    live_error = str(exc)


# ============================================================
# LIVE WEATHER DISPLAY
# ============================================================

def render_live_weather(show_forecasts=True):

    if live is None:

        st.error(
            "تعذّر جلب بيانات الطقس المباشرة. "
            "تحقق من اتصال الإنترنت ثم اضغط Refresh live weather."
        )

        with st.expander("Technical details"):
            st.code(live_error or "Unknown error")

        return

    current = live["current"]

    code = current.get("weather_code", -1)

    desc, icon = weather_info(
        code,
        bool(current.get("is_day", 1))
    )

    updated = fmt_time(
        current.get("time")
    )

    temperature = current.get(
        "temperature_2m",
        0
    )

    feels_like = current.get(
        "apparent_temperature",
        0
    )

    st.markdown(
        f"""
        <div class="hero">

            <div class="hero-kicker">
                LIVE CONDITIONS · AMMAN, JORDAN
            </div>

            <div style="
                display:flex;
                align-items:center;
                justify-content:space-between;
                gap:20px;
                flex-wrap:wrap;
                margin-top:18px;
            ">

                <div>

                    <div style="
                        font-size:15px;
                        color:#c5d9ef;
                        font-weight:600;
                    ">
                        Current weather
                    </div>

                    <div class="hero-temp">
                        {temperature:.0f}°
                    </div>

                    <div class="hero-desc">
                        {icon} &nbsp; {desc}
                    </div>

                    <div class="hero-sub">
                        Feels like {feels_like}°C
                        &nbsp;·&nbsp;
                        Updated {updated}
                    </div>

                </div>

                <div style="
                    text-align:right;
                    min-width:150px;
                ">

                    <div style="
                        font-size:64px;
                        line-height:1;
                    ">
                        {icon}
                    </div>

                    <div class="hero-sub"
                         style="margin-top:10px">
                        AMMAN, JORDAN
                    </div>

                    <div style="
                        color:#e7f3ff;
                        font-size:14px;
                        font-weight:700;
                    ">
                        {pd.Timestamp.now(tz=TIMEZONE).strftime('%A, %d %B')}
                    </div>

                </div>

            </div>

        </div>
        """,
        unsafe_allow_html=True
    )

    st.write("")

    # WEATHER METRICS

    cols = st.columns(5)

    values = [

        (
            "HUMIDITY",
            f"{current.get('relative_humidity_2m', '—')}%",
            "Relative humidity"
        ),

        (
            "WIND",
            f"{current.get('wind_speed_10m', '—')} km/h",
            f"Direction {current.get('wind_direction_10m', '—')}°"
        ),

        (
            "PRECIPITATION",
            f"{current.get('precipitation', '—')} mm",
            "Current amount"
        ),

        (
            "CLOUD COVER",
            f"{current.get('cloud_cover', '—')}%",
            "Sky coverage"
        ),

        (
            "PRESSURE",
            f"{current.get('pressure_msl', '—')} hPa",
            "Mean sea-level"
        )

    ]

    for col, (label, value, note) in zip(cols, values):

        with col:
            metric_card(label, value, note)

    # SUNRISE AND SUNSET

    daily = live.get("daily", {})

    if len(daily.get("time", [])):

        st.write("")

        a, b = st.columns(2)

        with a:

            sunrise = fmt_time(
                daily["sunrise"][0]
            )

            sunset = fmt_time(
                daily["sunset"][0]
            )

            st.markdown(
                f"""
                <div class="panel">

                    <div class="metric-label">
                        SUNRISE & SUNSET
                    </div>

                    <div style="
                        font-size:22px;
                        font-weight:800;
                        margin-top:12px;
                    ">
                        🌅 {sunrise}

                        <span style="
                            color:#8fa5c2;
                            font-size:13px;
                            font-weight:500;
                        ">
                            Sunrise
                        </span>
                    </div>

                    <div style="
                        font-size:22px;
                        font-weight:800;
                        margin-top:8px;
                    ">
                        🌇 {sunset}

                        <span style="
                            color:#8fa5c2;
                            font-size:13px;
                            font-weight:500;
                        ">
                            Sunset
                        </span>
                    </div>

                </div>
                """,
                unsafe_allow_html=True
            )

        with b:

            st.markdown(
                f"""
                <div class="panel">

                    <div class="metric-label">
                        WIND GUSTS
                    </div>

                    <div style="
                        font-size:30px;
                        font-weight:800;
                        margin-top:12px;
                    ">
                        {current.get('wind_gusts_10m', '—')}

                        <span style="
                            font-size:14px;
                            color:#9aabc4;
                        ">
                            km/h
                        </span>
                    </div>

                    <div class="small-muted">
                        Peak instantaneous wind gust
                    </div>

                </div>
                """,
                unsafe_allow_html=True
            )

    if not show_forecasts:
        return

    # ========================================================
    # HOURLY FORECAST
    # ========================================================

    st.write("")

    section_heading(
        "NEXT 24 HOURS",
        "Hourly forecast"
    )

    hourly = pd.DataFrame(
        live["hourly"]
    )

    hourly["time"] = pd.to_datetime(
        hourly["time"]
    )

    now = pd.Timestamp.now(
        tz=TIMEZONE
    ).tz_localize(None)

    hourly = hourly[
        hourly["time"] >= now
    ].head(24)

    if not hourly.empty:

        display_hours = hourly.iloc[::3].head(8)

        cols = st.columns(
            len(display_hours)
        )

        for col, (_, row) in zip(
            cols,
            display_hours.iterrows()
        ):

            hdesc, hicon = weather_info(
                row["weather_code"]
            )

            with col:

                st.markdown(
                    f"""
                    <div class="hour-card">

                        <div class="hour-time">
                            {row["time"].strftime("%H:%M")}
                        </div>

                        <div class="hour-icon">
                            {hicon}
                        </div>

                        <div class="hour-temp">
                            {row["temperature_2m"]:.0f}°
                        </div>

                        <div class="hour-time">
                            💧 {row["precipitation_probability"]}%
                        </div>

                    </div>
                    """,
                    unsafe_allow_html=True
                )

        # HOURLY CHART

        fig = go.Figure()

        fig.add_trace(
            go.Scatter(
                x=hourly["time"],
                y=hourly["temperature_2m"],
                mode="lines+markers",
                name="Temperature",
                line=dict(
                    width=3,
                    color="#70d6ff"
                ),
                fill="tozeroy",
                fillcolor="rgba(112,214,255,.10)"
            )
        )

        fig.add_trace(
            go.Scatter(
                x=hourly["time"],
                y=hourly["precipitation_probability"],
                mode="lines",
                name="Rain probability (%)",
                yaxis="y2",
                line=dict(
                    width=2,
                    color="#b69cff",
                    dash="dot"
                )
            )
        )

        fig.update_layout(
            yaxis2=dict(
                overlaying="y",
                side="right",
                range=[0, 100],
                showgrid=False,
                title="Rain %"
            )
        )

        st.plotly_chart(
            chart_layout(fig, 300),
            use_container_width=True
        )

    # ========================================================
    # 7 DAY FORECAST
    # ========================================================

    st.write("")

    section_heading(
        "7-DAY OUTLOOK",
        "Weekly forecast"
    )

    daily_df = pd.DataFrame(
        live["daily"]
    )

    cols = st.columns(7)

    for col, (_, row) in zip(
        cols,
        daily_df.iterrows()
    ):

        ddesc, dicon = weather_info(
            row["weather_code"]
        )

        with col:

            st.markdown(
                f"""
                <div class="hour-card">

                    <div class="hour-time">
                        {pd.to_datetime(row["time"]).strftime("%a")}
                    </div>

                    <div class="hour-icon">
                        {dicon}
                    </div>

                    <div class="hour-temp">
                        {row["temperature_2m_max"]:.0f}°
                    </div>

                    <div class="hour-time">
                        {row["temperature_2m_min"]:.0f}° min
                    </div>

                    <div class="hour-time"
                         style="margin-top:8px">
                        🌧 {row["precipitation_probability_max"]}%
                    </div>

                </div>
                """,
                unsafe_allow_html=True
            )

    # WEEKLY TEMPERATURE CHART

    forecast_chart = go.Figure()

    forecast_chart.add_trace(
        go.Scatter(
            x=daily_df["time"],
            y=daily_df["temperature_2m_max"],
            mode="lines+markers",
            name="Maximum",
            line=dict(
                color="#ffb86b",
                width=3
            )
        )
    )

    forecast_chart.add_trace(
        go.Scatter(
            x=daily_df["time"],
            y=daily_df["temperature_2m_min"],
            mode="lines+markers",
            name="Minimum",
            line=dict(
                color="#70d6ff",
                width=3
            ),
            fill="tonexty",
            fillcolor="rgba(112,214,255,.08)"
        )
    )

    st.plotly_chart(
        chart_layout(forecast_chart, 300),
        use_container_width=True
    )


# ============================================================
# OVERVIEW PAGE
# ============================================================

if page == "Overview":

    if live is not None:
        render_live_weather(show_forecasts=False)

    else:
        st.warning(
            "Live weather is temporarily unavailable."
        )

    st.write("")

    section_heading(
        "HISTORICAL OVERVIEW",
        "Weather at a glance"
    )

    if history.empty:

        st.warning(
            "لم يتم العثور على ملف البيانات. "
            "تأكد من وجود weather_cleaned.csv داخل data/processed/."
        )

    else:

        c1, c2, c3, c4 = st.columns(4)

        with c1:
            metric_card(
                "RECORDS",
                f"{len(history):,}",
                "Daily observations"
            )

        with c2:
            metric_card(
                "FROM",
                history["time"].min().strftime("%Y"),
                "Start year"
            )

        with c3:
            metric_card(
                "TO",
                history["time"].max().strftime("%Y"),
                "Latest year"
            )

        with c4:
            metric_card(
                "VARIABLES",
                str(len(history.columns)),
                "Dataset columns"
            )

        st.caption(
            f"Loaded from: `{history_source}`"
        )

        numeric = [
            c for c in [
                "temperature_2m_mean",
                "temperature_2m_max",
                "temperature_2m_min"
            ]
            if c in history.columns
        ]

        if numeric:

            fig = px.line(
                history,
                x="time",
                y=numeric,
                title="Long-term temperature history"
            )

            st.plotly_chart(
                chart_layout(fig, 380),
                use_container_width=True
            )


# ============================================================
# LIVE WEATHER PAGE
# ============================================================

elif page == "Live Weather":

    render_live_weather(
        show_forecasts=True
    )


# ============================================================
# TEMPERATURE PAGE
# ============================================================

elif page == "Temperature":

    section_heading(
        "HISTORICAL ANALYSIS",
        "Temperature"
    )

    if history.empty or "temperature_2m_mean" not in history.columns:

        st.warning(
            "Temperature history is unavailable. "
            "Check the historical CSV file."
        )

    else:

        cols = st.columns(3)

        fields = [
            "temperature_2m_mean",
            "temperature_2m_max",
            "temperature_2m_min"
        ]

        labels = [
            "Mean temperature",
            "Maximum temperature",
            "Minimum temperature"
        ]

        for col, field, label in zip(
            cols,
            fields,
            labels
        ):

            if field in history.columns:

                with col:

                    metric_card(
                        label.upper(),
                        f"{history[field].mean():.1f}°C",
                        "Historical average"
                    )

        fig = go.Figure()

        for field, label, color in [

            ("temperature_2m_mean", "Mean", "#70d6ff"),
            ("temperature_2m_max", "Maximum", "#ffb86b"),
            ("temperature_2m_min", "Minimum", "#b69cff")

        ]:

            if field in history.columns:

                fig.add_trace(
                    go.Scatter(
                        x=history["time"],
                        y=history[field],
                        mode="lines",
                        name=label,
                        line=dict(
                            width=2,
                            color=color
                        )
                    )
                )

        st.plotly_chart(
            chart_layout(fig, 430),
            use_container_width=True
        )

        if "month" in history.columns:

            monthly = history.groupby(
                "month"
            )["temperature_2m_mean"].mean().reset_index()

            fig = px.bar(
                monthly,
                x="month",
                y="temperature_2m_mean",
                title="Average temperature by month"
            )

            st.plotly_chart(
                chart_layout(fig, 320),
                use_container_width=True
            )


# ============================================================
# RAINFALL PAGE
# ============================================================

elif page == "Rainfall":

    section_heading(
        "HISTORICAL ANALYSIS",
        "Rainfall"
    )

    if history.empty or "precipitation_sum" not in history.columns:

        st.warning(
            "Rainfall data is unavailable."
        )

    else:

        c1, c2, c3 = st.columns(3)

        with c1:

            metric_card(
                "TOTAL RAINFALL",
                f"{history['precipitation_sum'].sum():,.1f} mm",
                "Across all records"
            )

        with c2:

            metric_card(
                "DAILY AVERAGE",
                f"{history['precipitation_sum'].mean():.2f} mm",
                "Including dry days"
            )

        with c3:

            metric_card(
                "RAINY DAYS",
                f"{(history['precipitation_sum'] > 0).sum():,}",
                "Days with precipitation"
            )

        fig = px.area(
            history,
            x="time",
            y="precipitation_sum",
            title="Daily precipitation"
        )

        st.plotly_chart(
            chart_layout(fig, 380),
            use_container_width=True
        )

        if "month" in history.columns:

            monthly = history.groupby(
                "month"
            )["precipitation_sum"].mean().reset_index()

            fig = px.bar(
                monthly,
                x="month",
                y="precipitation_sum",
                title="Average daily rainfall by month"
            )

            st.plotly_chart(
                chart_layout(fig, 320),
                use_container_width=True
            )


# ============================================================
# WIND & HUMIDITY PAGE
# ============================================================

elif page == "Wind & Humidity":

    section_heading(
        "ATMOSPHERIC ANALYSIS",
        "Wind & humidity"
    )

    available = [
        c for c in [
            "wind_speed_10m_max",
            "relative_humidity_2m_mean"
        ]
        if c in history.columns
    ]

    if history.empty or not available:

        st.warning(
            "Wind and humidity data is unavailable."
        )

    else:

        cols = st.columns(
            len(available)
        )

        for col, field in zip(
            cols,
            available
        ):

            with col:

                metric_card(
                    field.replace("_", " ").upper(),
                    f"{history[field].mean():.1f}",
                    "Historical average"
                )

        for field in available:

            fig = px.line(
                history,
                x="time",
                y=field,
                title=field.replace("_", " ").title()
            )

            st.plotly_chart(
                chart_layout(fig, 300),
                use_container_width=True
            )


# ============================================================
# HISTORICAL DATA PAGE
# ============================================================

elif page == "Historical Data":

    section_heading(
        "DATA EXPLORER",
        "Historical observations"
    )

    if history.empty:

        st.warning(
            "Historical CSV was not found."
        )

    else:

        c1, c2 = st.columns(2)

        with c1:

            start = st.date_input(
                "Start date",
                value=history["time"].min().date()
            )

        with c2:

            end = st.date_input(
                "End date",
                value=history["time"].max().date()
            )

        filtered = history[
            (history["time"].dt.date >= start)
            &
            (history["time"].dt.date <= end)
        ]

        st.caption(
            f"{len(filtered):,} records"
        )

        st.dataframe(
            filtered,
            use_container_width=True,
            hide_index=True
        )

        st.download_button(
            "Download filtered CSV",
            filtered.to_csv(index=False).encode("utf-8"),
            "weather_filtered.csv",
            "text/csv"
        )


# ============================================================
# FOOTER
# ============================================================

st.markdown("---")

st.markdown(
    """
    <div class="small-muted">
        WEATHER INTELLIGENCE · Historical observations
        + Open-Meteo forecast API
        · Forecast values are model-based estimates.
    </div>
    """,
    unsafe_allow_html=True
)