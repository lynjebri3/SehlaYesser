"""
Smart Warehouse Dashboard - Snapshot Release
Main Streamlit application
"""

import streamlit as st
import cv2
import time
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime
import sys
import os
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from detection.qr_scanner import QRScanner
from detection.vision_engine import VisionEngine
from detection.inventory_fusion import InventoryFusion
from database.db_manager import DatabaseManager
from config import PRODUCTS, SHELVES, DETECTION_CONFIG, SNAPSHOT_PATH

# ============================================
# PAGE CONFIGURATION
# ============================================
st.set_page_config(
    page_title="Smart Warehouse - AI Inventory",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================
# CUSTOM CSS
# ============================================
st.markdown("""
<style>
    .main-title {
        font-size: 56px !important;
        font-weight: bold;
        background: linear-gradient(90deg, #FF6B35, #F7931E, #FBB03B);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 10px;
    }
    .subtitle {
        font-size: 22px;
        color: #555;
        margin-bottom: 30px;
    }
    .stMetric {
        background: linear-gradient(135deg, #2c3e50 0%, #000000 100%);
        padding: 20px;
        border-radius: 10px;
        color: #f1c40f;
    }
    .snapshot-box {
        border: 2px solid #34495e;
        border-radius: 10px;
        padding: 5px;
        background-color: #1a1a1a;
    }
</style>
""", unsafe_allow_html=True)

# ============================================
# INITIALIZE COMPONENTS
# ============================================

@st.cache_resource
def init_system():
    """Initialize all system components"""
    components = {}
    try:
        # QR Scanner
        if DETECTION_CONFIG['enable_qr']:
            components['qr'] = QRScanner()
        
        # Vision Engine
        if DETECTION_CONFIG['enable_cv']:
            components['cv'] = VisionEngine()
        
        # Fusion System
        components['fusion'] = InventoryFusion()
        
        # Database
        components['db'] = DatabaseManager()
        
    except Exception as e:
        st.error(f"System initialization error: {e}")
    return components

# Initialize
if 'components' not in st.session_state:
    with st.spinner("🚀 Initializing Smart Warehouse System..."):
        st.session_state.components = init_system()

components = st.session_state.components

# ============================================
# SESSION STATE
# ============================================
if 'monitoring' not in st.session_state:
    st.session_state.monitoring = False

if 'inventory_log' not in st.session_state:
    st.session_state.inventory_log = []

if 'last_snapshot' not in st.session_state:
    st.session_state.last_snapshot = None

if 'selected_shelf' not in st.session_state:
    st.session_state.selected_shelf = list(SHELVES.keys())[0]

# ============================================
# SIDEBAR
# ============================================
st.sidebar.title("⚙️ System Control")
st.sidebar.markdown("---")

# Shelf Selector
st.sidebar.markdown("### 🏷️ Active Shelf")
selected_shelf_id = st.sidebar.selectbox(
    "Select Shelf to Monitor",
    options=list(SHELVES.keys()),
    format_func=lambda x: f"{x.upper()}: {SHELVES[x]['name']}"
)
st.session_state.selected_shelf = selected_shelf_id

st.sidebar.markdown("---")

# Start/Stop monitoring
if st.sidebar.button(
    "▶️ START MONITORING" if not st.session_state.monitoring else "⏹️ STOP MONITORING",
    type="primary",
    use_container_width=True
):
    st.session_state.monitoring = not st.session_state.monitoring
    
    if st.session_state.monitoring:
        components['cv'].start_background_loop()
    else:
        components['cv'].stop_background_loop()
    st.rerun()

# Manual Snapshot
if st.session_state.monitoring:
    if st.sidebar.button("📸 TAKE SNAPSHOT", use_container_width=True):
        path = components['cv'].save_snapshot(shelf_id=st.session_state.selected_shelf)
        if path:
            st.session_state.last_snapshot = path
            st.sidebar.success("Snapshot Captured!")

st.sidebar.markdown("---")
st.sidebar.markdown("### 📊 Background Status")
if st.session_state.monitoring:
    st.sidebar.success(f"🔴 ACTIVE - Scanning {SHELVES[st.session_state.selected_shelf]['name']}")
else:
    st.sidebar.info("⏸️ STANDBY")

# ============================================
# MAIN LAYOUT
# ============================================
st.markdown('<p class="main-title">📦 Smart Warehouse</p>', unsafe_allow_html=True)
st.markdown(f'<p class="subtitle">Shelf Monitoring System - <b>{SHELVES[st.session_state.selected_shelf]["name"]}</b></p>', unsafe_allow_html=True)
st.markdown("---")

# Row 1: Snapshot and Info
col_snap, col_info = st.columns([1.5, 1])

with col_snap:
    st.markdown("### 🖼️ Latest Shelf Capture")
    snapshot_placeholder = st.empty()
    
    # Display snapshot
    if st.session_state.last_snapshot and os.path.exists(st.session_state.last_snapshot):
        snapshot_placeholder.image(st.session_state.last_snapshot, use_container_width=True, caption="Latest Snapshot")
    else:
        snapshot_placeholder.info("No snapshots captured yet. Press 'START MONITORING' and take a snapshot.")

with col_info:
    st.markdown("### 🔢 Shelf Inventory")
    counts_placeholder = st.empty()
    
    st.markdown("### 🏷️ Shelf Details")
    shelf = SHELVES[st.session_state.selected_shelf]
    st.info(f"**Name:** {shelf['name']}\n\n**Height:** {shelf['height']}cm\n\n**Capacity:** {shelf['capacity']} items")

st.markdown("---")

# Row 2: Metrics
col_m1, col_m2, col_m3 = st.columns(3)
m1_placeholder = col_m1.empty()
m2_placeholder = col_m2.empty()
m3_placeholder = col_m3.empty()

# Row 3: Trends
st.markdown("### 📈 Inventory Trends")
trend_placeholder = st.empty()


# ============================================
# MONITORING FRAGMENT (Low Frequency Refresh)
# ============================================

@st.fragment(run_every=2.0)
def update_inventory_ui():
    """
    Refresh the UI with latest background data
    """
    if not st.session_state.monitoring:
        return

    # Pull latest data from background thread
    with components['cv'].lock:
        counts = components['cv'].latest_counts
        frame = components['cv'].latest_frame
        
    # 1. Update Metrics
    pa = counts.get('ProductA', 0)
    pb = counts.get('ProductB', 0)
    total = sum(counts.values())
    
    m1_placeholder.metric(f"🔵 {PRODUCTS['ProductA']['name']}", pa)
    m2_placeholder.metric(f"🟦 {PRODUCTS['ProductB']['name']}", pb)
    m3_placeholder.metric("📦 Total Items", total)
    
    # 2. Update Info Table
    inv_data = []
    for pid, qty in counts.items():
        if pid in PRODUCTS:
            p = PRODUCTS[pid]
            status = "🔴 OUT" if qty == 0 else ("🟡 LOW" if qty < p['min_stock'] else "🟢 OK")
            inv_data.append({'Product': p['name'], 'Qty': qty, 'Status': status})
    
    if inv_data:
        counts_placeholder.dataframe(pd.DataFrame(inv_data), use_container_width=True, hide_index=True)
    else:
        counts_placeholder.warning("No items detected in active view.")

    # 3. Log into History
    st.session_state.inventory_log.append({'timestamp': datetime.now(), **counts})
    if len(st.session_state.inventory_log) > 50: st.session_state.inventory_log.pop(0)

    # 4. Update Trend Chart
    if len(st.session_state.inventory_log) > 2:
        df = pd.DataFrame(st.session_state.inventory_log)
        fig = px.line(df, x='timestamp', y=[c for c in df.columns if c != 'timestamp'],
                      title="Inventory History", template="plotly_dark")
        fig.update_layout(margin=dict(l=10, r=10, t=30, b=10), height=300)
        trend_placeholder.plotly_chart(fig, use_container_width=True)

# Start UI update fragment
update_inventory_ui()
