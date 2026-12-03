"""
Industrial Sensor Failure Detection - Real-Time Dashboard
Streamlit-based monitoring console featuring live telemetry visualization,
multi-variable cross-correlation, sensor health metrics, and automated fault isolation.
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import time
import os
import sys

# Ensure backend imports work
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from backend.database import init_db, log_telemetry, log_alert, get_recent_telemetry, get_recent_alerts
from backend.analytics_engine import MultiVariableSensorAnalytics
from simulator.telemetry_simulator import IndustrialTelemetrySimulator

st.set_page_config(
    page_title="Industrial Sensor Failure Detection | IoT & Analytics",
    page_icon="⚙️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize Database & State
init_db()

if "analytics" not in st.session_state:
    st.session_state.analytics = MultiVariableSensorAnalytics()
if "simulator" not in st.session_state:
    st.session_state.simulator = IndustrialTelemetrySimulator()
if "auto_stream" not in st.session_state:
    st.session_state.auto_stream = False

# Sidebar Controls
st.sidebar.image("https://img.icons8.com/color/96/sensor.png", width=64)
st.sidebar.title("Plant Controller")
st.sidebar.markdown("**Project No. 03 | Embedded Systems & IoT**")
st.sidebar.markdown("*Learner: Ishika Gupta (2300320210025)*")
st.sidebar.markdown("---")

st.sidebar.subheader("Fault Injection Controls")
st.sidebar.caption("Simulate real-time transducer faults or plant degradation:")

col_s1, col_s2 = st.sidebar.columns(2)
if col_s1.button("🟢 Normal"):
    st.session_state.simulator.set_mode("NORMAL")
    st.sidebar.success("Mode: Normal Run")

if col_s2.button("⚡ Spike"):
    st.session_state.simulator.set_mode("SENSOR_SPIKE")
    st.sidebar.warning("Mode: Injected Spike")

col_s3, col_s4 = st.sidebar.columns(2)
if col_s3.button("📈 Drift"):
    st.session_state.simulator.set_mode("SENSOR_DRIFT")
    st.sidebar.warning("Mode: Injected Drift")

if col_s4.button("❄️ Freeze"):
    st.session_state.simulator.set_mode("SENSOR_FREEZE")
    st.sidebar.warning("Mode: Injected Freeze")

col_s5, col_s6 = st.sidebar.columns(2)
if col_s5.button("🔊 Noise"):
    st.session_state.simulator.set_mode("SENSOR_NOISE")
    st.sidebar.warning("Mode: Injected Noise")

if col_s6.button("🚨 Machine Fault"):
    st.session_state.simulator.set_mode("MACHINE_BREAKDOWN")
    st.sidebar.error("Mode: Mechanical Anomaly!")

st.sidebar.markdown("---")
# Streaming speed
sample_btn = st.sidebar.button("Fetch New Telemetry Sample", use_container_width=True)

# Main Title & Status Bar
st.title("⚙️ Industrial Sensor Failure Detection System")
st.markdown("### Multi-Variable Analytics & Real-Time Fault Isolation")

# Process a new sample if triggered
if sample_btn:
    raw_sample = st.session_state.simulator.generate_sample()
    diag = st.session_state.analytics.process_telemetry(raw_sample)
    
    # Merge and log
    combined_record = {**raw_sample, **diag}
    log_telemetry(combined_record)
    
    if diag["fault_type"] != "NORMAL":
        severity = "CRITICAL" if diag["fault_type"] == "MACHINE_BREAKDOWN" else "WARNING"
        log_alert(diag["fault_type"], severity, diag["explanation"])

# Retrieve recent history from DB
history = get_recent_telemetry(limit=60)
df_hist = pd.DataFrame(history)

if not df_hist.empty:
    latest = df_hist.iloc[-1]
    status_type = latest["fault_type"]
    
    # Top KPI Banner
    col_kpi1, col_kpi2, col_kpi3, col_kpi4 = st.columns(4)
    
    with col_kpi1:
        if status_type == "NORMAL":
            st.metric("System Health", "HEALTHY", "Nominal State", delta_color="normal")
        elif status_type == "MACHINE_BREAKDOWN":
            st.metric("System Health", "CRITICAL", "Mechanical Fault", delta_color="inverse")
        else:
            st.metric("System Health", "FAULT DETECTED", status_type, delta_color="inverse")

    with col_kpi2:
        vib_val = f"{latest['vib_mag']:.3f} g"
        st.metric("Vibration (RMS Magnitude)", vib_val, f"Z: {latest['vib_z']:.2f}g")

    with col_kpi3:
        temp_val = f"{latest['temp']:.2f} °C"
        st.metric("Machine Temp (BMP280)", temp_val, "Threshold: 60°C")

    with col_kpi4:
        press_val = f"{latest['pressure']:.1f} hPa"
        st.metric("Pressure (BMP280)", press_val, "Normal: 1013 hPa")

    # Diagnostic Alert Callout
    if status_type != "NORMAL":
        if status_type == "MACHINE_BREAKDOWN":
            st.error(f"🚨 **MACHINE MECHANICAL BREAKDOWN DETECTED!**\n\n**Diagnostic Evidence:** {latest['fault_type']} (Confidence: {latest['confidence']*100:.1f}%)\n\n**Root-Cause Rationale:** Coupled multi-variable surge across both vibration and temperature channels confirms genuine mechanical damage.\n\n**Operator Action:** {st.session_state.analytics.history[-1] if len(st.session_state.analytics.history)>0 else ''} Immediate equipment shutdown advised.")
        else:
            st.warning(f"⚠️ **SENSOR TRANSDUCER FAILURE IDENTIFIED!**\n\n**Failure Category:** {status_type} | **Target Sensor:** {'MPU-6050 Accelerometer' if 'SPIKE' in status_type or 'FREEZE' in status_type else 'BMP280 Temperature'}\n\n**Multi-Variable Decoupling Result:** Telemetry anomaly is uncoupled with companion physical channels; machine remains mechanically safe.\n\n**Maintenance Recommendation:** Sensor calibration or wiring inspection required.")

    st.markdown("---")

    # Charts Row 1: Time Series Plots
    c1, c2 = st.columns([2, 1])

    with c1:
        st.subheader("📊 Real-Time Multi-Axis Telemetry Stream")
        fig_vib = go.Figure()
        fig_vib.add_trace(go.Scatter(y=df_hist["vib_mag"], mode='lines+markers', name='Vibration RMS (g)', line=dict(color='#2563EB', width=2)))
        fig_vib.add_trace(go.Scatter(y=df_hist["temp"] / 50.0, mode='lines', name='Temp (Normalized / 50)', line=dict(color='#EF4444', width=2, dash='dash')))
        fig_vib.update_layout(height=320, margin=dict(l=20, r=20, t=30, b=20), legend=dict(orientation="h"))
        st.plotly_chart(fig_vib, use_container_width=True)

    with c2:
        st.subheader("🔍 Multi-Variable Cross-Correlation")
        corr = st.session_state.analytics.get_correlation_matrix()
        fig_corr = px.imshow(corr, text_auto=True, color_continuous_scale="Blues", aspect="auto")
        fig_corr.update_layout(height=320, margin=dict(l=20, r=20, t=30, b=20))
        st.plotly_chart(fig_corr, use_container_width=True)

    # Charts Row 2: Anomaly Score & Sensor Health Index
    c3, c4 = st.columns(2)

    with c3:
        st.subheader("📈 Isolation Forest Anomaly Score Timeline")
        fig_anom = go.Figure()
        fig_anom.add_trace(go.Scatter(y=df_hist["anomaly_score"], mode='lines+markers', name='Anomaly Score', line=dict(color='#DC2626', width=2)))
        fig_anom.add_hline(y=0.65, line_dash="dot", annotation_text="Threshold (0.65)", line_color="#991B1B")
        fig_anom.update_layout(height=260, yaxis=dict(range=[0, 1]), margin=dict(l=20, r=20, t=30, b=20))
        st.plotly_chart(fig_anom, use_container_width=True)

    with c4:
        st.subheader("🛡️ Transducer Health Gauges")
        # Compute health based on recent failure modes
        recent_faults = df_hist["fault_type"].tail(15)
        mpu_health = 100 - (recent_faults.str.contains("SPIKE|FREEZE|NOISE").sum() * 15)
        bmp_health = 100 - (recent_faults.str.contains("DRIFT").sum() * 20)
        mpu_health = max(5, min(100, mpu_health))
        bmp_health = max(5, min(100, bmp_health))

        col_g1, col_g2 = st.columns(2)
        with col_g1:
            st.metric("MPU-6050 Health Index", f"{mpu_health}%")
            st.progress(mpu_health / 100.0)
            st.caption("Status: " + ("Nominal" if mpu_health > 70 else "Check Transducer"))

        with col_g2:
            st.metric("BMP280 Health Index", f"{bmp_health}%")
            st.progress(bmp_health / 100.0)
            st.caption("Status: " + ("Nominal" if bmp_health > 70 else "Recalibrate"))

    # Table of Recent Telemetry
    st.subheader("📋 Live Telemetry & Diagnostic Audit Trail")
    display_cols = ["id", "timestamp", "vib_mag", "temp", "pressure", "anomaly_score", "fault_type", "confidence"]
    st.dataframe(df_hist[display_cols].tail(10), use_container_width=True)

else:
    st.info("No telemetry logs found yet. Click 'Fetch New Telemetry Sample' in the sidebar or start the automated simulator to begin monitoring.")
