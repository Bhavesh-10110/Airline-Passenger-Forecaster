import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from src.data_loader import DataLoader
from src.forcast import Forecaster
from src.evaluate import Evaluator

# ------------------------------------------------
# Page Configuration
# ------------------------------------------------

st.set_page_config(
    page_title="PAX / Forecast Console",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ------------------------------------------------
# Design tokens
# ------------------------------------------------
# Concept: an avionics / primary-flight-display console rather than a SaaS
# dashboard. Dark cockpit panel background, amber instrument accent (the
# classic PFD/annunciator amber), cyan for secondary readouts, monospace
# figures like a flight computer, thin hairline instrument bezels with
# corner brackets as the signature motif.

BG        = "#0A0D12"
PANEL     = "#12161D"
PANEL_2   = "#0F1319"
LINE      = "rgba(255, 176, 0, 0.18)"
AMBER     = "#FFB000"
AMBER_DIM = "#B37A00"
CYAN      = "#4FD8E8"
TEXT      = "#E7EBF0"
MUTED     = "#7A8494"

st.markdown(f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;700;800&family=Inter:wght@400;500;600;700&display=swap');

    html, body, [class*="css"] {{
        font-family: 'Inter', sans-serif;
        color: {TEXT};
    }}

    .stApp {{
        background:
            radial-gradient(circle at 15% 0%, rgba(255,176,0,0.05), transparent 40%),
            radial-gradient(circle at 85% 100%, rgba(79,216,232,0.04), transparent 40%),
            {BG};
    }}

    #MainMenu, header, footer {{visibility: hidden;}}

    .mono {{ font-family: 'JetBrains Mono', monospace; }}

    /* ---- Console header strip ---- */
    .console-header {{
        display: flex;
        justify-content: space-between;
        align-items: center;
        border: 1px solid {LINE};
        background: linear-gradient(180deg, {PANEL_2} 0%, {BG} 100%);
        border-radius: 4px;
        padding: 1.1rem 1.6rem;
        margin-bottom: 1.6rem;
    }}
    .console-header .callsign {{
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.72rem;
        letter-spacing: 0.18em;
        color: {AMBER_DIM};
        text-transform: uppercase;
        margin-bottom: 0.35rem;
    }}
    .console-header h1 {{
        font-size: 1.65rem;
        font-weight: 700;
        margin: 0;
        letter-spacing: -0.01em;
        color: {TEXT};
    }}
    .console-header .sub {{
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.78rem;
        color: {MUTED};
        margin-top: 0.3rem;
    }}
    .status-pill {{
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.72rem;
        letter-spacing: 0.06em;
        color: {CYAN};
        border: 1px solid rgba(79,216,232,0.35);
        background: rgba(79,216,232,0.06);
        padding: 0.45rem 0.85rem;
        border-radius: 3px;
        white-space: nowrap;
    }}
    .status-pill .dot {{
        display: inline-block;
        width: 7px; height: 7px;
        border-radius: 50%;
        background: {CYAN};
        margin-right: 0.5rem;
        box-shadow: 0 0 8px {CYAN};
    }}

    /* ---- Instrument panel (signature motif: corner brackets) ---- */
    .panel {{
        position: relative;
        background: {PANEL};
        border: 1px solid rgba(255,255,255,0.06);
        border-radius: 2px;
        padding: 1.3rem 1.4rem 1.1rem 1.4rem;
        margin-bottom: 1.2rem;
    }}
    .panel::before, .panel::after,
    .panel .br-tl, .panel .br-br {{
        content: "";
        position: absolute;
        width: 14px; height: 14px;
        border-color: {AMBER_DIM};
        opacity: 0.9;
    }}
    .panel::before {{
        top: -1px; left: -1px;
        border-top: 2px solid {AMBER_DIM};
        border-left: 2px solid {AMBER_DIM};
    }}
    .panel::after {{
        bottom: -1px; right: -1px;
        border-bottom: 2px solid {AMBER_DIM};
        border-right: 2px solid {AMBER_DIM};
    }}
    .panel-eyebrow {{
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.68rem;
        letter-spacing: 0.14em;
        text-transform: uppercase;
        color: {AMBER_DIM};
        margin-bottom: 0.7rem;
        display: flex;
        justify-content: space-between;
    }}

    /* ---- Metrics as instrument readouts ---- */
    div[data-testid="stMetric"] {{
        background: {PANEL};
        border: 1px solid rgba(255,255,255,0.06);
        border-radius: 2px;
        padding: 1.1rem 1.2rem 0.9rem 1.2rem;
        position: relative;
    }}
    div[data-testid="stMetric"]::before {{
        content: "";
        position: absolute;
        top: -1px; left: -1px;
        width: 12px; height: 12px;
        border-top: 2px solid {AMBER_DIM};
        border-left: 2px solid {AMBER_DIM};
    }}
    div[data-testid="stMetricLabel"] p {{
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.68rem !important;
        letter-spacing: 0.1em;
        text-transform: uppercase;
        color: {MUTED} !important;
    }}
    div[data-testid="stMetricValue"] {{
        font-family: 'JetBrains Mono', monospace;
        font-weight: 700;
        color: {AMBER} !important;
        text-shadow: 0 0 14px rgba(255,176,0,0.25);
    }}

    /* ---- Tabs ---- */
    .stTabs [data-baseweb="tab-list"] {{
        gap: 4px;
        background: transparent;
        border-bottom: 1px solid rgba(255,255,255,0.08);
    }}
    .stTabs [data-baseweb="tab"] {{
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.8rem;
        letter-spacing: 0.04em;
        color: {MUTED};
        border-radius: 0;
        padding: 10px 4px;
        margin-right: 24px;
    }}
    .stTabs [aria-selected="true"] {{
        color: {AMBER} !important;
        border-bottom: 2px solid {AMBER} !important;
        background: transparent !important;
    }}

    /* ---- Buttons ---- */
    div.stButton > button:first-child {{
        background: {AMBER};
        color: #1A1300;
        border: none;
        width: 100%;
        border-radius: 2px;
        height: 3em;
        font-family: 'JetBrains Mono', monospace;
        font-weight: 700;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        font-size: 0.82rem;
        transition: box-shadow 0.15s ease, filter 0.15s ease;
    }}
    div.stButton > button:first-child:hover {{
        filter: brightness(1.05);
        box-shadow: 0 0 22px rgba(255,176,0,0.35);
    }}

    div[data-testid="stDownloadButton"] > button {{
        border-radius: 2px;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.78rem;
        letter-spacing: 0.05em;
        border: 1px solid rgba(79,216,232,0.4);
        color: {CYAN};
        background: rgba(79,216,232,0.05);
    }}
    div[data-testid="stDownloadButton"] > button:hover {{
        background: rgba(79,216,232,0.12);
    }}

    /* ---- Dataframes ---- */
    div[data-testid="stDataFrame"] {{
        border-radius: 2px;
        border: 1px solid rgba(255,255,255,0.08);
    }}

    /* ---- Sidebar as control column ---- */
    section[data-testid="stSidebar"] {{
        background: {PANEL_2};
        border-right: 1px solid rgba(255,255,255,0.06);
    }}
    section[data-testid="stSidebar"] * {{
        color: {TEXT} !important;
    }}
    section[data-testid="stSidebar"] h1, section[data-testid="stSidebar"] h2 {{
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.95rem !important;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        color: {AMBER} !important;
    }}
    section[data-testid="stSidebar"] .stAlert {{
        background: rgba(255,176,0,0.06);
        border: 1px solid rgba(255,176,0,0.2);
        border-radius: 2px;
        font-size: 0.82rem;
    }}
    section[data-testid="stSidebar"] [data-baseweb="slider"] div[role="slider"] {{
        background-color: {AMBER} !important;
        box-shadow: 0 0 10px rgba(255,176,0,0.5);
    }}
    section[data-testid="stSidebar"] .stSlider [data-testid="stTickBar"] {{
        display: none;
    }}

    /* ---- Divider ---- */
    hr {{ border-color: rgba(255,255,255,0.08); margin: 1.6rem 0; }}

    /* ---- Success banner ---- */
    div[data-testid="stAlert"] {{ border-radius: 2px; }}
    </style>
    """, unsafe_allow_html=True)

CHART_FONT = dict(family="JetBrains Mono, monospace", size=12, color=MUTED)


def chart_layout(fig, legend=False):
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=CHART_FONT,
        margin=dict(l=0, r=10, t=10, b=0),
        xaxis=dict(showgrid=False, linecolor="rgba(255,255,255,0.12)", zeroline=False),
        yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.06)", zeroline=False),
        legend=dict(
            orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1,
            font=dict(family="JetBrains Mono, monospace", size=11, color=MUTED),
        ) if legend else fig.layout.legend,
        hoverlabel=dict(bgcolor=PANEL, font=CHART_FONT, bordercolor=LINE),
    )
    return fig


def panel_open(eyebrow_left, eyebrow_right=""):
    st.markdown(
        f'<div class="panel"><div class="panel-eyebrow">'
        f'<span>{eyebrow_left}</span><span>{eyebrow_right}</span></div>',
        unsafe_allow_html=True,
    )


def panel_close():
    st.markdown("</div>", unsafe_allow_html=True)


# ------------------------------------------------
# Sidebar — control column
# ------------------------------------------------

with st.sidebar:
    try:
        st.image("assets/201623.png", width=72)
    except Exception:
        pass
    st.markdown("## Controls")
    st.markdown(
        '<div class="mono" style="font-size:0.78rem; color:#7A8494;">'
        'Set the prediction window fed into the model.</div>',
        unsafe_allow_html=True,
    )
    st.markdown("---")
    future_months = st.slider("Forecast horizon — months", 1, 24, 12)
    st.info("Longer horizons compound model uncertainty. 6–12 months is typically most reliable.")
    st.markdown("---")
    st.markdown(
        '<div class="mono" style="font-size:0.7rem; color:#4A5262; letter-spacing:0.05em;">'
        'ENGINE&nbsp;&nbsp;RNN · SEQ2SEQ<br>SOURCE&nbsp;&nbsp;airline-passengers.csv</div>',
        unsafe_allow_html=True,
    )

# ------------------------------------------------
# Data & console header
# ------------------------------------------------

loader = DataLoader("data/airline-passengers.csv")
df = loader.load_data()

st.markdown(f"""
    <div class="console-header">
        <div>
            <div class="callsign">PAX-01 // FORECASTING CONSOLE</div>
            <h1>✈️ Airline Passenger Analysis &amp; Forecasting</h1>
            <div class="sub">Predicting global travel trends using a recurrent neural network</div>
        </div>
        <div class="status-pill"><span class="dot"></span>MODEL ONLINE</div>
    </div>
""", unsafe_allow_html=True)

# ------------------------------------------------
# Metrics & Overview Tabs
# ------------------------------------------------

tab1, tab2 = st.tabs(["MODEL PERFORMANCE", "EXPLORATORY DATA ANALYSIS"])

with tab1:
    mae, mse, rmse = Evaluator().evaluate()

    m1, m2, m3 = st.columns(3)
    m1.metric("Mean Absolute Error", f"{mae:.2f}", delta_color="off")
    m2.metric("Mean Squared Error", f"{mse:.2f}", delta_color="off")
    m3.metric("Root Mean Squared Error", f"{rmse:.2f}", delta_color="off")

with tab2:
    col_a, col_b = st.columns([1, 2])

    with col_a:
        panel_open("RAW DATA", f"{len(df)} ROWS")
        st.dataframe(df, height=350, use_container_width=True)
        panel_close()

    with col_b:
        panel_open("HISTORICAL TREND", "TOTAL_PASSENGERS")
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=df.index, y=df["total_passengers"],
            mode="lines",
            line=dict(color=AMBER, width=2.2),
            fill="tozeroy",
            fillcolor="rgba(255,176,0,0.06)",
            name="Historical",
        ))
        fig = chart_layout(fig)
        st.plotly_chart(fig, use_container_width=True)
        panel_close()

# ------------------------------------------------
# Forecasting Section
# ------------------------------------------------

st.markdown("---")
st.markdown(
    '<div class="mono" style="font-size:0.72rem; letter-spacing:0.14em; '
    f'color:{AMBER_DIM}; text-transform:uppercase;">FORECAST</div>',
    unsafe_allow_html=True,
)
st.markdown("## 🔮 Generate Future Forecast")

if st.button("Run RNN Model"):
    with st.spinner("Analyzing temporal patterns..."):
        forecaster = Forecaster()
        future = forecaster.forecast(future_months)

        last_date = df.index[-1]
        future_dates = pd.date_range(
            start=last_date + pd.DateOffset(months=1),
            periods=future_months,
            freq="MS"
        )

        forecast_df = pd.DataFrame({
            "Month": future_dates,
            "Predicted Passengers": future.flatten()
        })

    st.success(f"Forecast generated for {future_months} months.")

    res_col1, res_col2 = st.columns([1, 2])

    with res_col1:
        panel_open("FORECASTED VALUES", f"{future_months} MO")
        st.dataframe(forecast_df, use_container_width=True)

        csv = forecast_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="↓ DOWNLOAD CSV",
            data=csv,
            file_name="forecast_results.csv",
            mime="text/csv"
        )
        panel_close()

    with res_col2:
        panel_open("COMBINED PROJECTION", "HISTORICAL + FORECAST")
        fig_combined = go.Figure()

        fig_combined.add_trace(go.Scatter(
            x=df.index, y=df["total_passengers"],
            name="Historical",
            line=dict(color=MUTED, width=2),
        ))

        fig_combined.add_trace(go.Scatter(
            x=forecast_df["Month"], y=forecast_df["Predicted Passengers"],
            name="Forecast",
            line=dict(color=CYAN, width=2.6, dash="dot"),
        ))

        # Marker where forecast begins
        fig_combined.add_vline(
            x=df.index[-1], line_width=1, line_dash="dash",
            line_color="rgba(255,176,0,0.4)",
        )

        fig_combined = chart_layout(fig_combined, legend=True)
        fig_combined.update_layout(hovermode="x unified")
        st.plotly_chart(fig_combined, use_container_width=True)
        panel_close()