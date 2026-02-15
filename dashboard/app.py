"""
Smart Warehouse Dashboard - USB Edition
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
import json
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

from utils.camera_control import move_camera_to_shelf

# ============================================
# PERSISTENCE HELPERS
# ============================================
INVENTORY_FILE = 'data/inventory_state.json'

def save_inventory_state():
    """Save session totals to a JSON file"""
    os.makedirs('data', exist_ok=True)
    with open(INVENTORY_FILE, 'w') as f:
        json.dump(st.session_state.session_totals, f)

def load_inventory_state():
    """Load session totals from a JSON file if it exists"""
    if os.path.exists(INVENTORY_FILE):
        try:
            with open(INVENTORY_FILE, 'r') as f:
                data = json.load(f)
                return data
        except:
            pass
    return {'ProductA': 0, 'ProductB': 0}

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

if 'last_moved_shelf' not in st.session_state:
    st.session_state.last_moved_shelf = None

if 'is_moving' not in st.session_state:
    st.session_state.is_moving = False

if 'snapshot_counts' not in st.session_state:
    st.session_state.snapshot_counts = {}

if 'session_totals' not in st.session_state:
    st.session_state.session_totals = load_inventory_state()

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

# Trigger Movement if shelf changed
if selected_shelf_id != st.session_state.last_moved_shelf:
    if st.session_state.monitoring:
        with st.sidebar:
            with st.spinner(f"Moving camera to {SHELVES[selected_shelf_id]['name']}..."):
                st.session_state.is_moving = True
                move_camera_to_shelf(selected_shelf_id)
                st.session_state.last_moved_shelf = selected_shelf_id
                time.sleep(2) # Buffer for movement logic
                
                # Auto-scan once arrived (Additive)
                path, counts = components['cv'].save_snapshot(shelf_id=selected_shelf_id)
                if path:
                    st.session_state.last_snapshot = path
                    st.session_state.snapshot_counts = counts
                    # Add to session totals
                    for pid, qty in counts.items():
                        st.session_state.session_totals[pid] = st.session_state.session_totals.get(pid, 0) + qty
                    save_inventory_state()
                
                st.session_state.is_moving = False
                st.session_state.selected_shelf = selected_shelf_id
    else:
        st.session_state.selected_shelf = selected_shelf_id
        st.session_state.last_moved_shelf = selected_shelf_id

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
        # Initial scan (Additive)
        time.sleep(1) # Wait for camera to warm up
        path, counts = components['cv'].save_snapshot(shelf_id=st.session_state.selected_shelf)
        if path:
            st.session_state.last_snapshot = path
            st.session_state.snapshot_counts = counts
            for pid, qty in counts.items():
                st.session_state.session_totals[pid] = st.session_state.session_totals.get(pid, 0) + qty
            save_inventory_state()
    else:
        components['cv'].stop_background_loop()
    st.rerun()

# Manual Snapshot
if st.session_state.monitoring:
    if st.sidebar.button("📸 TAKE SNAPSHOT", use_container_width=True):
        path, counts = components['cv'].save_snapshot(shelf_id=st.session_state.selected_shelf)
        if path:
            st.session_state.last_snapshot = path
            st.session_state.snapshot_counts = counts
            # Add to session totals
            for pid, qty in counts.items():
                st.session_state.session_totals[pid] = st.session_state.session_totals.get(pid, 0) + qty
            save_inventory_state()
            st.sidebar.success("Snapshot Captured & Added!")

# Reset Session
st.sidebar.markdown("---")
if st.sidebar.button("🧹 RESET SESSION TOTALS", use_container_width=True):
    st.session_state.session_totals = {'ProductA': 0, 'ProductB': 0}
    st.session_state.inventory_log = []
    if os.path.exists(INVENTORY_FILE):
        os.remove(INVENTORY_FILE)
    st.sidebar.success("Inventory Reset to Zero!")
    st.rerun()

st.sidebar.markdown("---")
st.sidebar.markdown("### 📊 Background Status")
if st.session_state.monitoring:
    if st.session_state.is_moving:
        st.sidebar.warning(f"🟡 MOVING - Traveling to {SHELVES[st.session_state.selected_shelf]['name']}")
    else:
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
        snapshot_placeholder.image(st.session_state.last_snapshot, use_container_width=True, caption="Latest Snapshot Report")
    else:
        snapshot_placeholder.info("No snapshots captured yet. Press 'START MONITORING' and take a snapshot.")

with col_info:
    st.markdown("### 🔢 Last Shelf Scan")
    counts_placeholder = st.empty()
    
    st.markdown("### 🏷️ Shelf Details")
    shelf = SHELVES[st.session_state.selected_shelf]
    st.info(f"**Name:** {shelf['name']}\n\n**Height:** {shelf['height']}cm\n\n**Capacity:** {shelf['capacity']} items")

st.markdown("---")

# Row 2: Cumulative Metrics (Global Session)
st.markdown("### 📊 Warehouse Global Totals (Cumulative Session)")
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
    Refresh the UI with latest scan data
    """
    if not st.session_state.monitoring:
        return

    # 1. Update Cumulative Metrics (Persistent Session Totals)
    pa = st.session_state.session_totals.get('ProductA', 0)
    pb = st.session_state.session_totals.get('ProductB', 0)
    total = sum(st.session_state.session_totals.values())
    
    m1_placeholder.metric(f"🔵 {PRODUCTS['ProductA']['name']}", pa)
    m2_placeholder.metric(f"🟦 {PRODUCTS['ProductB']['name']}", pb)
    m3_placeholder.metric("📦 Warehouse Total", total)

    # 2. Status handling during movement
    if st.session_state.is_moving:
        counts_placeholder.warning("Camera is repositioning... Please wait.")
        return

    # 3. Update "Last Scan" table (Current snapshot data)
    counts = st.session_state.snapshot_counts
    inv_data = []
    for pid, qty in counts.items():
        if pid in PRODUCTS:
            p = PRODUCTS[pid]
            status = "🔴 OUT" if qty == 0 else ("🟡 LOW" if qty < p['min_stock'] else "🟢 OK")
            inv_data.append({'Product': p['name'], 'Qty': qty, 'Status': status})
    
    if inv_data:
        counts_placeholder.dataframe(pd.DataFrame(inv_data), use_container_width=True, hide_index=True)
    else:
        counts_placeholder.info("Snapshot processed. No items detected.")

    # 4. Log into History (Additive session counts)
    if st.session_state.session_totals:
        st.session_state.inventory_log.append({
            'timestamp': datetime.now(), 
            **st.session_state.session_totals
        })
        if len(st.session_state.inventory_log) > 50: st.session_state.inventory_log.pop(0)

    # 5. Update Trend Chart
    if len(st.session_state.inventory_log) > 2:
        df = pd.DataFrame(st.session_state.inventory_log)
        fig = px.line(df, x='timestamp', y=[c for c in df.columns if c != 'timestamp'],
                      title="Session Inventory History (Cumulative)", template="plotly_dark")
        fig.update_layout(margin=dict(l=10, r=10, t=30, b=10), height=300)
        trend_placeholder.plotly_chart(fig, use_container_width=True)

# Start UI update fragment
update_inventory_ui()
