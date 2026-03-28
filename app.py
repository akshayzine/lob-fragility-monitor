import streamlit as st
import pandas as pd
import numpy as np
import json
import time
import os
import plotly.graph_objects as go
from engine import FragilityEngine
from brain import StructuralInspector

# --- 1. CONFIGURATION & LIGHT THEME UI ---
st.set_page_config(page_title="LOB Fragility Monitor", layout="wide")

# CSS: Nukes the header/icons, forces Light Theme, and styles the Risk Memo
custom_style = """
    <style>
    /* Nuke the entire header (removes Stop, Deploy, and the swimming icon) */
    [data-testid="stHeader"] {display:none !important;}
    footer {visibility: hidden;}
    
    /* Force Light Theme Aesthetics */
    .stApp {
        background-color: #ffffff;
        color: #1e2130;
    }
    
    /* Make BOLD text in the Risk Memo pop in the light theme */
    .stAlert b, .stAlert strong {
        color: #007bff !important;
        font-weight: 800 !important;
    }

    /* Professional metric styling for light theme */
    [data-testid="stMetricValue"] {
        font-family: 'Courier New', monospace; 
        color: #007bff;
    }
    
    .block-container {padding-top: 2rem;}
    </style>
"""
st.markdown(custom_style, unsafe_allow_html=True)

# Initialize Session State
if 'engine' not in st.session_state:
    st.session_state.engine = FragilityEngine()
    st.session_state.inspector = StructuralInspector()
    st.session_state.metrics_history = []
    st.session_state.last_ai_update = 0
    st.session_state.last_metrics = None
    st.session_state.run_loop = False  # Control for the start/stop logic

# --- 2. SIDEBAR: CONTROL CENTER ---
st.sidebar.title("🛡️ Command Center")

raw_dir = "data/raw"
files = [f for f in os.listdir(raw_dir) if f.endswith(".jsonl")] if os.path.exists(raw_dir) else []

selected_file = st.sidebar.selectbox("Select Market Event", sorted(files, reverse=True))
replay_speed = st.sidebar.slider("Replay Speed (Sec/Tick)", 0.05, 1.0, 0.2)

# Start and Stop Buttons placed together for convenience
col_start, col_stop = st.sidebar.columns(2)
start_btn = col_start.button("🚀 Start", use_container_width=True)
stop_btn = col_stop.button("🛑 Stop", use_container_width=True)

if start_btn:
    st.session_state.run_loop = True
    st.session_state.metrics_history = [] # Reset history on new start

if stop_btn:
    st.session_state.run_loop = False
    st.rerun()

st.sidebar.divider()
st.sidebar.subheader("System Status")
if st.session_state.inspector.enabled:
    st.sidebar.success("AI Inspector: ONLINE")
else:
    st.sidebar.warning("AI Inspector: OFFLINE")

# --- 3. MAIN DASHBOARD UI ---
st.title("🛡️ LOB Fragility Monitor")
st.caption("Microstructure Structural Integrity Radar | BTC/USDT")

m_col1, m_col2, m_col3, m_col4, m_col5 = st.columns(5)
cfi_p = m_col1.empty()
stress_p = m_col2.empty()
impact_p = m_col3.empty()
depl_p = m_col4.empty()
lag_p = m_col5.empty()

chart_col, log_col = st.columns([2, 1])
with chart_col:
    price_chart = st.empty()
    fragility_chart = st.empty()

with log_col:
    st.write("📋 **Inspector's Risk Memo**")
    ai_log_p = st.empty()

# --- 4. DASHBOARD UPDATE FUNCTIONS ---
def update_dashboard(m):
    cfi_p.metric("CFI (Fragility)", f"{m['cfi']:.1f}")
    stress_p.metric("Stress (F_t)", f"{m['f_t']:.4f}")
    impact_p.metric("Impact (I_t)", f"{m['i_t']:.4f}")
    depl_p.metric("Depletion", f"{m['d_t']:.1%}")
    lag_p.metric("Recovery Lag", f"{m['r_t']}ms")

    df = pd.DataFrame(st.session_state.metrics_history).tail(100)
    
    # Price Chart
    fig_p = go.Figure(go.Scatter(y=df['mid_price'], mode='lines', line=dict(color='#28a745', width=2)))
    fig_p.update_layout(height=280, margin=dict(l=0,r=0,t=10,b=10), template="plotly_white", 
                        yaxis=dict(autorange=True, fixedrange=False))
    price_chart.plotly_chart(fig_p, use_container_width=True)

    # Fragility Chart
    fig_f = go.Figure(go.Scatter(y=df['cfi'], fill='tozeroy', line=dict(color='#007bff', width=2)))
    fig_f.update_layout(height=280, margin=dict(l=0,r=0,t=10,b=10), template="plotly_white", yaxis=dict(range=[0, 100]))
    fragility_chart.plotly_chart(fig_f, use_container_width=True)

def handle_ai_logic(m):
    now = time.time()
    trigger = (now - st.session_state.last_ai_update > 15) or \
              (st.session_state.last_metrics and abs(m['cfi'] - st.session_state.last_metrics['cfi']) > 15)
    
    if trigger:
        note = st.session_state.inspector.get_assessment(m, st.session_state.last_metrics)
        ai_log_p.info(note)
        st.session_state.last_ai_update, st.session_state.last_metrics = now, m

# --- 5. EXECUTION LOOP ---
if st.session_state.run_loop and selected_file:
    file_path = os.path.join(raw_dir, selected_file)
    current_trades = []
    with open(file_path, 'r') as f:
        for line in f:
            if not st.session_state.run_loop: break # Respect the stop button
            
            msg = json.loads(line)
            stream, data = msg.get('stream', ''), msg.get('data', {})
            if "trade" in stream: current_trades.append(data)
            elif "depth20" in stream:
                metrics = st.session_state.engine.process_snapshot(current_trades, data)
                if metrics:
                    st.session_state.metrics_history.append(metrics)
                    update_dashboard(metrics)
                    handle_ai_logic(metrics)
                current_trades = []
                time.sleep(replay_speed)
