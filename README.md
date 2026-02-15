# 📦 Smart Warehouse - Local AI Inventory

A clean, localized inventory system using **YOLOv8** and **QR Codes** for real-time monitoring via USB camera.

---

## 🚀 Installation

1. **Setup Virtual Environment:**
   ```powershell
   python -m venv venv
   .\venv\Scripts\activate
   ```

2. **Install Dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```

---

## ⚙️ Configuration

Edit `config.py` to set your camera ID (typically `0` for internal, `1` for external USB):

```python
CAMERA_CONFIG = {
    'camera_id': 0, 
    'resolution': (1280, 720)
}
```

---

## ▶️ Running the Application

Start the web dashboard:

```powershell
streamlit run dashboard/app.py
```

- **Start Monitoring**: Click "START MONITORING" in the sidebar to begin.
- **Save Counts**: Use "TAKE SNAPSHOT" to record current inventory. 
- **Persistence**: Counts are automatically saved to `data/inventory_state.json`.

---
🚀 *Ready for local industrial monitoring.*