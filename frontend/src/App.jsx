import { Fragment, useEffect, useMemo, useState } from "react";
 
import {
  LayoutDashboard,
  CloudSun,
  Thermometer,
  CloudRain,
  Wind,
  Droplets,
  Database,
  BrainCircuit,
  Search,
  Sun,
  ArrowUpRight,
  CalendarDays,
  Activity,
  LoaderCircle,
  RefreshCw,
  ChevronRight,
  Menu,
  X,
  TrendingUp,
  Gauge,
  Cloud,
  BarChart3,
  CalendarRange,
  CloudDrizzle,
  Compass,
  Download,
  MapPin,
} from "lucide-react";
 
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  BarChart,
  Bar,
  LineChart,
  Line,
  ComposedChart,
  ScatterChart,
  Scatter,
  ZAxis,
  Legend,
  PieChart,
  Pie,
  Cell,
  RadarChart,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  Radar,
} from "recharts";
 
import "./App.css";
import {
  motion,
  AnimatePresence,
  animate,
  useMotionValue,
  useMotionTemplate,
} from "framer-motion";
import { staggerContainer, riseItem, cardHover, cardTap } from "./motion/variants";

// ======================================================
// GLASS UI — transitions, skeletons, intro
// ======================================================

const prefersReducedMotion = () =>
  typeof window !== "undefined" &&
  window.matchMedia("(prefers-reduced-motion: reduce)").matches;

// Old page blurs out, new page fades in (after its skeleton)
const pageTransition = {
  initial: { opacity: 0, scale: 1.01, filter: "blur(16px)" },
  animate: {
    opacity: 1,
    scale: 1,
    filter: "blur(0px)",
    transition: { duration: 0.5, ease: [0.22, 1, 0.36, 1] },
  },
  exit: {
    opacity: 0,
    scale: 0.97,
    filter: "blur(28px)",
    transition: { duration: 0.45, ease: [0.4, 0, 0.2, 1] },
  },
};

const railSpring = { type: "spring", stiffness: 420, damping: 34 };

// Pages shown in the top glass pill bar
const QUICK_PAGES = ["Overview", "Live Weather", "Historical Data", "Machine Learning"];

// Skeleton layout for each page: rows of placeholder blocks
const SKELETONS = {
  Overview: [["stat", "stat", "stat", "stat"], ["chart-wide", "chart"], ["hero"]],
  "Live Weather": [["hero"], ["strip"], ["block"]],
  Temperature: [["stat", "stat", "stat", "stat"], ["chart-wide", "chart"], ["block"]],
  Rainfall: [["stat", "stat", "stat", "stat"], ["chart-wide", "chart"], ["block"]],
  "Wind & Humidity": [["chart", "chart"], ["chart", "chart"]],
  "Historical Data": [["table"]],
  "Machine Learning": [["block"], ["stat", "stat", "stat", "stat"], ["block"]],
  "Model Performance": [["stat", "stat", "stat", "stat"], ["table"]],
  "NWP vs No-NWP": [["stat", "stat", "stat", "stat"], ["chart"], ["chart"]],
};

const SK_FR = { stat: "1fr", chart: "1fr", "chart-wide": "1.4fr", hero: "1fr", block: "1fr", table: "1fr", strip: "1fr" };
const SK_H = { stat: 132, chart: 300, "chart-wide": 300, hero: 260, block: 220, table: 520, strip: 150 };

// Chart range options for the Overview segmented control
const RANGES = [
  { id: "6m", label: "6M", months: 6 },
  { id: "12m", label: "12M", months: 12 },
  { id: "all", label: "All", months: Infinity },
];

// Download rows as a CSV file
function exportCsv(rows, filename) {
  if (!rows?.length) return;
  const keys = Object.keys(rows[0]);
  const escape = (v) => {
    const text = v === null || v === undefined ? "" : String(v);
    return /[",\n]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
  };
  const csv = [keys.join(","), ...rows.map((r) => keys.map((k) => escape(r[k])).join(","))].join("\n");
  const url = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

function greeting() {
  const hour = new Date().getHours();
  if (hour < 12) return "Good morning";
  if (hour < 18) return "Good afternoon";
  return "Good evening";
}

function SplashContent({ message }) {
  return (
    <div className="splash-inner">
      <div className="splash-logo">
        <CloudSun size={30} />
      </div>
      <h2>
        Weather<span>Lab</span>
      </h2>
      {message && <p>{message}</p>}
      <div className="splash-progress">
        <span />
      </div>
    </div>
  );
}

function Splash({ message }) {
  return (
    <div className="splash">
      <SplashContent message={message} />
    </div>
  );
}

// Circular reveal: a hole opens in the splash and grows until the dashboard is fully visible
function IntroReveal({ onDone }) {
  const radius = useMotionValue(0);
  const mask = useMotionTemplate`radial-gradient(circle at 50% 50%, transparent ${radius}vmax, #000 calc(${radius}vmax + 1.5px))`;
  const ringSize = useMotionTemplate`calc(${radius}vmax * 2)`;

  useEffect(() => {
    if (prefersReducedMotion()) {
      onDone();
      return undefined;
    }
    const controls = animate(radius, 150, {
      duration: 1.15,
      delay: 0.35,
      ease: [0.76, 0, 0.24, 1],
      onComplete: onDone,
    });
    return () => controls.stop();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <>
      <motion.div
        className="splash"
        style={{ WebkitMaskImage: mask, maskImage: mask }}
      >
        <SplashContent message="Ready" />
      </motion.div>
      <motion.div
        className="intro-ring"
        style={{ width: ringSize, height: ringSize }}
      />
    </>
  );
}

function PageSkeleton({ page }) {
  const rows = SKELETONS[page] || SKELETONS.Overview;
  let n = 0;

  return (
    <div className="skeleton-page" aria-hidden="true">
      {rows.map((row, r) => (
        <div
          className="sk-row"
          key={r}
          style={{ gridTemplateColumns: row.map((t) => SK_FR[t]).join(" ") }}
        >
          {row.map((type, i) => (
            <div
              key={i}
              className={`sk-block sk-${type}`}
              style={{ height: SK_H[type], animationDelay: `${n++ * 45}ms` }}
            >
              <span className="sk-line sk-w40" />
              <span className="sk-line sk-w25" />
            </div>
          ))}
        </div>
      ))}
    </div>
  );
}

// Shows the page skeleton briefly, then swaps in the real content
function PageStage({ page, children }) {
  const [ready, setReady] = useState(prefersReducedMotion());

  useEffect(() => {
    if (ready) return undefined;
    const timer = setTimeout(() => setReady(true), 450);
    return () => clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <AnimatePresence mode="wait" initial={false}>
      {ready ? (
        <motion.div
          key="content"
          className="page-stage"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ duration: 0.25 }}
        >
          {children}
        </motion.div>
      ) : (
        <motion.div
          key="skeleton"
          exit={{ opacity: 0, filter: "blur(6px)" }}
          transition={{ duration: 0.2 }}
        >
          <PageSkeleton page={page} />
        </motion.div>
      )}
    </AnimatePresence>
  );
}
 
const API = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

// Read a JSON body without throwing when the server returns HTML or nothing
async function readJson(response) {
  try {
    return await response.json();
  } catch {
    return null;
  }
}

// Number or null: never turns a missing value into 0
function toNum(value) {
  if (value === null || value === undefined || value === "") return null;
  const n = Number(value);
  return Number.isFinite(n) ? n : null;
}

function finiteValues(rows, key) {
  return rows.map((row) => toNum(row[key])).filter((v) => v !== null);
}

function minOf(values) {
  return values.length ? Math.min(...values) : null;
}

function maxOf(values) {
  return values.length ? Math.max(...values) : null;
}

function fixed(value, digits) {
  return value === null || value === undefined ? null : Number(value).toFixed(digits);
}

// Same rainy-day threshold the ML training scripts use (RAIN_THRESHOLD)
const RAIN_DAY_MM = 0.1;

// Today's date in Amman as YYYY-MM-DD
function ammanToday() {
  return new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Amman" }).format(new Date());
}

function daysBetween(fromIso, toIso) {
  return Math.round((new Date(`${toIso}T00:00:00Z`) - new Date(`${fromIso}T00:00:00Z`)) / 86400000);
}
 
const navigation = [
  { title: "Overview", icon: LayoutDashboard },
  { title: "Live Weather", icon: CloudSun },
  { title: "Temperature", icon: Thermometer },
  { title: "Rainfall", icon: CloudRain },
  { title: "Wind & Humidity", icon: Wind },
  { title: "Historical Data", icon: Database },
  { title: "Machine Learning", icon: BrainCircuit },
  { title: "Model Performance", icon: Activity },
  { title: "NWP vs No-NWP", icon: BarChart3 },
];
 
const descriptions = {
  Overview: "Historical weather intelligence and environmental insights.",
  "Live Weather": "Current weather conditions and upcoming forecasts.",
  Temperature: "Explore temperature behavior and historical trends.",
  Rainfall: "Precipitation patterns and rainfall distribution.",
  "Wind & Humidity": "Atmospheric wind and humidity analysis.",
  "Historical Data": "Explore the complete historical weather database.",
  "Machine Learning": "Weather prediction powered by machine learning.",
  "Model Performance": "Evaluate and compare machine learning models.",
  "NWP vs No-NWP": "Compare forecasting with and without NWP features.",
};
 
const modelLabels = {
  temperature_2m_mean: "Mean Temperature",
  temperature_2m_max: "Maximum Temperature",
  temperature_2m_min: "Minimum Temperature",
  precipitation_sum: "Precipitation",
  relative_humidity_2m_mean: "Relative Humidity",
  wind_speed_10m_max: "Wind Speed",
};
 
const modelUnits = {
  temperature_2m_mean: "°C",
  temperature_2m_max: "°C",
  temperature_2m_min: "°C",
  precipitation_sum: "mm",
  relative_humidity_2m_mean: "%",
  wind_speed_10m_max: "km/h",
};
 
const modelIcons = {
  temperature_2m_mean: Thermometer,
  temperature_2m_max: Sun,
  temperature_2m_min: Thermometer,
  precipitation_sum: CloudRain,
  relative_humidity_2m_mean: Droplets,
  wind_speed_10m_max: Wind,
};
 
const modelColors = {
  temperature_2m_mean: "orange",
  temperature_2m_max: "yellow",
  temperature_2m_min: "orange",
  precipitation_sum: "blue",
  relative_humidity_2m_mean: "cyan",
  wind_speed_10m_max: "violet",
};
 
// ======================================================
// MAIN APPLICATION
// ======================================================
 
function App() {
  const [summary, setSummary] = useState(null);
  const [weather, setWeather] = useState([]);
 
  const [live, setLive] = useState(null);
  const [forecast, setForecast] = useState([]);
  const [hourly, setHourly] = useState([]);
  const [airQuality, setAirQuality] = useState(null);
  const [liveError, setLiveError] = useState("");
 
  const [mlData, setMlData] = useState(null);
  const [comparisonData, setComparisonData] = useState(null);
  const [analytics, setAnalytics] = useState(null);
  const [analyticsLoading, setAnalyticsLoading] = useState(false);
  const [analyticsError, setAnalyticsError] = useState("");
 
  const [activePage, setActivePage] = useState("Overview");
 
  const [loading, setLoading] = useState(true);
  const [liveLoading, setLiveLoading] = useState(false);
  const [mlLoading, setMlLoading] = useState(false);
  const [comparisonLoading, setComparisonLoading] = useState(false);
 
  const [error, setError] = useState("");
  const [mlError, setMlError] = useState("");
  const [comparisonError, setComparisonError] = useState("");
 
  const [search, setSearch] = useState("");
  const [mobileMenu, setMobileMenu] = useState(false);
  const [yearFilter, setYearFilter] = useState("All");
  const [range, setRange] = useState("12m");

  // Intro reveal plays once per browser session
  const [introDone, setIntroDone] = useState(() => {
    try {
      return sessionStorage.getItem("wl-intro") === "1";
    } catch {
      return false;
    }
  });

  function finishIntro() {
    setIntroDone(true);
    try {
      sessionStorage.setItem("wl-intro", "1");
    } catch {
      /* storage unavailable */
    }
  }

 
  // ====================================================
  // HISTORICAL DATA
  // ====================================================
 
  async function loadHistoricalData() {
    setLoading(true);
    setError("");
 
    try {
      const [summaryResponse, weatherResponse] = await Promise.all([
        fetch(`${API}/api/weather/summary`),
        fetch(`${API}/api/weather`),
      ]);
 
      if (!summaryResponse.ok || !weatherResponse.ok) {
        throw new Error("Unable to connect to the weather API.");
      }
 
      const summaryResult = await summaryResponse.json();
      const weatherResult = await weatherResponse.json();
 
      setSummary(summaryResult.data);
      setWeather(weatherResult.data || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }
 
  // ====================================================
  // LIVE WEATHER
  // ====================================================
 
  async function loadLiveWeather() {
    setLiveLoading(true);
    setLiveError("");
 
    try {
      const url =
        "https://api.open-meteo.com/v1/forecast" +
        "?latitude=31.9539&longitude=35.9106" +
                "&current=temperature_2m,relative_humidity_2m,apparent_temperature," +
        "precipitation,weather_code,wind_speed_10m,wind_direction_10m,is_day,pressure_msl" +
        "&hourly=temperature_2m,precipitation_probability,weather_code" +
        "&daily=weather_code,temperature_2m_max,temperature_2m_min," +
        "precipitation_sum,wind_speed_10m_max" +
        "&timezone=Asia%2FAmman&forecast_days=7";
 
      // Air quality is optional: its failure must not hide the weather
      const [response, airResponse] = await Promise.all([
        fetch(url),
        fetch("https://air-quality-api.open-meteo.com/v1/air-quality?latitude=31.9539&longitude=35.9106&current=us_aqi,european_aqi&timezone=Asia%2FAmman")
          .catch(() => null),
      ]);
 
      if (!response.ok) {
        throw new Error("Live weather unavailable");
      }
 
      const result = await response.json();
      const airResult = airResponse?.ok ? await readJson(airResponse) : null;
 
      setLive(result.current);
      setAirQuality(airResult?.current || null);
 
      // Times are Amman local strings ("2026-12-10T16:45"). Compare them as
      // strings from the start of the current hour, so the hour in progress
      // is the one labelled "Now" and the browser's own time zone is ignored.
      const currentHour = `${result.current.time.slice(0, 13)}:00`;
      const nextHours = result.hourly.time
        .map((time, index) => ({
          time,
          temperature: result.hourly.temperature_2m[index],
          rainChance: result.hourly.precipitation_probability[index],
          code: result.hourly.weather_code[index],
        }))
        .filter((item) => item.time >= currentHour)
        .slice(0, 6);
      setHourly(nextHours);
 
      setForecast(
        result.daily.time.map((date, index) => ({
          date,
          code: result.daily.weather_code[index],
          max: result.daily.temperature_2m_max[index],
          min: result.daily.temperature_2m_min[index],
          rain: result.daily.precipitation_sum[index],
          wind: result.daily.wind_speed_10m_max[index],
        }))
      );
    } catch (err) {
      console.error(err);
      setLiveError(err.message || "Live weather unavailable");
    } finally {
      setLiveLoading(false);
    }
  }
 
  // ====================================================
  // MACHINE LEARNING PREDICTIONS
  // ====================================================
 
  async function loadMLData() {
    setMlLoading(true);
    setMlError("");
 
    try {
      const response = await fetch(`${API}/api/ml/predict`);
 
      const result = await readJson(response);

      if (!response.ok || !result) {
        throw new Error(result?.detail || `Unable to load ML predictions (HTTP ${response.status}).`);
      }
 
      setMlData(result);
    } catch (err) {
      setMlError(err.message);
    } finally {
      setMlLoading(false);
    }
  }
 
  // ====================================================
  // MODEL COMPARISON
  // ====================================================
 
  async function loadComparisonData() {
    setComparisonLoading(true);
    setComparisonError("");
 
    try {
      const response = await fetch(`${API}/api/models/comparison`);
 
      const result = await readJson(response);

      if (!response.ok || !result) {
        throw new Error(result?.detail || `Unable to load comparison data (HTTP ${response.status}).`);
      }
 
      setComparisonData(result);
    } catch (err) {
      setComparisonError(err.message);
    } finally {
      setComparisonLoading(false);
    }
  }
 
  // ====================================================
  // ADVANCED ANALYTICS API
  // ====================================================
 
  async function loadAnalyticsData() {
    setAnalyticsLoading(true);
    setAnalyticsError("");
 
    try {
      const endpoints = [
        `${API}/api/analytics/monthly-profile`,
        `${API}/api/analytics/seasonal`,
        `${API}/api/analytics/heatmap`,
        `${API}/api/analytics/heatmap?metric=precipitation_sum`,
        `${API}/api/analytics/correlation`,
      ];
      // Each endpoint is independent: one failure no longer hides the others
      const settled = await Promise.allSettled(
        endpoints.map(async (url) => {
          const response = await fetch(url);
          if (!response.ok) throw new Error(`HTTP ${response.status}`);
          return readJson(response);
        })
      );
      const [monthly, seasonal, temperatureHeatmap, rainfallHeatmap, correlation] =
        settled.map((item) => (item.status === "fulfilled" ? item.value : null));
      const failedCount = settled.filter((item) => item.status === "rejected").length;
      if (failedCount === settled.length) throw new Error("Analytics API unavailable.");
      if (failedCount) setAnalyticsError(`${failedCount} of ${settled.length} analytics endpoints failed.`);
      setAnalytics({ monthly, seasonal, temperatureHeatmap, rainfallHeatmap, correlation });
    } catch (err) {
      setAnalyticsError(err.message || "Unable to load advanced analytics.");
    } finally {
      setAnalyticsLoading(false);
    }
  }
 
  // ====================================================
  // INITIAL LOAD
  // ====================================================
 
  useEffect(() => {
    loadHistoricalData();
    loadLiveWeather();
    loadAnalyticsData();
  }, []);
 
  // ====================================================
  // LOAD ML PAGES WHEN OPENED
  // ====================================================
 
  useEffect(() => {
    // Reload when the cached prediction was generated on an earlier day
    if (activePage === "Machine Learning" && (!mlData || (mlData.today && mlData.today !== ammanToday()))) {
      loadMLData();
    }
 
    if (
      (activePage === "Model Performance" ||
        activePage === "NWP vs No-NWP") &&
      !comparisonData
    ) {
      loadComparisonData();
    }
  }, [activePage]);
 
  // ====================================================
  // MONTHLY AGGREGATION
  // ====================================================
 
  const monthlyData = useMemo(() => {
    const groups = {};
 
    weather.forEach((item) => {
      const month = item.time.substring(0, 7);
 
      if (!groups[month]) {
        groups[month] = {
          month,
          temperatures: [],
          rainfall: [],
          humidity: [],
          wind: [],
          days: 0,
        };
      }

      const group = groups[month];
      group.days += 1;

      // Missing values are skipped, never counted as 0
      const temperature = toNum(item.temperature_2m_mean);
      const rain = toNum(item.precipitation_sum);
      const humidity = toNum(item.relative_humidity_2m_mean);
      const wind = toNum(item.wind_speed_10m_max);

      if (temperature !== null) group.temperatures.push(temperature);
      if (rain !== null) group.rainfall.push(rain);
      if (humidity !== null) group.humidity.push(humidity);
      if (wind !== null) group.wind.push(wind);
    });
 
    return Object.values(groups).map((item) => {
      const [year, month] = item.month.split("-").map(Number);
      const daysInMonth = new Date(Date.UTC(year, month, 0)).getUTCDate();

      return {
        month: item.month,
        temperature: item.temperatures.length ? average(item.temperatures) : null,
        rainfall: item.rainfall.length ? item.rainfall.reduce((a, b) => a + b, 0) : null,
        humidity: item.humidity.length ? average(item.humidity) : null,
        wind: item.wind.length ? average(item.wind) : null,
        // A month is partial when it has fewer recorded days than calendar days
        // (typically the current month, which is still being collected).
        partial: item.days < daysInMonth,
        rainDays: item.rainfall.length,
      };
    });
  }, [weather]);
 
  // ====================================================
  // FILTERS
  // ====================================================
 
  const years = useMemo(
    () => [
      ...new Set(
        weather.map((item) => item.time.substring(0, 4))
      ),
    ],
    [weather]
  );
 
  const filteredWeather = useMemo(() => {
    return weather.filter((item) => {
      const matchesYear =
        yearFilter === "All" ||
        item.time.startsWith(yearFilter);
 
      const matchesSearch = item.time.includes(search.trim());
 
      return matchesYear && matchesSearch;
    });
  }, [weather, yearFilter, search]);
 
  // ====================================================
  // LOADING SCREEN
  // ====================================================
 
  // Only the first load shows the splash; refreshes keep the dashboard on screen
  if (loading && !summary) {
    return <Splash message="Loading weather intelligence..." />;
  }

  // ====================================================
  // CONNECTION ERROR
  // ====================================================

  if (!summary) {
    return (
      <div className="loading-screen">
        <CloudSun size={45} />
        <h2>Connection Error</h2>
        <p>{error || "Unable to load weather data"}</p>
 
        <button
          className="primary-button"
          onClick={loadHistoricalData}
        >
          <RefreshCw size={16} />
          Try Again
        </button>
      </div>
    );
  }
 
  // ====================================================
  // DASHBOARD
  // ====================================================
 
  return (
    <>
    {!introDone && <IntroReveal onDone={finishIntro} />}
    <div className="dashboard">

      <style>{`.heatmap-scroll{width:100%;overflow-x:auto}.heatmap-grid{display:grid;gap:2px;min-width:680px}.analytics-heatmap{overflow:hidden}.analytics-heatmap .data-source{margin-top:14px}`}</style>
      {mobileMenu && (
        <button
          className="mobile-overlay"
          onClick={() => setMobileMenu(false)}
          aria-label="Close menu"
        />
      )}
 
      {/* SIDEBAR */}
 
      <aside className={`sidebar ${mobileMenu ? "sidebar-open" : ""}`}>
 
        <div className="brand">
          <div className="brand-icon">
            <CloudSun size={25} />
          </div>
 
          <div>
            <h2>
              Weather<span>Lab</span>
            </h2>
 
            <p>ANALYTICS PLATFORM</p>
          </div>
 
          <button
            className="close-menu"
            onClick={() => setMobileMenu(false)}
          >
            <X size={19} />
          </button>
        </div>
 
        <div className="workspace">
          <span className="workspace-dot" />
          Amman Weather Station
        </div>
 
        <p className="nav-label">WORKSPACE</p>
 
        <nav className="navigation">
          {navigation.map(({ title, icon: Icon }) => (
            <button
              key={title}
              className={`nav-item ${
                activePage === title ? "active" : ""
              }`}
              onClick={() => {
                setActivePage(title);
                setMobileMenu(false);
              }}
            >
              {activePage === title && (
                <motion.span
                  layoutId="rail-active"
                  className="rail-active"
                  transition={railSpring}
                />
              )}

              <Icon size={19} />

              <span className="nav-text">{title}</span>

              <span className="nav-tooltip">{title}</span>
            </button>
          ))}
        </nav>
 
        <div className="sidebar-bottom">
          <div className="profile">
            <div className="profile-avatar">WA</div>
 
            <div>
              <h4>Weather Analytics</h4>
              <p>Research Dashboard</p>
            </div>
          </div>
        </div>
      </aside>
 
      {/* MAIN CONTENT */}
 
      <main className="main-content">
 
        <header className="glass-topbar">
          <div className="topbar-side">
            <button
              className="menu-button round-button"
              onClick={() => setMobileMenu(true)}
              aria-label="Open menu"
            >
              <Menu size={17} />
            </button>

            <div className="round-button brand-dot" title="WeatherLab">
              <CloudSun size={16} />
            </div>

            <button
              className="round-button"
              title="Refresh data"
              aria-label="Refresh data"
              onClick={() => {
                loadHistoricalData();
                loadLiveWeather();
                loadAnalyticsData();

                if (activePage === "Machine Learning") {
                  loadMLData();
                }

                if (
                  activePage === "Model Performance" ||
                  activePage === "NWP vs No-NWP"
                ) {
                  loadComparisonData();
                }
              }}
            >
              <RefreshCw size={15} />
            </button>
          </div>

          <nav className="top-pills" aria-label="Quick navigation">
            {QUICK_PAGES.map((title) => {
              const Icon = navigation.find((n) => n.title === title)?.icon;
              return (
                <button
                  key={title}
                  className={`top-pill ${activePage === title ? "active" : ""}`}
                  onClick={() => setActivePage(title)}
                >
                  {activePage === title && (
                    <motion.span
                      layoutId="top-pill-bg"
                      className="top-pill-bg"
                      transition={railSpring}
                    />
                  )}
                  <span className="top-pill-label">
                    {Icon && <Icon size={13} />}
                    {title}
                  </span>
                </button>
              );
            })}
          </nav>

          <div className="topbar-side topbar-right">
            <div className="location-chip" title="Station location">
              <MapPin size={13} />
              Amman
            </div>

            <div
              className="avatar-chip"
              title={error ? "Database unreachable" : "Database connected"}
            >
              WA
              <i className={error ? "is-off" : ""} />
            </div>
          </div>
        </header>

        <div className="page-head">
          <div>
            <h1>
              {activePage === "Overview"
                ? `${greeting()}, Amman`
                : activePage}
            </h1>

            <p className="page-description">
              {descriptions[activePage]}
            </p>
          </div>

          {activePage === "Overview" && (
            <div className="page-head-actions">
              <div className="segmented" role="tablist" aria-label="Chart range">
                {RANGES.map((r) => (
                  <button
                    key={r.id}
                    role="tab"
                    aria-selected={range === r.id}
                    className={range === r.id ? "on" : ""}
                    onClick={() => setRange(r.id)}
                  >
                    {range === r.id && (
                      <motion.span
                        layoutId="segmented-bg"
                        className="segmented-bg"
                        transition={railSpring}
                      />
                    )}
                    <span>{r.label}</span>
                  </button>
                ))}
              </div>

              <button
                className="ghost-button"
                onClick={() => exportCsv(weather, "amman-weather.csv")}
                disabled={!weather.length}
              >
                <Download size={13} />
                Export
              </button>
            </div>
          )}
        </div>
 
        {error && (
          <div className="glass-alert" role="status">
            Refresh failed: {error}
          </div>
        )}

        <AnimatePresence mode="wait">
          <motion.div
            key={activePage}
            variants={pageTransition}
            initial="initial"
            animate="animate"
            exit="exit"
          >
          <PageStage page={activePage}>

        {/* OVERVIEW */}
 
        {activePage === "Overview" && (
          <Overview
            summary={summary}
            weather={weather}
            monthlyData={monthlyData}
            analytics={analytics}
            range={range}
            onNavigate={setActivePage}
          />
        )}
 
        {/* LIVE WEATHER */}
 
        {activePage === "Live Weather" && (
          <LiveWeather
            live={live}
            forecast={forecast}
            hourly={hourly}
            airQuality={airQuality}
            loading={liveLoading}
            error={liveError}
            refresh={loadLiveWeather}
          />
        )}
 
        {/* TEMPERATURE */}
 
        {activePage === "Temperature" && (
          <TemperatureAnalytics
            monthlyData={monthlyData}
            analytics={analytics}
            loading={analyticsLoading}
            error={analyticsError}
            weather={weather}
          />
        )}
 
        {/* RAINFALL */}
 
        {activePage === "Rainfall" && (
          <RainfallAnalytics
            monthlyData={monthlyData}
            analytics={analytics}
            loading={analyticsLoading}
            error={analyticsError}
            weather={weather}
          />
        )}
 
        {/* WIND AND HUMIDITY */}
 
        {activePage === "Wind & Humidity" && (
          <WindHumidity data={monthlyData} analytics={analytics} weather={weather} />
        )}
 
        {/* HISTORICAL DATA */}
 
        {activePage === "Historical Data" && (
          <HistoricalData
            data={filteredWeather}
            years={years}
            yearFilter={yearFilter}
            setYearFilter={setYearFilter}
            search={search}
            setSearch={setSearch}
          />
        )}
 
        {/* MACHINE LEARNING */}
 
        {activePage === "Machine Learning" && (
          <MachineLearning
            data={mlData}
            loading={mlLoading}
            error={mlError}
            refresh={loadMLData}
          />
        )}
 
        {/* MODEL PERFORMANCE */}
 
        {activePage === "Model Performance" && (
          <ModelPerformance
            data={comparisonData}
            loading={comparisonLoading}
            error={comparisonError}
            refresh={loadComparisonData}
          />
        )}
 
        {/* NWP COMPARISON */}
 
        {activePage === "NWP vs No-NWP" && (
          <NWPComparison
            data={comparisonData}
            loading={comparisonLoading}
            error={comparisonError}
            refresh={loadComparisonData}
          />
        )}
 
          </PageStage>
          </motion.div>
        </AnimatePresence>

        <footer className="footer">
          <span>WEATHER ANALYTICS PLATFORM</span>
          <span>Python · React · SQLite · Machine Learning</span>
        </footer>
 
      </main>
    </div>
    </>
  );
}
 
// ======================================================
// OVERVIEW
// ======================================================
 
function Overview({ summary, weather, monthlyData, analytics, range = "12m", onNavigate }) {
  const months = RANGES.find((r) => r.id === range)?.months ?? 12;
  const chartData = Number.isFinite(months) ? monthlyData.slice(-months) : monthlyData;

  // Last 12 complete months, for the sparklines in the stat cards
  const complete = monthlyData.filter((m) => !m.partial).slice(-12);
  const trendOf = (key) =>
    complete.map((m) => ({ v: m[key] })).filter((p) => Number.isFinite(p.v));

  return (
    <>
 
            <motion.section
        className="stats-grid"
        variants={staggerContainer(0.08)}
        initial="hidden"
        animate="visible"
      >
 
        <StatCard
          title="Average Temperature"
          trend={trendOf("temperature")}
          value={summary.avg_temperature}
          unit="°C"
          icon={Thermometer}
          color="orange"
        />
 
        <StatCard
          title="Maximum Temperature"
          trend={trendOf("temperature")}
          trendLabel="Monthly mean, last 12 months"
          value={summary.max_temperature}
          unit="°C"
          icon={Sun}
          color="yellow"
        />
 
        <StatCard
          title="Total Rainfall"
          trend={trendOf("rainfall")}
          value={summary.total_rainfall}
          unit="mm"
          icon={CloudRain}
          color="blue"
        />
 
        <StatCard
          title="Average Humidity"
          trend={trendOf("humidity")}
          value={summary.avg_humidity}
          unit="%"
          icon={Droplets}
          color="cyan"
        />
 
            </motion.section>
 
            <motion.section
        className="charts-grid"
        variants={riseItem}
        initial="hidden"
        animate="visible"
      >
 
        <ChartPanel
          title="Temperature Trends"
          subtitle={`Monthly mean temperature · ${range === "all" ? "full record" : `last ${months} months`}`}
          data={chartData}
          dataKey="temperature"
          color="#f6a45b"
          unit="°C"
        />
 
        <ChartPanel
          title="Rainfall Analysis"
          subtitle={`Monthly precipitation · ${range === "all" ? "full record" : `last ${months} months`}`}
          data={chartData}
          dataKey="rainfall"
          color="#53a9e8"
          unit="mm"
          type="bar"
        />
 
            </motion.section>
 
      <div style={{ marginTop: 20 }}>
      <section className="hero-card hero-compact">
 
        <div className="hero-content">
 
          <div className="hero-location">
            <Sun size={17} />
            {greeting().toUpperCase()} · HISTORICAL CLIMATE OVERVIEW
          </div>
 
          <h2>
            Understanding
            <br />
            Amman's Climate.
          </h2>
 
          <p>
            Explore more than a decade of weather observations through
            advanced analytics and machine learning.
          </p>
 
          <div className="hero-footer">
 
            <div>
              <span>DATA COVERAGE</span>
 
              <strong>
                {summary.first_date} — {summary.last_date}
              </strong>
            </div>
 
            <div className="hero-status">
              <span />
              Database Connected
            </div>
 
          </div>
        </div>
 
      </section>
      </div>

      {analytics && (
        <section className="charts-grid">
          <ChartPanel
            title="Seasonal Temperature Profile"
            subtitle="Average temperature across the four climatological seasons."
            data={extractRows(analytics.seasonal)}
            dataKey="avg_temperature"
            color="#f6a45b"
            unit="°C"
            labelKey="season"
          />
          <ChartPanel
            title="Monthly Climate Normal"
            subtitle="Average temperature by calendar month across the historical record."
            data={extractRows(analytics.monthly)}
            dataKey="avg_temperature"
            color="#e8a45e"
            unit="°C"
            labelKey="month_name"
          />
        </section>
      )}
 
      <SectionHeading
        title="Explore Your Data"
        subtitle="Navigate through the weather intelligence platform."
      />
 
            <motion.section
        className="quick-grid"
        variants={staggerContainer(0.08)}
        initial="hidden"
        animate="visible"
      >
 
        {[
          ["Live Weather", CloudSun, "Current conditions and forecast"],
          ["Historical Data", Database, "Browse all recorded observations"],
          ["Machine Learning", BrainCircuit, "Explore weather predictions"],
          ["Model Performance", Activity, "Evaluate model accuracy"],
        ].map(([title, Icon, subtitle]) => (
 
                    <motion.button
            className="quick-card"
            key={title}
            onClick={() => onNavigate(title)}
            variants={riseItem}
            whileHover={cardHover}
            whileTap={cardTap}
          >
            <Icon size={23} />
            <h3>{title}</h3>
            <p>{subtitle}</p>
            <ChevronRight size={18} />
                    </motion.button>
 
        ))}
 
           </motion.section>
 
      <section className="panel records-panel">
 
        <PanelHeader
          title="Recent Weather Observations"
          subtitle="Latest records from your dataset."
        />
 
        <WeatherTable
          data={[...weather].reverse().slice(0, 7)}
        />
 
      </section>
    </>
  );
}
 
// ======================================================
// LIVE WEATHER
// ======================================================
 
function weatherCondition(code, isDay = 1) {
  if (code === 0) return { label: "Clear sky", icon: isDay ? "☀️" : "🌙" };
  if ([1, 2].includes(code)) return { label: "Mainly clear", icon: isDay ? "🌤️" : "☁️" };
  if (code === 3) return { label: "Overcast", icon: "☁️" };
  if ([45, 48].includes(code)) return { label: "Fog", icon: "🌫️" };
  if ([51, 53, 55, 56, 57].includes(code)) return { label: "Drizzle", icon: "🌦️" };
  if ([61, 63, 65, 66, 67, 80, 81, 82].includes(code)) return { label: "Rain", icon: "🌧️" };
  if ([71, 73, 75, 77, 85, 86].includes(code)) return { label: "Snow", icon: "❄️" };
  if ([95, 96, 99].includes(code)) return { label: "Thunderstorm", icon: "⛈️" };
  return { label: "Conditions unavailable", icon: "🌡️" };
}
 
function aqiDescription(value) {
  if (value == null) return { label: "Unavailable", detail: "Air-quality data is not available right now." };
  if (value <= 50) return { label: "Good", detail: "Air quality is satisfactory." };
  if (value <= 100) return { label: "Moderate", detail: "Air quality is acceptable for most people." };
  if (value <= 150) return { label: "Unhealthy for sensitive groups", detail: "Sensitive groups may need to reduce prolonged outdoor exertion." };
  if (value <= 200) return { label: "Unhealthy", detail: "Some people may experience health effects." };
  if (value <= 300) return { label: "Very unhealthy", detail: "Limit prolonged outdoor activity." };
  return { label: "Hazardous", detail: "Avoid prolonged outdoor activity." };
}
 
function LiveWeather({ live, forecast, hourly, airQuality, loading, error, refresh }) {
  if (loading && !live) {
    return <div className="panel empty-state"><LoaderCircle className="loader" /><p>Loading live weather...</p></div>;
  }
 
  if (!live) {
    return <div className="panel empty-state"><CloudSun size={42} /><h3>Live weather unavailable</h3><p>{error || "Check your internet connection and try again."}</p><button className="primary-button" onClick={refresh}>Retry</button></div>;
  }
 
  const currentCondition = weatherCondition(live.weather_code, live.is_day);
  const aqi = aqiDescription(airQuality?.us_aqi);
  const updatedAt = live.time ? new Date(live.time).toLocaleString("en", { weekday: "short", hour: "2-digit", minute: "2-digit" }) : "—";
 
  return (
    <div className="live-weather-page">
      {error && <div className="glass-alert" role="status">Refresh failed, showing the last loaded data: {error}</div>}
      <section className="live-now-card">
        <div className="live-now-top"><span className="live-status"><i /> LIVE WEATHER</span><button className="live-refresh" onClick={refresh} title="Refresh live weather"><RefreshCw size={17} /> Refresh</button></div>
        <div className="live-now-main">
          <div className="live-now-copy">
            <p className="live-city">Amman, Jordan</p>
            <div className="live-big-temp">{Math.round(live.temperature_2m)}<span>°</span></div>
            <p className="live-condition">{currentCondition.label}</p>
            <p className="live-feels">Feels like {live.apparent_temperature}°C</p>
          </div>
          <div className="live-weather-symbol">{currentCondition.icon}</div>
        </div>
        <div className="live-now-bottom"><span>H: {forecast[0]?.max ?? "—"}°</span><span>L: {forecast[0]?.min ?? "—"}°</span><span>Updated {updatedAt}</span></div>
      </section>
 
      <section className="live-section-card">
        <div className="live-section-heading"><div><h3>Hourly Forecast</h3><p>Weather over the next hours</p></div><span>Next 6 hours</span></div>
        <div className="hourly-strip">
          {hourly?.length ? hourly.map((hour, index) => {
            const condition = weatherCondition(hour.code);
            return <div className="hourly-item rise" key={hour.time} style={{ animationDelay: `${index * 70}ms` }}><span className="hourly-time">{index === 0 ? "Now" : new Date(hour.time).toLocaleTimeString("en", { hour: "numeric", hour12: true })}</span><span className="hourly-icon">{condition.icon}</span><strong>{Math.round(hour.temperature)}°</strong><small>{hour.rainChance ?? 0}% rain</small></div>;
          }) : <p className="live-muted">Hourly forecast is unavailable.</p>}
        </div>
      </section>
 
      <section className="live-section-card">
        <div className="live-section-heading"><div><h3>7-Day Forecast</h3><p>Daily conditions in Amman</p></div><span>7 days</span></div>
        <div className="live-forecast-list">
          {forecast.map((day, index) => {
            const condition = weatherCondition(day.code);
            return <div className="live-day-row rise" key={day.date} style={{ animationDelay: `${index * 60}ms` }}><strong className="live-day-name">{index === 0 ? "Today" : new Date(day.date + "T12:00:00").toLocaleDateString("en", { weekday: "short" })}</strong><span className="live-day-condition"><b>{condition.icon}</b><small>{condition.label}</small></span><div className="live-day-rain">{day.rain > 0 ? `💧 ${day.rain} mm` : "—"}</div><div className="live-day-temps"><strong>{Math.round(day.max)}°</strong><span>{Math.round(day.min)}°</span></div></div>;
          })}
        </div>
        {forecast.length > 0 && <div className="live-temp-chart"><ResponsiveContainer width="100%" height={190}><LineChart data={forecast} margin={{ top: 14, right: 10, left: 0, bottom: 0 }}><CartesianGrid stroke="#ffffff12" vertical={false} /><XAxis dataKey="date" tickFormatter={(value) => new Date(value + "T12:00:00").toLocaleDateString("en", { weekday: "short" })} stroke="#8294ae" tickLine={false} axisLine={false} /><YAxis hide domain={[(dataMin) => Math.floor(dataMin - 3), (dataMax) => Math.ceil(dataMax + 3)]} /><Tooltip contentStyle={{ background: "#17243b", border: "1px solid #344760", borderRadius: 12, color: "#fff" }} labelFormatter={(value) => new Date(value + "T12:00:00").toLocaleDateString("en", { weekday: "long", month: "short", day: "numeric" })} formatter={(value, name) => [`${Math.round(value)}°C`, name === "max" ? "High" : "Low"]} /><Line type="monotone" dataKey="max" name="max" stroke="#f6b65e" strokeWidth={3} dot={{ r: 4, fill: "#f6b65e", strokeWidth: 0 }} /><Line type="monotone" dataKey="min" name="min" stroke="#8eb6e8" strokeWidth={3} dot={{ r: 4, fill: "#8eb6e8", strokeWidth: 0 }} /></LineChart></ResponsiveContainer></div>}
      </section>
 
      <section className="live-section-card">
        <div className="live-section-heading"><div><h3>Weather Details</h3><p>Current atmospheric measurements</p></div></div>
        <div className="live-details-grid">
          <div className="live-detail-tile"><span>💧</span><small>Humidity</small><strong>{live.relative_humidity_2m}%</strong></div>
          <div className="live-detail-tile"><span>💨</span><small>Wind speed</small><strong>{live.wind_speed_10m} <em>km/h</em></strong></div>
          <div className="live-detail-tile"><span>🧭</span><small>Wind direction</small><strong>{live.wind_direction_10m}°</strong></div>
          <div className="live-detail-tile"><span>🌧️</span><small>Precipitation</small><strong>{live.precipitation} <em>mm</em></strong></div>
          <div className="live-detail-tile"><span>🌡️</span><small>Pressure</small><strong>{live.pressure_msl} <em>hPa</em></strong></div>
        </div>
      </section>
 
      <section className="live-section-card live-air-card">
        <div className="live-section-heading"><div><h3>Air Quality</h3><p>US Air Quality Index · Open-Meteo</p></div><span className="aqi-value">{airQuality?.us_aqi ?? "—"}</span></div>
        <div className="aqi-status-row"><strong>{aqi.label}</strong><span className={`aqi-meter aqi-${airQuality?.us_aqi == null ? "na" : airQuality.us_aqi <= 50 ? "good" : airQuality.us_aqi <= 100 ? "moderate" : airQuality.us_aqi <= 150 ? "sensitive" : airQuality.us_aqi <= 200 ? "unhealthy" : "poor"}`} /></div>
        <p className="live-air-description">{aqi.detail}</p>
      </section>
      <p className="data-source">Live weather and forecast data: Open-Meteo. Air quality is shown only when the live air-quality service returns a value. Forecasts are not historical observations.</p>
    </div>
  );
}
 
// ======================================================
// HISTORICAL ANALYSIS
// ======================================================
 
function AnalysisPage({
  title,
  description,
  data,
  dataKey,
  color,
  unit,
  icon: Icon,
}) {
  const values = data
    .map((item) => item[dataKey])
    .filter(Number.isFinite);
 
  const average = values.length
    ? values.reduce((a, b) => a + b, 0) / values.length
    : 0;
 
  const maximum = values.length
    ? Math.max(...values)
    : 0;
 
  return (
    <>
      <section className="stats-grid">
 
        <StatCard
          title="Monthly Average"
          value={average.toFixed(2)}
          unit={unit}
          icon={Icon}
          color="orange"
        />
 
        <StatCard
          title="Highest Monthly Value"
          value={maximum.toFixed(2)}
          unit={unit}
          icon={TrendingUp}
          color="blue"
        />
 
        <StatCard
          title="Data Points"
          value={values.length}
          unit="months"
          icon={Database}
          color="cyan"
        />
 
        <StatCard
          title="Historical Records"
          value={data.length}
          unit="groups"
          icon={Activity}
          color="yellow"
        />
 
      </section>
 
      <ChartPanel
        title={title}
        subtitle={description}
        data={data}
        dataKey={dataKey}
        color={color}
        unit={unit}
      />
 
      <section className="panel records-panel">
 
        <PanelHeader
          title="Monthly Breakdown"
          subtitle="Aggregated historical observations."
        />
 
        <div className="table-wrapper">
 
          <table>
            <thead>
              <tr>
                <th>Month</th>
                <th>{title}</th>
              </tr>
            </thead>
 
            <tbody>
              {data.slice(-24).reverse().map((item) => (
                <tr key={item.month}>
                  <td>{item.month}</td>
 
                  <td>
                    {Number(item[dataKey]).toFixed(2)} {unit}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
 
        </div>
 
      </section>
    </>
  );
}
 
// ======================================================
// ADVANCED ANALYTICS COMPONENTS
// ======================================================
 
function extractRows(payload) {
  if (!payload) return [];
  if (Array.isArray(payload)) return payload;
  if (Array.isArray(payload.data)) return payload.data;
  if (payload.data && typeof payload.data === "object") return extractRows(payload.data);
  if (Array.isArray(payload.results)) return payload.results;
  if (Array.isArray(payload.monthly)) return payload.monthly;
  if (Array.isArray(payload.seasons)) return payload.seasons;
  return [];
}
 
function firstNumber(row, keys) {
  for (const key of keys) {
    const value = Number(row?.[key]);
    if (row?.[key] !== null && row?.[key] !== undefined && Number.isFinite(value)) return value;
  }
  return null;
}
 
function normalizeMonthlyProfile(payload) {
  return extractRows(payload).map((row, index) => ({
    ...row,
    month_label: row.month_name || row.month_label || row.month || String(index + 1),
    avg_temperature: firstNumber(row, ["avg_temperature", "average_temperature", "temperature_mean", "avg_temp"]),
    avg_max_temperature: firstNumber(row, ["avg_max_temperature", "avg_temperature_max", "temperature_max_mean", "avg_max_temp"]),
    avg_min_temperature: firstNumber(row, ["avg_min_temperature", "avg_temperature_min", "temperature_min_mean", "avg_min_temp"]),
    total_rainfall: firstNumber(row, ["total_rainfall", "rainfall_sum", "precipitation_sum", "total_precipitation"]),
    avg_daily_rainfall: firstNumber(row, ["avg_daily_rainfall", "average_rainfall", "precipitation_mean", "avg_rainfall"]),
    avg_wind: firstNumber(row, ["avg_wind_speed", "avg_wind", "wind_speed_mean"]),
    avg_humidity: firstNumber(row, ["avg_humidity", "avg_relative_humidity", "relative_humidity_mean"]),
  }));
}
 
function normalizeHeatmap(payload) {
  return extractRows(payload).map((row) => ({
    ...row,
    year: Number(row.year),
    month: Number(row.month),
    value: firstNumber(row, ["value", "metric_value", "result", "temperature_2m_mean", "precipitation_sum"]),
  })).filter((row) => Number.isFinite(row.year) && Number.isFinite(row.month) && row.value !== null);
}
 
function HeatmapPanel({ payload, title, subtitle, unit, scale = "temperature" }) {
  const rows = normalizeHeatmap(payload);
  if (!rows.length) return <EmptyAnalytics title={title} message="No heatmap values were returned by the API." />;
  const years = [...new Set(rows.map((r) => r.year))].sort((a, b) => a - b);
  const months = [...new Set(rows.map((r) => r.month))].sort((a, b) => a - b);
  const values = rows.map((r) => r.value);
  const min = Math.min(...values), max = Math.max(...values);
  const monthNames = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const colorFor = (value) => {
    const ratio = max === min ? 0.5 : (value - min) / (max - min);
    if (scale === "rain") {
      // Sequential blue scale: more rain = deeper, more saturated blue
      return `hsl(205, ${35 + ratio * 50}%, ${22 + ratio * 30}%)`;
    }
    const hue = 210 - ratio * 185;
    return `hsl(${hue}, 72%, ${35 + ratio * 17}%)`;
  }
  return (
    <section className="panel chart-panel analytics-heatmap">
      <PanelHeader title={title} subtitle={subtitle} />
      <div className="heatmap-scroll">
        <div className="heatmap-grid" style={{ gridTemplateColumns: `76px repeat(${months.length}, minmax(42px, 1fr))` }}>
          <div className="heatmap-heading" style={{ padding: "8px", color: "#aab8ca", fontSize: 12, fontWeight: 700 }}>Year</div>
          {months.map((month) => <div className="heatmap-heading" key={month} style={{ padding: "8px 3px", color: "#aab8ca", fontSize: 11, textAlign: "center" }}>{monthNames[month - 1] || month}</div>)}
          {years.map((year) => <Fragment key={year}>
            <div className="heatmap-year" style={{ display: "flex", alignItems: "center", color: "#cbd5e1", fontWeight: 700, fontSize: 12 }}>{year}</div>
            {months.map((month) => {
              const cell = rows.find((r) => r.year === year && r.month === month);
              return <div key={`${year}-${month}`} className="heatmap-cell" style={{ minHeight: 38, display: "flex", alignItems: "center", justifyContent: "center", borderRadius: 6, color: "#fff", fontSize: 10, fontWeight: 600, margin: 2, ...(cell ? { background: colorFor(cell.value) } : { background: "#202b3b" }) }} title={cell ? `${year} ${monthNames[month - 1]}: ${cell.value.toFixed(2)} ${unit}` : "No data"}>{cell ? cell.value.toFixed(1) : "—"}</div>;
            })}
          </Fragment>)}
        </div>
      </div>
      <p className="data-source">Color intensity represents the relative value within the displayed dataset. Missing cells are not imputed.</p>
    </section>
  );
}
 
function TemperatureAnalytics({ monthlyData, analytics, loading, error, weather }) {
  const profile = normalizeMonthlyProfile(analytics?.monthly);
  const heatmap = analytics?.temperatureHeatmap;
  const yearly = useMemo(() => {
    const groups = {};
    weather.forEach((row) => {
      const year = row.time.slice(0, 4);
      const group = (groups[year] ||= { year, values: [], max: [], min: [] });
      const mean = toNum(row.temperature_2m_mean);
      const max = toNum(row.temperature_2m_max);
      const min = toNum(row.temperature_2m_min);
      if (mean !== null) group.values.push(mean);
      if (max !== null) group.max.push(max);
      if (min !== null) group.min.push(min);
    });
    return Object.values(groups).map((g) => ({
      year: g.year,
      mean: g.values.length ? average(g.values) : null,
      max: g.max.length ? average(g.max) : null,
      min: g.min.length ? average(g.min) : null,
    }));
  }, [weather]);
  const meanValues = finiteValues(weather, "temperature_2m_mean");
  return <>
    <SectionHeading title="Temperature Intelligence" subtitle="Daily observations, annual behavior and long-term monthly climate profile." />
    <section className="stats-grid">
      <StatCard title="Historical Daily Mean" value={meanValues.length ? fixed(average(meanValues), 2) : null} unit="°C" icon={Thermometer} color="orange" />
      <StatCard title="Highest Recorded" value={fixed(maxOf(finiteValues(weather, "temperature_2m_max")), 1)} unit="°C" icon={Sun} color="yellow" />
      <StatCard title="Lowest Recorded" value={fixed(minOf(finiteValues(weather, "temperature_2m_min")), 1)} unit="°C" icon={CloudSun} color="blue" />
      <StatCard title="Annual Groups" value={yearly.length} unit="years" icon={CalendarRange} color="cyan" />
    </section>
    <section className="charts-grid">
      <ChartPanel title="Daily Mean Temperature" subtitle="Monthly means calculated from actual daily observations." data={monthlyData.slice(-36)} dataKey="temperature" color="#f6a45b" unit="°C" />
      <section className="panel chart-panel"><PanelHeader title="Annual Temperature Range" subtitle="Annual averages of daily mean, maximum and minimum temperature." /><div className="chart-container"><ResponsiveContainer width="100%" height="100%"><LineChart data={yearly}><CartesianGrid strokeDasharray="3 3" stroke="#27364a" /><XAxis dataKey="year" stroke="#718096" /><YAxis stroke="#718096" /><Tooltip /><Legend /><Line dataKey="mean" name="Mean" stroke="#f6a45b" strokeWidth={3} /><Line dataKey="max" name="Max" stroke="#e7c35a" strokeWidth={2} /><Line dataKey="min" name="Min" stroke="#53a9e8" strokeWidth={2} /></LineChart></ResponsiveContainer></div></section>
    </section>
    {loading && <p className="data-source">Loading climate profile…</p>}
    {error && <p className="data-source">Advanced analytics unavailable: {error}</p>}
    {profile.length > 0 && <section className="panel chart-panel"><PanelHeader title="Monthly Climate Profile" subtitle="Average temperature by calendar month across all available years." /><div className="chart-container"><ResponsiveContainer width="100%" height="100%"><ComposedChart data={profile}><CartesianGrid strokeDasharray="3 3" stroke="#27364a" /><XAxis dataKey="month_label" stroke="#718096" /><YAxis stroke="#718096" /><Tooltip /><Legend /><Area dataKey="avg_temperature" name="Mean" fill="#f6a45b" fillOpacity={0.15} stroke="#f6a45b" /><Line dataKey="avg_max_temperature" name="Average daily max" stroke="#e7c35a" /><Line dataKey="avg_min_temperature" name="Average daily min" stroke="#53a9e8" /></ComposedChart></ResponsiveContainer></div></section>}
    <HeatmapPanel payload={heatmap} title="Temperature Heatmap · Year × Month" subtitle="Monthly average temperature across the historical record." unit="°C" />
  </>;
}
 
function RainfallAnalytics({ monthlyData, analytics, loading, error, weather }) {
  const profile = normalizeMonthlyProfile(analytics?.monthly);
  const rainyDays = useMemo(() => {
    const groups = {};
    weather.forEach((row) => {
      const year = row.time.slice(0, 4);
      const group = (groups[year] ||= { year, rainy: 0, dry: 0, missing: 0, rain: 0 });
      const rain = toNum(row.precipitation_sum);
      // Missing days are counted separately, never as dry days
      if (rain === null) { group.missing++; return; }
      group.rain += rain;
      if (rain >= RAIN_DAY_MM) group.rainy++; else group.dry++;
    });
    return Object.values(groups);
  }, [weather]);
  const cumulative = useMemo(() => { let sum = 0; return [...monthlyData].map((row) => ({ month: row.month, cumulative: (sum += row.rainfall ?? 0) })); }, [monthlyData]);
  const rainValues = finiteValues(weather, "precipitation_sum");
  return <>
    <SectionHeading title="Rainfall Intelligence" subtitle="Precipitation totals, rainy-day frequency and cumulative rainfall." />
    <section className="stats-grid">
      <StatCard title="Total Historical Rainfall" value={fixed(rainValues.reduce((a, b) => a + b, 0), 1)} unit="mm" icon={CloudRain} color="blue" />
      <StatCard title="Rainy Days (≥ 0.1 mm)" value={rainValues.filter((v) => v >= RAIN_DAY_MM).length} unit="days" icon={CloudDrizzle} color="cyan" />
      <StatCard title="Wettest Day" value={fixed(maxOf(rainValues), 1)} unit="mm" icon={Droplets} color="blue" />
      <StatCard title="Years Covered" value={rainyDays.length} unit="years" icon={CalendarRange} color="yellow" />
    </section>
    <section className="charts-grid">
      <ChartPanel title="Monthly Rainfall" subtitle="Monthly accumulated precipitation." data={monthlyData.slice(-36)} dataKey="rainfall" color="#53a9e8" unit="mm" type="bar" />
      <section className="panel chart-panel"><PanelHeader title="Cumulative Rainfall" subtitle="Running total across the available monthly history." /><div className="chart-container"><ResponsiveContainer width="100%" height="100%"><AreaChart data={cumulative}><CartesianGrid strokeDasharray="3 3" stroke="#27364a" /><XAxis dataKey="month" hide /><YAxis stroke="#718096" /><Tooltip /><Area dataKey="cumulative" name="Cumulative rainfall" stroke="#53a9e8" fill="#53a9e8" fillOpacity={0.2} /></AreaChart></ResponsiveContainer></div></section>
    </section>
    <section className="charts-grid">
      <section className="panel chart-panel"><PanelHeader title="Rainy vs Dry Days" subtitle="Annual count of days with ≥ 0.1 mm; days without a recorded value are shown separately." /><div className="chart-container"><ResponsiveContainer width="100%" height="100%"><BarChart data={rainyDays}><CartesianGrid strokeDasharray="3 3" stroke="#27364a" /><XAxis dataKey="year" stroke="#718096" /><YAxis stroke="#718096" /><Tooltip /><Legend /><Bar dataKey="rainy" name="Rainy days" stackId="a" fill="#53a9e8" /><Bar dataKey="dry" name="Dry days" stackId="a" fill="#e8b86a" /><Bar dataKey="missing" name="No data" stackId="a" fill="#5b6b7c" /></BarChart></ResponsiveContainer></div></section>
      <section className="panel chart-panel"><PanelHeader title="Rainfall Distribution by Year" subtitle="Annual rainfall totals, preserving the partial current year." /><div className="chart-container"><ResponsiveContainer width="100%" height="100%"><BarChart data={rainyDays}><CartesianGrid strokeDasharray="3 3" stroke="#27364a" /><XAxis dataKey="year" stroke="#718096" /><YAxis stroke="#718096" /><Tooltip /><Bar dataKey="rain" name="Rainfall (mm)" fill="#53a9e8" radius={[5,5,0,0]} /></BarChart></ResponsiveContainer></div></section>
    </section>
    {loading && <p className="data-source">Loading rainfall climate profile…</p>}{error && <p className="data-source">Advanced analytics unavailable: {error}</p>}
    {profile.length > 0 && <section className="panel chart-panel"><PanelHeader title="Climatological Monthly Rainfall" subtitle="Monthly rainfall total averaged across the number of years represented." /><div className="chart-container"><ResponsiveContainer width="100%" height="100%"><BarChart data={profile}><CartesianGrid strokeDasharray="3 3" stroke="#27364a" /><XAxis dataKey="month_label" stroke="#718096" /><YAxis stroke="#718096" /><Tooltip /><Bar dataKey="total_rainfall" name="Total rainfall (mm)" fill="#53a9e8" radius={[5,5,0,0]} /></BarChart></ResponsiveContainer></div></section>}
    <HeatmapPanel payload={analytics?.rainfallHeatmap} title="Rainfall Heatmap · Year × Month" subtitle="Monthly precipitation accumulation across years." unit="mm" scale="rain" />
  </>;
}
 
function average(values) { const valid = values.filter(Number.isFinite); return valid.length ? valid.reduce((a, b) => a + b, 0) / valid.length : 0; }
 
function SeasonRadar({ data }) {
  if (!data.length) return <EmptyAnalytics title="Seasonal Profile" message="Seasonal statistics are not available." />;
  const normalized = data.map((row) => ({ season: row.season, temperature: firstNumber(row, ["avg_temperature", "average_temperature"]) || 0, humidity: firstNumber(row, ["avg_humidity", "avg_relative_humidity"]) || 0, wind: firstNumber(row, ["avg_wind_speed", "avg_wind"]) || 0 }));
  return <section className="panel chart-panel"><PanelHeader title="Seasonal Climate Signature" subtitle="Relative seasonal temperature, humidity and wind indicators." /><div className="chart-container"><ResponsiveContainer width="100%" height="100%"><RadarChart data={normalized}><PolarGrid stroke="#344256" /><PolarAngleAxis dataKey="season" stroke="#9aa8bb" /><PolarRadiusAxis stroke="#718096" /><Radar name="Temperature (°C)" dataKey="temperature" stroke="#f6a45b" fill="#f6a45b" fillOpacity={0.2} /><Radar name="Humidity (%)" dataKey="humidity" stroke="#48c5c9" fill="#48c5c9" fillOpacity={0.12} /><Legend /><Tooltip /></RadarChart></ResponsiveContainer></div><p className="data-source">Metrics use different units; compare seasonal shapes rather than interpreting the radar area as a common physical scale.</p></section>;
}
 
function CorrelationPanel({ correlation }) {
  if (!correlation) return null;
  const variables = correlation.variables || [];
  const matrix = correlation.matrix || [];
  const valueAt = (i, j) => Array.isArray(matrix[i]) ? Number(matrix[i][j]) : Number(matrix?.[variables[i]]?.[variables[j]]);
  if (!variables.length) return null;
  return <section className="panel chart-panel"><PanelHeader title="Weather Variable Correlation" subtitle={`Pearson correlation · ${correlation.total_records || "—"} historical records`} /><div className="table-wrapper"><table><thead><tr><th>Variable</th>{variables.map((v) => <th key={v}>{String(v).replaceAll("_", " ")}</th>)}</tr></thead><tbody>{variables.map((v, i) => <tr key={v}><td>{String(v).replaceAll("_", " ")}</td>{variables.map((_, j) => { const value = valueAt(i, j); return <td key={j}>{Number.isFinite(value) ? value.toFixed(2) : "—"}</td>; })}</tr>)}</tbody></table></div><p className="data-source">Correlation describes association, not causation.</p></section>;
}
 
function EmptyAnalytics({ title, message }) { return <section className="panel empty-state"><BarChart3 size={30} /><h3>{title}</h3><p>{message}</p></section>; }
 
// ======================================================
// WIND AND HUMIDITY
// ======================================================
 
function WindHumidity({ data, analytics, weather }) {
  const scatterData = weather
    .map((row) => ({ wind: toNum(row.wind_speed_10m_max), humidity: toNum(row.relative_humidity_2m_mean) }))
    .filter((point) => point.wind !== null && point.humidity !== null && point.wind > 0)
    .slice(-900);
  const seasons = extractRows(analytics?.seasonal);
  return (
    <>
      <section className="charts-grid">
        <ChartPanel title="Wind Speed" subtitle="Monthly average maximum wind speed." data={data.slice(-24)} dataKey="wind" color="#b9a6ff" unit="km/h" />
        <ChartPanel title="Relative Humidity" subtitle="Monthly average relative humidity." data={data.slice(-24)} dataKey="humidity" color="#48c5c9" unit="%" />
      </section>
      <section className="charts-grid">
        <section className="panel chart-panel">
          <PanelHeader title="Wind vs Humidity" subtitle="Daily observations; each point represents one historical day." />
          <div className="chart-container"><ResponsiveContainer width="100%" height="100%">
            <ScatterChart margin={{ top: 12, right: 18, bottom: 20, left: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#27364a" />
              <XAxis type="number" dataKey="wind" name="Wind" unit=" km/h" stroke="#718096" />
              <YAxis type="number" dataKey="humidity" name="Humidity" unit="%" stroke="#718096" />
              <ZAxis range={[30, 30]} />
              <Tooltip cursor={{ strokeDasharray: "3 3" }} />
              <Scatter data={scatterData} fill="#48c5c9" fillOpacity={0.55} />
            </ScatterChart>
          </ResponsiveContainer></div>
        </section>
        <SeasonRadar data={seasons} />
      </section>
      <CorrelationPanel correlation={analytics?.correlation?.data || analytics?.correlation} />
    </>
  );
}
 
// ======================================================
// HISTORICAL DATA
// ======================================================
 
const HISTORY_COLUMNS = [
  { key: "temperature_2m_mean", label: "Mean Temp.", unit: "°C" },
  { key: "temperature_2m_max", label: "Max Temp.", unit: "°C" },
  { key: "temperature_2m_min", label: "Min Temp.", unit: "°C" },
  { key: "precipitation_sum", label: "Rainfall", unit: "mm" },
  { key: "wind_speed_10m_max", label: "Wind", unit: "km/h" },
  { key: "relative_humidity_2m_mean", label: "Humidity", unit: "%" },
];

const MONTH_NAMES = [
  "January", "February", "March", "April", "May", "June",
  "July", "August", "September", "October", "November", "December",
];

const PAGE_SIZE = 25;

function HistoricalData({ data, years }) {
  const [search, setSearch] = useState("");
  const [year, setYear] = useState("All");
  const [month, setMonth] = useState("All");
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [visibleCols, setVisibleCols] = useState(HISTORY_COLUMNS.map((c) => c.key));
  const [sortKey, setSortKey] = useState("time");
  const [sortDir, setSortDir] = useState("desc");
  const [page, setPage] = useState(1);

  const filtered = useMemo(() => {
    const q = search.trim();

    return data.filter((row) => {
      if (q && !row.time.includes(q)) return false;
      if (year !== "All" && !row.time.startsWith(year)) return false;
      if (month !== "All" && Number(row.time.slice(5, 7)) !== Number(month)) return false;
      if (from && row.time < from) return false;
      if (to && row.time > to) return false;
      return true;
    });
  }, [data, search, year, month, from, to]);

  const sorted = useMemo(() => {
    const dir = sortDir === "asc" ? 1 : -1;

    return [...filtered].sort((a, b) => {
      const av = a[sortKey];
      const bv = b[sortKey];

      // Empty values always go to the end.
      if (av == null && bv == null) return 0;
      if (av == null) return 1;
      if (bv == null) return -1;

      if (typeof av === "string") return av.localeCompare(bv) * dir;
      return (Number(av) - Number(bv)) * dir;
    });
  }, [filtered, sortKey, sortDir]);

  // Go back to page 1 whenever the view changes.
  useEffect(() => {
    setPage(1);
  }, [search, year, month, from, to, sortKey, sortDir]);

  const totalPages = Math.max(1, Math.ceil(sorted.length / PAGE_SIZE));
  const currentPage = Math.min(page, totalPages);
  const pageRows = sorted.slice((currentPage - 1) * PAGE_SIZE, currentPage * PAGE_SIZE);
  const cols = HISTORY_COLUMNS.filter((c) => visibleCols.includes(c.key));

  function toggleSort(key) {
    if (sortKey === key) {
      setSortDir((d) => (d === "asc" ? "desc" : "asc"));
    } else {
      setSortKey(key);
      setSortDir("desc");
    }
  }

  function toggleColumn(key) {
    setVisibleCols((current) =>
      current.includes(key)
        ? current.filter((k) => k !== key)
        : [...current, key]
    );
  }

  function resetFilters() {
    setSearch("");
    setYear("All");
    setMonth("All");
    setFrom("");
    setTo("");
    setSortKey("time");
    setSortDir("desc");
  }

  const arrow = (key) =>
    sortKey === key ? (sortDir === "asc" ? " ▲" : " ▼") : "";

  return (
    <section className="panel records-panel">
      <PanelHeader
        title="Historical Weather Database"
        subtitle={`${sorted.length.toLocaleString()} matching records`}
      />

      <div className="filters">
        <div className="search-box">
          <Search size={17} />
          <input
            placeholder="Search date (YYYY-MM-DD)"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>

        <select value={year} onChange={(e) => setYear(e.target.value)}>
          <option value="All">All years</option>
          {years.map((y) => (
            <option key={y} value={y}>{y}</option>
          ))}
        </select>

        <select value={month} onChange={(e) => setMonth(e.target.value)}>
          <option value="All">All months</option>
          {MONTH_NAMES.map((name, i) => (
            <option key={name} value={i + 1}>{name}</option>
          ))}
        </select>

        <input
          type="date"
          value={from}
          onChange={(e) => setFrom(e.target.value)}
          title="From date"
        />

        <input
          type="date"
          value={to}
          onChange={(e) => setTo(e.target.value)}
          title="To date"
        />

        <button className="primary-button" onClick={resetFilters}>
          Reset
        </button>
      </div>

      <div className="column-toggles">
        {HISTORY_COLUMNS.map((c) => (
          <button
            key={c.key}
            className={`col-chip ${visibleCols.includes(c.key) ? "on" : ""}`}
            onClick={() => toggleColumn(c.key)}
          >
            {c.label}
          </button>
        ))}
      </div>

      <div className="table-wrapper">
        <table>
          <thead>
            <tr>
              <th>
                <button className="sort-btn" onClick={() => toggleSort("time")}>
                  Date{arrow("time")}
                </button>
              </th>
              {cols.map((c) => (
                <th key={c.key}>
                  <button className="sort-btn" onClick={() => toggleSort(c.key)}>
                    {c.label}{arrow(c.key)}
                  </button>
                </th>
              ))}
            </tr>
          </thead>

          <tbody>
            {pageRows.map((row) => (
              <tr key={row.time}>
                <td>{row.time}</td>
                {cols.map((c) => (
                  <td key={c.key} className="num">
                    {row[c.key] ?? "—"} {c.unit}
                  </td>
                ))}
              </tr>
            ))}

            {pageRows.length === 0 && (
              <tr>
                <td colSpan={cols.length + 1}>No records match these filters.</td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      <div className="pagination">
        <button
          className="primary-button"
          onClick={() => setPage(currentPage - 1)}
          disabled={currentPage === 1}
        >
          Previous
        </button>

        <span>Page {currentPage} of {totalPages}</span>

        <button
          className="primary-button"
          onClick={() => setPage(currentPage + 1)}
          disabled={currentPage === totalPages}
        >
          Next
        </button>
      </div>
    </section>
  );
}
 
// ======================================================
// MACHINE LEARNING
// ======================================================
 
function MachineLearning({ data, loading, error, refresh }) {
  if (loading) {
    return (
      <div className="panel empty-state">
        <LoaderCircle className="loader" size={36} />
        <h3>Running Machine Learning Models</h3>
        <p>Loading predictions from your trained Python models...</p>
      </div>
    );
  }
 
  if (error) {
    return (
      <div className="panel empty-state">
        <BrainCircuit size={42} />
 
        <h3>Prediction Error</h3>
 
        <p>{error}</p>
 
        <button className="primary-button" onClick={refresh}>
          <RefreshCw size={16} />
          Try Again
        </button>
      </div>
    );
  }
 
  if (!data) {
    return (
      <div className="panel empty-state">
        <BrainCircuit size={42} />
 
        <h3>Machine Learning Forecast</h3>
 
        <p>Load predictions from your trained Python models.</p>
 
        <button className="primary-button" onClick={refresh}>
          Run Predictions
        </button>
      </div>
    );
  }
 
  const predictions = data.models || [];
 
  const rainfall = predictions.find(
    (model) => model.target === "precipitation_sum"
  );

  // Date context. Newer API versions send it; older ones are handled here.
  const today = data.today || ammanToday();
  const daysBehind = Number.isFinite(data.days_behind_today)
    ? data.days_behind_today
    : daysBetween(data.prediction_date, today);
  const isPast = daysBehind > 0;
  const calibrated = rainfall?.rain_probability_calibrated === true;
 
  return (
    <>
      <div className={`date-banner ${isPast ? "is-past" : "is-current"}`} role="note">
        <strong>
          {isPast
            ? `Model output for ${data.prediction_date}, ${daysBehind} day${daysBehind === 1 ? "" : "s"} before today (${today}).`
            : `Model output for ${data.prediction_date}.`}
        </strong>
        <span>
          {isPast
            ? "This date has already passed: the historical archive is published with a delay of several days, so its observation is not in the database yet. Treat this as a 1-day-ahead model test, not as today's forecast. For current conditions see Live Weather (Open-Meteo)."
            : "1-day-ahead output from the No-NWP models."}
        </span>
      </div>

      <section className="panel records-panel">
 
        <PanelHeader
          title="No-NWP Model Output · 1 day ahead"
          subtitle="Trained models using historical observations only (no weather-model inputs)."
        />
 
        <div className="hero-footer">
 
          <div>
            <span>TARGET DATE</span>
            <strong>{data.prediction_date}</strong>
          </div>
 
          <div>
            <span>LAST OBSERVED DAY USED</span>
            <strong>{data.based_on_date}</strong>
          </div>

          {data.generated_at && (
            <div>
              <span>GENERATED</span>
              <strong>{data.generated_at.replace("T", " ").slice(0, 16)}</strong>
            </div>
          )}
 
        </div>
 
        <p className="data-source">
          Source: {data.data_source}
        </p>

        {data.warnings?.length > 0 && (
          <ul className="data-source model-warnings">
            {data.warnings.map((warning) => <li key={warning}>{warning}</li>)}
          </ul>
        )}
 
        <button
          className="primary-button"
          onClick={refresh}
        >
          <RefreshCw size={16} />
          Refresh
        </button>
 
      </section>
 
      <SectionHeading
        title={isPast ? "Model Output for a Past Date" : "Model Output"}
        subtitle="One value per target. Each target has its own trained model."
      />
 
      <section className="stats-grid">
 
        {predictions.map((model) => {
          const Icon = modelIcons[model.target] || Activity;
 
          return (
            <StatCard
              key={model.target}
              title={modelLabels[model.target] || model.target}
              value={model.prediction}
              unit={model.unit || modelUnits[model.target] || ""}
              icon={Icon}
              color={modelColors[model.target] || "blue"}
              description={model.model_name ? `Model: ${model.model_name}` : undefined}
            />
          );
        })}
 
      </section>
 
      {rainfall && (
        <section className="panel records-panel">
 
          <PanelHeader
            title={calibrated ? "Rain Probability" : "Rain Score"}
            subtitle={
              calibrated
                ? "Calibrated probability from the rainfall classification model."
                : "Classifier score from the rainfall model. It ranks how likely rain is, but it is not a calibrated probability."
            }
          />
 
          <div className="prediction-highlight">
            <CloudRain size={34} />
 
            <strong>
              {rainfall.rain_probability ?? "—"}{calibrated ? "%" : " / 100"}
            </strong>

            {rainfall.rain_predicted !== undefined && (
              <p>
                {rainfall.rain_predicted ? "Classified as a rainy day" : "Classified as a dry day"}
                {rainfall.classification_threshold !== undefined &&
                  ` (threshold ${rainfall.classification_threshold} / 100)`}
              </p>
            )}
          </div>
 
          <p className="data-source">
            Predicted rainfall amount: {rainfall.prediction} mm. The amount is
            produced only when the day is classified as rainy; otherwise it is 0.
          </p>
 
        </section>
      )}
 
      <section className="panel records-panel">
 
        <PanelHeader
          title="About This Output"
          subtitle="What these numbers are, and what they are not."
        />
 
        <p className="data-source">
          These values come from the No-NWP models trained on historical
          observations in this database. The database ends on {data.based_on_date};
          the target date is the next day. This is not a live weather forecast and
          not an Open-Meteo forecast.
        </p>
 
      </section>
    </>
  );
}
 
// ======================================================
// MODEL PERFORMANCE
// ======================================================
 
function ModelPerformance({
  data,
  loading,
  error,
  refresh,
}) {
  if (loading) {
    return (
      <div className="panel empty-state">
        <LoaderCircle className="loader" />
        <h3>Loading Model Evaluation</h3>
        <p>Reading actual evaluation results...</p>
      </div>
    );
  }
 
  if (error) {
    return (
      <div className="panel empty-state">
        <Activity size={42} />
 
        <h3>Unable to Load Performance</h3>
 
        <p>{error}</p>
 
        <button className="primary-button" onClick={refresh}>
          Retry
        </button>
      </div>
    );
  }
 
  if (!data) {
    return (
      <div className="panel empty-state">
        <Activity size={42} />
 
        <h3>Model Performance</h3>
 
        <button className="primary-button" onClick={refresh}>
          Load Evaluation Results
        </button>
      </div>
    );
  }
 
  const nwpRows = data.nwp || [];
  const noNwpRows = data.no_nwp || [];
 
  const rows = [
    ...nwpRows.map((row) => ({
      ...row,
      dataset: "NWP",
    })),
 
    ...noNwpRows.map((row) => ({
      ...row,
      dataset: "No-NWP",
    })),
  ];

  // "Persistence" rows are the baseline (tomorrow = today), not trained models
  const trainedRows = rows.filter((row) => !isBaselineRow(row));
  const baselineRows = rows.filter(isBaselineRow);
  const metricKeys = ["MAE", "RMSE", "R2", "F1", "Accuracy", "Precision", "Recall"];
  const metricsPresent = metricKeys.filter((key) =>
    rows.some((row) => metricValue(row, key) !== null)
  ).length;
 
  return (
    <>
      <SectionHeading
        title="Model Evaluation"
        subtitle="Actual evaluation metrics from your saved experiments."
      />
 
      <section className="stats-grid">
 
        <StatCard
          title="Trained Models Evaluated"
          value={trainedRows.length}
          unit="models"
          icon={BrainCircuit}
          color="blue"
          description={`Plus ${baselineRows.length} persistence baseline rows`}
        />
 
        <StatCard
          title="NWP Models"
          value={nwpRows.filter((row) => !isBaselineRow(row)).length}
          unit="models"
          icon={Cloud}
          color="cyan"
        />
 
        <StatCard
          title="No-NWP Models"
          value={noNwpRows.filter((row) => !isBaselineRow(row)).length}
          unit="models"
          icon={Database}
          color="orange"
        />
 
        <StatCard
          title="Metrics Reported"
          value={metricsPresent}
          unit="metrics"
          icon={Gauge}
          color="yellow"
        />
 
      </section>
 
      <section className="panel records-panel">
 
        <PanelHeader
          title="Complete Performance Results"
          subtitle="MAE, RMSE, R² and classification metrics where available."
        />
 
        <div className="table-wrapper">
 
          <table>
            <thead>
              <tr>
                <th>Dataset</th>
                <th>Target</th>
                <th>Model</th>
                <th>MAE</th>
                <th>RMSE</th>
                <th>R²</th>
                <th>F1</th>
                <th>Accuracy</th>
                <th>Precision</th>
                <th>Recall</th>
              </tr>
            </thead>
 
            <tbody>
              {rows.map((row, index) => (
                <tr key={index} className={isBaselineRow(row) ? "baseline-row" : undefined}>
                  <td>{row.dataset}</td>
 
                  <td>
                    {row.Target ?? row.target ?? "—"}
                  </td>
 
                  <td>
                    {row.Model ?? row.model ?? "—"}
                  </td>
 
                  <td>
                    {formatMetric(row.MAE ?? row.mae)}
                  </td>
 
                  <td>
                    {formatMetric(row.RMSE ?? row.rmse)}
                  </td>
 
                  <td>
                    {formatMetric(row.R2 ?? row.r2)}
                  </td>
 
                  <td>
                    {formatMetric(row.F1 ?? row.f1)}
                  </td>
 
                  <td>
                    {formatMetric(row.Accuracy ?? row.accuracy)}
                  </td>

                  <td>
                    {formatMetric(row.Precision ?? row.precision)}
                  </td>

                  <td>
                    {formatMetric(row.Recall ?? row.recall)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
 
        </div>
 
        <p className="data-source">
          Lower MAE and RMSE indicate smaller prediction errors.
          Higher R² indicates better explained variance. Dimmed rows are the
          persistence baseline (tomorrow = today); a trained model is only useful
          where it beats this baseline. For rainfall, MAE/RMSE/R² score the combined
          two-stage output (zeros included); F1, accuracy, precision and recall score
          the rain / no-rain classification. An empty cell means the experiment did
          not save that metric.
        </p>
 
      </section>
 
      <section className="panel records-panel">
 
        <PanelHeader
          title="Understanding the Metrics"
          subtitle="How to interpret the model evaluation."
        />
 
        <div className="metrics-explanation">
 
          <div>
            <strong>MAE</strong>
            <p>Average absolute prediction error.</p>
          </div>
 
          <div>
            <strong>RMSE</strong>
            <p>Penalizes larger prediction errors.</p>
          </div>
 
          <div>
            <strong>R²</strong>
            <p>Measures how much variation the model explains.</p>
          </div>
 
          <div>
            <strong>F1 Score</strong>
            <p>Balances precision and recall for classification.</p>
          </div>
 
        </div>
 
      </section>
    </>
  );
}
 
// ======================================================
// NWP VS NO-NWP
// ======================================================
 
function NWPComparison({
  data,
  loading,
  error,
  refresh,
}) {
  if (loading) {
    return (
      <div className="panel empty-state">
        <LoaderCircle className="loader" />
 
        <h3>Loading NWP Comparison</h3>
 
        <p>Preparing model comparison charts...</p>
      </div>
    );
  }
 
  if (error) {
    return (
      <div className="panel empty-state">
        <BarChart3 size={42} />
 
        <h3>Comparison Error</h3>
 
        <p>{error}</p>
 
        <button className="primary-button" onClick={refresh}>
          Retry
        </button>
      </div>
    );
  }
 
  if (!data) {
    return (
      <div className="panel empty-state">
        <BarChart3 size={42} />
 
        <h3>NWP vs No-NWP</h3>
 
        <button className="primary-button" onClick={refresh}>
          Load Comparison
        </button>
      </div>
    );
  }
 
  const nwpRows = data.nwp || [];
  const noNwpRows = data.no_nwp || [];
  const targetOf = (row) => row.Target ?? row.target;

  const targets = [...new Set([...nwpRows, ...noNwpRows].map(targetOf))];

  // Pick rows explicitly instead of relying on CSV row order:
  // the trained model row, and the persistence baseline row.
  const pick = (rowsList, target, baseline) =>
    rowsList.find((row) => targetOf(row) === target && isBaselineRow(row) === baseline) || null;

  // Skill vs persistence: 100 × (1 − model error / persistence error).
  // Unit-free, so temperature, rain, humidity and wind can share one axis.
  const skill = (modelRow, baselineRow, key) => {
    const model = metricValue(modelRow, key);
    const base = metricValue(baselineRow, key);
    if (model === null || base === null || base === 0) return null;
    return 100 * (1 - model / base);
  };

  const comparison = targets.map((target) => {
    const nwp = pick(nwpRows, target, false);
    const noNwp = pick(noNwpRows, target, false);
    const nwpBase = pick(nwpRows, target, true);
    const noNwpBase = pick(noNwpRows, target, true);

    return {
      key: target,
      target: modelLabels[target] || String(target).replaceAll("_", " "),
      unit: modelUnits[target] || "",
      nwpModel: nwp ? nwp.Model ?? nwp.model : null,
      noNwpModel: noNwp ? noNwp.Model ?? noNwp.model : null,
      nwpMAE: metricValue(nwp, "MAE"),
      noNwpMAE: metricValue(noNwp, "MAE"),
      persistenceMAE: metricValue(noNwpBase, "MAE") ?? metricValue(nwpBase, "MAE"),
      nwpRMSE: metricValue(nwp, "RMSE"),
      noNwpRMSE: metricValue(noNwp, "RMSE"),
      nwpF1: metricValue(nwp, "F1"),
      noNwpF1: metricValue(noNwp, "F1"),
      nwpSkillMAE: skill(nwp, nwpBase, "MAE"),
      noNwpSkillMAE: skill(noNwp, noNwpBase, "MAE"),
      nwpSkillRMSE: skill(nwp, nwpBase, "RMSE"),
      noNwpSkillRMSE: skill(noNwp, noNwpBase, "RMSE"),
    };
  });

  const skillTooltip = {
    contentStyle: {
      background: "#104E6F",
      border: "1px solid rgba(169, 228, 247, 0.2)",
      borderRadius: 12,
      color: "#E6F8FF",
    },
    formatter: (value, name) => [value === null ? "—" : `${Number(value).toFixed(1)}%`, name],
  };

  const SkillChart = ({ metric, title, subtitle }) => (
    <section className="panel chart-panel">
      <PanelHeader title={title} subtitle={subtitle} />
      <div className="chart-container">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={comparison} margin={{ top: 10, right: 15, left: 0, bottom: 35 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.08)" vertical={false} />
            <XAxis dataKey="target" stroke="#A9E4F7" tick={{ fontSize: 10 }} angle={-15} textAnchor="end" />
            <YAxis stroke="#A9E4F7" tick={{ fontSize: 11 }} unit="%" />
            <Tooltip {...skillTooltip} cursor={{ fill: "rgba(169, 228, 247, 0.06)" }} />
            <Legend />
            <Bar dataKey={`nwpSkill${metric}`} name="NWP" fill="#4DB6D6" radius={[5, 5, 0, 0]} />
            <Bar dataKey={`noNwpSkill${metric}`} name="No-NWP" fill="#f6a45b" radius={[5, 5, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </section>
  );
 
  return (
    <>
      <SectionHeading
        title="NWP vs No-NWP"
        subtitle="Test-set results of the two experiments, each compared with the persistence baseline."
      />
 
      <section className="stats-grid">
        <StatCard
          title="NWP Models"
          value={nwpRows.filter((row) => !isBaselineRow(row)).length}
          unit="models"
          icon={Cloud}
          color="blue"
        />
        <StatCard
          title="No-NWP Models"
          value={noNwpRows.filter((row) => !isBaselineRow(row)).length}
          unit="models"
          icon={Database}
          color="orange"
        />
        <StatCard
          title="Compared Variables"
          value={targets.length}
          unit="targets"
          icon={Activity}
          color="cyan"
        />
        <StatCard
          title="Baseline"
          value={null}
          unit=""
          icon={Gauge}
          color="yellow"
          description="Persistence: tomorrow = today"
        />
      </section>

      <SkillChart
        metric="MAE"
        title="MAE Skill vs Persistence"
        subtitle="Percent reduction in MAE compared with persistence. Above 0 = better than persistence. Unit-free, so all variables share one axis."
      />

      <SkillChart
        metric="RMSE"
        title="RMSE Skill vs Persistence"
        subtitle="Same comparison for RMSE, which weighs large errors more heavily."
      />
 
      <section className="panel records-panel">
        <PanelHeader
          title="Detailed Comparison"
          subtitle="Raw test-set metrics in each variable's own unit."
        />
 
        <div className="table-wrapper">
          <table>
            <thead>
              <tr>
                <th>Target</th>
                <th>NWP model</th>
                <th>No-NWP model</th>
                <th>NWP MAE</th>
                <th>No-NWP MAE</th>
                <th>Persistence MAE</th>
                <th>NWP RMSE</th>
                <th>No-NWP RMSE</th>
                <th>NWP F1</th>
                <th>No-NWP F1</th>
              </tr>
            </thead>
            <tbody>
              {comparison.map((row) => (
                <tr key={row.key}>
                  <td>{row.target}{row.unit ? ` (${row.unit})` : ""}</td>
                  <td>{row.nwpModel ?? "—"}</td>
                  <td>{row.noNwpModel ?? "—"}</td>
                  <td>{formatMetric(row.nwpMAE)}</td>
                  <td>{formatMetric(row.noNwpMAE)}</td>
                  <td>{formatMetric(row.persistenceMAE)}</td>
                  <td>{formatMetric(row.nwpRMSE)}</td>
                  <td>{formatMetric(row.noNwpRMSE)}</td>
                  <td>{formatMetric(row.nwpF1)}</td>
                  <td>{formatMetric(row.noNwpF1)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
 
        <p className="data-source">
          Both experiments use the same dates and the same chronological
          train / validation / test split (from January 2024, when archived
          NWP runs begin). The test period is short and covers one part of the
          year, and the two scripts do not yet use identical hyperparameters,
          so small differences should not be read as one approach being better.
          These are evaluation results, not live predictions.
        </p>
      </section>
    </>
  );
}
 
// ======================================================
// SHARED COMPONENTS
// ======================================================
 
function isBaselineRow(row) {
  return String(row.Model ?? row.model ?? "").toLowerCase() === "persistence";
}

function metricValue(row, key) {
  if (!row) return null;
  return toNum(row[key] ?? row[key.toLowerCase()]);
}

function formatMetric(value) {
  if (
    value === null ||
    value === undefined ||
    value === ""
  ) {
    return "—";
  }
 
  const number = Number(value);
 
  return Number.isFinite(number)
    ? number.toFixed(3)
    : String(value);
}
 
// Animated count-up for numeric stat values
function CountUp({ value, duration = 1100 }) {
  const [display, setDisplay] = useState(0);
 
  useEffect(() => {
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduce) {
      setDisplay(value);
      return;
    }
    let frame;
    const start = performance.now();
    const tick = (now) => {
      const t = Math.min((now - start) / duration, 1);
      const eased = 1 - Math.pow(1 - t, 3);
      setDisplay(value * eased);
      if (t < 1) frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [value, duration]);
 
  return display.toLocaleString(undefined, { maximumFractionDigits: 2 });
}
 
const SPARK_COLORS = {
  orange: "#f6a45b",
  yellow: "#ffc46b",
  blue: "#53a9e8",
  cyan: "#a9e4f7",
  violet: "#b9a6ff",
};

function StatCard({
  title,
  value,
  unit,
  icon: Icon,
  color,
  description,
  trend,
  trendLabel = "Last 12 months",
}) {
  const sparkColor = SPARK_COLORS[color] || "#a9e4f7";
  const hasTrend = Array.isArray(trend) && trend.length > 1;
  // Change between the last two complete months, in the card's unit
  const delta = hasTrend ? trend[trend.length - 1].v - trend[trend.length - 2].v : null;
  // null/undefined/"" mean "no value": show a dash, never 0
  const numeric = value === null || value === undefined || value === "" ? NaN : Number(value);
 
  return (
        <motion.div className="stat-card" variants={riseItem} whileHover={cardHover}>
 
      <div className="stat-top">
 
        <div className={`stat-icon ${color}`}>
          <Icon size={21} />
        </div>
 
        <ArrowUpRight
          size={17}
          className="stat-arrow"
        />
 
      </div>
 
      <p className="stat-title">{title}</p>
 
      <div className="stat-value">
 
        {Number.isFinite(numeric) ? <CountUp value={numeric} /> : "—"}
 
        <span>{unit}</span>
 
      </div>
 
      {hasTrend ? (
        <div className="stat-bottom">
          <span
            className={`delta-badge ${delta >= 0 ? "up" : "down"}`}
            title="Change vs the previous month"
          >
            {delta >= 0 ? "+" : "−"}
            {Math.abs(delta).toFixed(1)} {unit}
          </span>

          <div className="sparkline" aria-hidden="true">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={trend} margin={{ top: 4, right: 2, bottom: 2, left: 2 }}>
                <Line
                  type="monotone"
                  dataKey="v"
                  stroke={sparkColor}
                  strokeWidth={2}
                  dot={false}
                  isAnimationActive={!prefersReducedMotion()}
                  animationDuration={1200}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      ) : null}

      <p className="stat-description">
        {description || (hasTrend ? trendLabel : "Weather analytics indicator")}
      </p>
 
        </motion.div>
  );
}
 
function SectionHeading({ title, subtitle }) {
  return (
    <section className="section-heading">
 
      <div>
        <h2>{title}</h2>
        <p>{subtitle}</p>
      </div>
 
    </section>
  );
}
 
function PanelHeader({ title, subtitle }) {
  return (
    <div className="panel-header">
 
      <div>
        <h3>{title}</h3>
        <p>{subtitle}</p>
      </div>
 
    </div>
  );
}
 
// ======================================================
// CHART PANEL
// ======================================================
 
function ChartPanel({
  title,
  subtitle,
  data,
  dataKey,
  color,
  unit,
  type = "area",
  labelKey = "month",
}) {
  const chartMotion = !prefersReducedMotion();

  // Glass bars, with one highlighted bar (the hovered one, or the latest)
  const [hoverIndex, setHoverIndex] = useState(null);
  const highlight = hoverIndex ?? (data?.length ? data.length - 1 : null);

  const tooltipStyle = {
    background: "rgba(12, 18, 28, 0.85)",
    border: "1px solid rgba(169, 228, 247, 0.2)",
    borderRadius: 12,
    color: "#E6F8FF",
  };

  return (
    <section className="panel chart-panel">
      <PanelHeader title={title} subtitle={subtitle} />

      <div className="chart-container">
        <ResponsiveContainer width="100%" height="100%">
          {type === "bar" ? (
            <BarChart
              data={data}
              onMouseMove={(state) => {
                const i = state?.activeTooltipIndex;
                setHoverIndex(i == null || i === "" ? null : Number(i));
              }}
              onMouseLeave={() => setHoverIndex(null)}
            >
              <defs>
                <linearGradient id={`bar-${dataKey}`} x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor={color} stopOpacity={1} />
                  <stop offset="100%" stopColor={color} stopOpacity={0.55} />
                </linearGradient>
                <linearGradient id={`bar-glass-${dataKey}`} x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#ffffff" stopOpacity={0.34} />
                  <stop offset="100%" stopColor="#ffffff" stopOpacity={0.05} />
                </linearGradient>
              </defs>

              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.08)" vertical={false} />

              <XAxis dataKey={labelKey} stroke="#A9E4F7" tick={{ fontSize: 10 }} />

              <YAxis stroke="#A9E4F7" tick={{ fontSize: 11 }} />

              <Tooltip
                cursor={false}
                formatter={(value) => [`${Number(value).toFixed(2)} ${unit}`, title]}
                labelFormatter={(label, payload) =>
                  payload?.[0]?.payload?.partial ? `${label} · partial month` : label
                }
                contentStyle={tooltipStyle}
              />

              <Bar
                dataKey={dataKey}
                radius={[999, 999, 999, 999]}
                maxBarSize={22}
                isAnimationActive={chartMotion}
                animationDuration={900}
                animationEasing="ease-out"
              >
                {data.map((_, i) => (
                  <Cell
                    key={i}
                    fill={i === highlight ? `url(#bar-${dataKey})` : `url(#bar-glass-${dataKey})`}
                    stroke={i === highlight ? "none" : "rgba(255, 255, 255, 0.16)"}
                    style={{
                      filter: i === highlight ? `drop-shadow(0 0 10px ${color})` : "none",
                      transition: "fill 0.25s ease",
                    }}
                  />
                ))}
              </Bar>
            </BarChart>
          ) : (
            <AreaChart data={data}>
              <defs>
                <linearGradient id={`gradient-${dataKey}`} x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor={color} stopOpacity={0.38} />
                  <stop offset="95%" stopColor={color} stopOpacity={0} />
                </linearGradient>
              </defs>

              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.08)" vertical={false} />

              <XAxis dataKey={labelKey} stroke="#A9E4F7" tick={{ fontSize: 10 }} />

              <YAxis stroke="#A9E4F7" tick={{ fontSize: 11 }} />

              <Tooltip
                cursor={{ stroke: color, strokeOpacity: 0.4, strokeDasharray: "4 4" }}
                formatter={(value) => [`${Number(value).toFixed(2)} ${unit}`, title]}
                labelFormatter={(label, payload) =>
                  payload?.[0]?.payload?.partial ? `${label} · partial month` : label
                }
                contentStyle={tooltipStyle}
              />

              <Area
                type="monotone"
                dataKey={dataKey}
                stroke={color}
                strokeWidth={2.5}
                fill={`url(#gradient-${dataKey})`}
                dot={false}
                activeDot={{ r: 5, fill: color, stroke: "#E6F8FF", strokeWidth: 2 }}
                isAnimationActive={chartMotion}
                animationDuration={1400}
                animationEasing="ease-in-out"
              />
            </AreaChart>
          )}
        </ResponsiveContainer>
      </div>
    </section>
  );
}
 
// ======================================================
// WEATHER TABLE
// ======================================================
 
function WeatherTable({ data }) {
  return (
    <div className="table-wrapper">
 
      <table>
 
        <thead>
          <tr>
            <th>Date</th>
            <th>Mean Temp.</th>
            <th>Max Temp.</th>
            <th>Min Temp.</th>
            <th>Rainfall</th>
            <th>Wind</th>
            <th>Humidity</th>
          </tr>
        </thead>
 
        <tbody>
 
          {data.map((item) => (
            <tr key={item.time}>
 
              <td>{item.time}</td>
 
              <td>{item.temperature_2m_mean ?? "—"}{item.temperature_2m_mean == null ? "" : "°C"}</td>
 
              <td>{item.temperature_2m_max ?? "—"}{item.temperature_2m_max == null ? "" : "°C"}</td>
 
              <td>{item.temperature_2m_min ?? "—"}{item.temperature_2m_min == null ? "" : "°C"}</td>
 
              <td>{item.precipitation_sum ?? "—"}{item.precipitation_sum == null ? "" : " mm"}</td>
 
              <td>{item.wind_speed_10m_max ?? "—"}{item.wind_speed_10m_max == null ? "" : " km/h"}</td>
 
              <td>{item.relative_humidity_2m_mean ?? "—"}{item.relative_humidity_2m_mean == null ? "" : "%"}</td>
 
            </tr>
          ))}
 
        </tbody>
 
      </table>
 
    </div>
  );
}
 
export default App;