import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from datetime import datetime, timedelta

st.set_page_config(
    page_title="Smart Air Quality Dashboard",
    page_icon="🌬️",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    .main { background-color: #0f1117; }
    .block-container { padding-top: 1.5rem; padding-bottom: 1rem; }
    .stMetric {
        background: linear-gradient(135deg, #1e2130, #252a3a);
        border-radius: 12px;
        padding: 16px 20px;
        border: 1px solid #2e3450;
        box-shadow: 0 4px 15px rgba(0,0,0,0.3);
    }
    .stMetric label { color: #a0aec0 !important; font-size: 0.8rem !important; letter-spacing: 0.08em; text-transform: uppercase; }
    .stMetric [data-testid="stMetricValue"] { color: #e2e8f0 !important; font-size: 1.8rem !important; font-weight: 700; }
    .status-good {
        background: linear-gradient(135deg, #1a3a2a, #1e4d35);
        color: #48bb78;
        border: 1px solid #48bb78;
        border-radius: 10px;
        padding: 14px 24px;
        text-align: center;
        font-size: 1.3rem;
        font-weight: 700;
        letter-spacing: 0.05em;
        margin: 10px 0;
    }
    .status-moderate {
        background: linear-gradient(135deg, #3a3010, #4d3f15);
        color: #f6c90e;
        border: 1px solid #f6c90e;
        border-radius: 10px;
        padding: 14px 24px;
        text-align: center;
        font-size: 1.3rem;
        font-weight: 700;
        letter-spacing: 0.05em;
        margin: 10px 0;
    }
    .status-unhealthy {
        background: linear-gradient(135deg, #3a1010, #4d1515);
        color: #fc5a5a;
        border: 1px solid #fc5a5a;
        border-radius: 10px;
        padding: 14px 24px;
        text-align: center;
        font-size: 1.3rem;
        font-weight: 700;
        letter-spacing: 0.05em;
        margin: 10px 0;
    }
    .section-header {
        color: #90cdf4;
        font-size: 1rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.1em;
        margin: 20px 0 10px 0;
        padding-bottom: 6px;
        border-bottom: 1px solid #2d3748;
    }
    div[data-testid="stSidebarContent"] {
        background: linear-gradient(180deg, #131720, #1a1f2e);
        border-right: 1px solid #2d3748;
    }
    .stSelectbox label { color: #a0aec0 !important; }
    .stButton > button {
        background: linear-gradient(135deg, #3b82f6, #2563eb);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 10px 20px;
        font-weight: 600;
        width: 100%;
        transition: all 0.2s;
    }
    .stButton > button:hover {
        background: linear-gradient(135deg, #60a5fa, #3b82f6);
        box-shadow: 0 4px 15px rgba(59,130,246,0.4);
    }
    h1 { color: #e2e8f0 !important; }
    h2, h3 { color: #cbd5e0 !important; }
</style>
""", unsafe_allow_html=True)

LOCATIONS = {
    "New York, USA":      {"pm25_base": 35,  "pm10_base": 55,  "co2_base": 420},
    "Beijing, China":     {"pm25_base": 85,  "pm10_base": 130, "co2_base": 480},
    "London, UK":         {"pm25_base": 28,  "pm10_base": 45,  "co2_base": 410},
    "Mumbai, India":      {"pm25_base": 110, "pm10_base": 180, "co2_base": 500},
    "Sydney, Australia":  {"pm25_base": 18,  "pm10_base": 30,  "co2_base": 400},
    "Tokyo, Japan":       {"pm25_base": 22,  "pm10_base": 40,  "co2_base": 415},
}

def generate_data(location, n=100):
    config = LOCATIONS[location]
    seed = int(datetime.now().timestamp()) % 10000
    rng = np.random.default_rng(seed)
    now = datetime.now()
    timestamps = [now - timedelta(minutes=(n - i) * 15) for i in range(n)]
    trend = np.linspace(0, 10, n)
    noise = rng.normal(0, 1, n)
    pm25 = np.clip(
        config["pm25_base"] + trend * rng.uniform(-0.3, 0.5) + noise * 8 + rng.uniform(-5, 5, n),
        5, 250
    )
    pm10 = np.clip(pm25 * rng.uniform(1.4, 1.8) + noise * 5, 10, 400)
    co2 = np.clip(
        config["co2_base"] + trend * rng.uniform(0.5, 1.5) + noise * 15 + rng.uniform(-10, 10, n),
        380, 1200
    )
    temperature = np.clip(22 + rng.normal(0, 1, n) * 3 + np.sin(np.linspace(0, 2 * np.pi, n)) * 4, 10, 40)
    humidity = np.clip(55 + rng.normal(0, 1, n) * 8 + np.cos(np.linspace(0, 2 * np.pi, n)) * 10, 20, 95)
    return pd.DataFrame({
        "timestamp":   timestamps,
        "PM2.5":       np.round(pm25, 1),
        "PM10":        np.round(pm10, 1),
        "CO2":         np.round(co2, 1),
        "Temperature": np.round(temperature, 1),
        "Humidity":    np.round(humidity, 1),
    })

def get_aqi_status(pm25_value):
    if pm25_value < 50:
        return "Good", "good", "🟢"
    elif pm25_value <= 100:
        return "Moderate", "moderate", "🟡"
    else:
        return "Unhealthy", "unhealthy", "🔴"

def get_metric_delta_color(value, param):
    thresholds = {"PM2.5": (50, 100), "PM10": (80, 160), "CO2": (600, 1000)}
    if param in thresholds:
        lo, hi = thresholds[param]
        if value < lo:
            return "normal"
        elif value < hi:
            return "off"
        else:
            return "inverse"
    return "normal"

def make_line_chart(df, col, color, fill_color, title, unit):
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df["timestamp"],
        y=df[col],
        mode="lines",
        name=col,
        line=dict(color=color, width=2.5, shape="spline"),
        fill="tozeroy",
        fillcolor=fill_color,
    ))
    fig.update_layout(
        title=dict(text=title, font=dict(color="#cbd5e0", size=14), x=0.01),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#a0aec0"),
        margin=dict(l=10, r=10, t=40, b=10),
        height=240,
        xaxis=dict(
            showgrid=True, gridcolor="#2d3748", zeroline=False,
            tickfont=dict(size=10), tickformat="%H:%M"
        ),
        yaxis=dict(
            showgrid=True, gridcolor="#2d3748", zeroline=False,
            tickfont=dict(size=10),
            title=dict(text=unit, font=dict(size=10))
        ),
        hovermode="x unified",
        hoverlabel=dict(bgcolor="#1e2130", font_color="#e2e8f0"),
        showlegend=False,
    )
    return fig

def make_bar_chart(latest):
    params = ["PM2.5", "PM10", "CO2", "Temperature", "Humidity"]
    values = [latest[p] for p in params]
    colors = ["#f6546a", "#f97316", "#a78bfa", "#34d399", "#60a5fa"]
    fig = go.Figure(go.Bar(
        x=params,
        y=values,
        marker=dict(color=colors, opacity=0.85),
        text=[f"{v:.1f}" for v in values],
        textposition="outside",
        textfont=dict(color="#e2e8f0", size=11),
    ))
    fig.update_layout(
        title=dict(text="Latest Readings — All Parameters", font=dict(color="#cbd5e0", size=14), x=0.01),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#a0aec0"),
        margin=dict(l=10, r=10, t=40, b=10),
        height=280,
        xaxis=dict(showgrid=False, zeroline=False, tickfont=dict(size=11)),
        yaxis=dict(showgrid=True, gridcolor="#2d3748", zeroline=False, tickfont=dict(size=10)),
        bargap=0.35,
        hoverlabel=dict(bgcolor="#1e2130", font_color="#e2e8f0"),
    )
    return fig

def make_gauge(pm25_value):
    status, _, _ = get_aqi_status(pm25_value)
    color = "#48bb78" if status == "Good" else "#f6c90e" if status == "Moderate" else "#fc5a5a"
    fig = go.Figure(go.Indicator(
        mode="gauge+number+delta",
        value=pm25_value,
        delta={"reference": 50, "increasing": {"color": "#fc5a5a"}, "decreasing": {"color": "#48bb78"}},
        title={"text": "PM2.5 AQI Gauge", "font": {"size": 14, "color": "#cbd5e0"}},
        number={"font": {"color": "#e2e8f0", "size": 32}, "suffix": " µg/m³"},
        gauge={
            "axis": {"range": [0, 200], "tickcolor": "#a0aec0", "tickfont": {"size": 10, "color": "#a0aec0"}},
            "bar": {"color": color, "thickness": 0.25},
            "bgcolor": "#1e2130",
            "bordercolor": "#2d3748",
            "steps": [
                {"range": [0, 50],    "color": "rgba(72,187,120,0.15)"},
                {"range": [50, 100],  "color": "rgba(246,201,14,0.15)"},
                {"range": [100, 200], "color": "rgba(252,90,90,0.15)"},
            ],
            "threshold": {
                "line": {"color": "#90cdf4", "width": 3},
                "thickness": 0.8,
                "value": pm25_value
            }
        }
    ))
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#a0aec0"),
        margin=dict(l=20, r=20, t=40, b=10),
        height=260,
    )
    return fig

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### 🌬️ AQ Monitor")
    st.markdown("---")
    st.markdown("**📍 Select Location**")
    location = st.selectbox("", list(LOCATIONS.keys()), label_visibility="collapsed")
    st.markdown("<br>", unsafe_allow_html=True)
    refresh = st.button("🔄  Refresh Data")
    st.markdown("---")
    st.markdown("**ℹ️ AQI Scale**")
    st.markdown("""
    <div style='font-size:0.82rem; line-height:2; color:#a0aec0;'>
    🟢 <b style='color:#48bb78'>Good</b> — PM2.5 &lt; 50<br>
    🟡 <b style='color:#f6c90e'>Moderate</b> — PM2.5 50–100<br>
    🔴 <b style='color:#fc5a5a'>Unhealthy</b> — PM2.5 &gt; 100
    </div>
    """, unsafe_allow_html=True)
    st.markdown("---")
    st.markdown(
        f"<div style='color:#4a5568; font-size:0.75rem; text-align:center;'>"
        f"Last updated<br>{datetime.now().strftime('%b %d, %Y  %H:%M:%S')}</div>",
        unsafe_allow_html=True
    )

# ── Session State ─────────────────────────────────────────────────────────────
if "data" not in st.session_state or st.session_state.get("location") != location or refresh:
    st.session_state.data = generate_data(location)
    st.session_state.location = location

df = st.session_state.data
latest = df.iloc[-1]

# ── Header ────────────────────────────────────────────────────────────────────
col_title, col_status = st.columns([2.5, 1])
with col_title:
    st.markdown("## 🌬️ Smart Air Quality Dashboard")
    st.markdown(
        f"<span style='color:#718096; font-size:0.9rem;'>📍 {location} &nbsp;·&nbsp; "
        f"{datetime.now().strftime('%A, %B %d %Y')}</span>",
        unsafe_allow_html=True
    )
with col_status:
    status_label, status_class, status_icon = get_aqi_status(latest["PM2.5"])
    st.markdown(
        f'<div class="status-{status_class}">{status_icon} Air Quality: {status_label}</div>',
        unsafe_allow_html=True
    )

st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

# ── KPI Metrics ───────────────────────────────────────────────────────────────
st.markdown('<div class="section-header">📊 Current Readings</div>', unsafe_allow_html=True)
m1, m2, m3, m4, m5 = st.columns(5)
prev = df.iloc[-2]

with m1:
    d = round(latest["PM2.5"] - prev["PM2.5"], 1)
    st.metric("PM2.5", f"{latest['PM2.5']} µg/m³", delta=f"{d:+.1f}", delta_color=get_metric_delta_color(latest["PM2.5"], "PM2.5"))
with m2:
    d = round(latest["PM10"] - prev["PM10"], 1)
    st.metric("PM10", f"{latest['PM10']} µg/m³", delta=f"{d:+.1f}", delta_color=get_metric_delta_color(latest["PM10"], "PM10"))
with m3:
    d = round(latest["CO2"] - prev["CO2"], 1)
    st.metric("CO₂", f"{latest['CO2']} ppm", delta=f"{d:+.1f}", delta_color=get_metric_delta_color(latest["CO2"], "CO2"))
with m4:
    d = round(latest["Temperature"] - prev["Temperature"], 1)
    st.metric("Temperature", f"{latest['Temperature']} °C", delta=f"{d:+.1f}°C", delta_color="off")
with m5:
    d = round(latest["Humidity"] - prev["Humidity"], 1)
    st.metric("Humidity", f"{latest['Humidity']} %", delta=f"{d:+.1f}%", delta_color="off")

st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)

# ── Line Charts ───────────────────────────────────────────────────────────────
st.markdown('<div class="section-header">📈 Trend Analysis</div>', unsafe_allow_html=True)
ch1, ch2 = st.columns(2)
with ch1:
    fig_pm25 = make_line_chart(
        df, "PM2.5", "#f6546a", "rgba(246,84,106,0.08)",
        "PM2.5 Concentration Over Time", "µg/m³"
    )
    st.plotly_chart(fig_pm25, use_container_width=True, config={"displayModeBar": False})
with ch2:
    fig_co2 = make_line_chart(
        df, "CO2", "#a78bfa", "rgba(167,139,250,0.08)",
        "CO₂ Levels Over Time", "ppm"
    )
    st.plotly_chart(fig_co2, use_container_width=True, config={"displayModeBar": False})

# ── Bar + Gauge ───────────────────────────────────────────────────────────────
st.markdown('<div class="section-header">📊 Comparative & AQI Gauge</div>', unsafe_allow_html=True)
bc, gc = st.columns([1.6, 1])
with bc:
    fig_bar = make_bar_chart(latest)
    st.plotly_chart(fig_bar, use_container_width=True, config={"displayModeBar": False})
with gc:
    fig_gauge = make_gauge(latest["PM2.5"])
    st.plotly_chart(fig_gauge, use_container_width=True, config={"displayModeBar": False})

# ── Raw Data Table ────────────────────────────────────────────────────────────
with st.expander("🗃️ View Raw Data (Last 15 Readings)", expanded=False):
    display_df = df.tail(15).copy()
    display_df["timestamp"] = display_df["timestamp"].dt.strftime("%Y-%m-%d %H:%M")
    display_df = display_df.set_index("timestamp").iloc[::-1]
    st.dataframe(
        display_df.style
            .format({"PM2.5": "{:.1f}", "PM10": "{:.1f}", "CO2": "{:.1f}", "Temperature": "{:.1f}", "Humidity": "{:.1f}"})
            .background_gradient(subset=["PM2.5"], cmap="RdYlGn_r")
            .background_gradient(subset=["CO2"], cmap="RdPu"),
        use_container_width=True
    )

st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)
st.markdown(
    "<div style='text-align:center; color:#2d3748; font-size:0.75rem;'>"
    "Smart Air Quality Dashboard · Synthetic Data for Demo Purposes</div>",
    unsafe_allow_html=True
)
