# 📖 Usage Guide

How to operate the Smart Warehouse system.

---

## Starting the System

### 1. Activate Environment (if using venv)
```bash
source venv/bin/activate  # Linux/Mac
# or
venv\Scripts\activate  # Windows
```

### 2. Launch Dashboard
```bash
streamlit run dashboard/app.py
```

### 3. Open Browser

- Automatically opens to `http://localhost:8501`
- Or manually navigate to that address

---

## Dashboard Interface

### Main Sections

**1. Camera Feed (Left)**
- Live video from camera
- Detection overlays (QR = green, CV = orange)
- Zone boundaries shown

**2. Inventory Panel (Right)**
- Current stock levels
- Product names and quantities
- Status indicators (🟢 OK, 🟡 LOW, 🔴 OUT)

**3. Alerts (Right)**
- Low stock warnings
- Out of stock critical alerts
- Mismatch notifications

**4. Statistics (Bottom)**
- Detection counts by source
- Total items
- FPS performance

**5. Trends (Bottom)**
- Historical inventory graphs
- Detection source breakdown

---

## Operating the System

### Starting Monitoring

1. Click **"START MONITORING"** in sidebar
2. Camera feed begins
3. System starts detecting
4. Inventory updates in real-time

### Stopping Monitoring

1. Click **"STOP MONITORING"** in sidebar
2. Camera feed pauses
3. Last inventory remains visible

---

## Detection Modes

### QR Code Detection

**How it works:**
- Camera scans for QR codes every frame
- Instant product identification
- 100% accuracy when visible

**Tips:**
- Ensure QR codes face camera
- Keep codes clean and flat
- Good lighting helps

**Troubleshooting:**
- If not detecting: move closer, improve light
- If detecting wrong: check QR code quality

### Computer Vision

**How it works:**
- YOLO detects objects in frame
- Counts items automatically
- Matches to product types

**Tips:**
- Adjust confidence slider (0.3-0.6)
- Lower = more detections
- Higher = fewer false positives

**Troubleshooting:**
- Too many false positives: raise confidence
- Missing items: lower confidence

### RFID (Optional)

**How it works:**
- Reads RFID tags when in range
- Batch reading capability
- No line-of-sight required

**Tips:**
- Keep tags within 5cm of reader
- Avoid metal interference

---

## Fusion System

### How It Works

System combines all sources:
```
QR: "I see ProductA"     (60% weight)
CV: "I see 3 bottles"    (30% weight)
RFID: "I read ProductA"  (10% weight)

Result: 3× ProductA (high confidence)
```

### Confidence Scores

- **3 sources agree** → 95%+ confidence
- **2 sources agree** → 85%+ confidence
- **1 source only** → 60% confidence

---

## Understanding Alerts

### Low Stock Warning (🟡)

- Quantity < minimum threshold
- Action: Restock soon
- Not critical yet

### Out of Stock Critical (🔴)

- Quantity = 0
- Action: Restock immediately
- Production may be blocked

### Mismatch Alert (⚠️)

- QR says "ProductA" but CV sees "bottle"
- Usually means QR on wrong product
- Check labels

---

## Exporting Data

### Inventory Log

1. Click **"Download Inventory Log"** in sidebar
2. Click **"Download CSV"**
3. Opens in Excel/Sheets

**Contains:**
- Timestamp
- Product quantities
- Historical snapshots

### Database Export

The SQLite database is at: `data/warehouse.db`

Can be opened with:
- SQLite Browser
- Python sqlite3
- Any SQL tool

---

## Best Practices

### Daily Operation

**Start of Day:**
1. Start monitoring
2. Verify all products detected
3. Check alerts

**During Day:**
- Monitor trends
- Respond to alerts
- Add/remove inventory

**End of Day:**
- Export inventory log
- Review statistics
- Stop monitoring

### Weekly Tasks

- Print new QR codes if needed
- Clean camera lens
- Check detection accuracy
- Review trends

### Maintenance

- Update products in config
- Backup database
- Clean QR codes
- Verify camera position

---

## Advanced Features

### Custom Products

Add in `config.py`:
```python
'CustomProduct': {
    'name': 'My Custom Item',
    'qr_code': 'CUSTOM-001',
    'cv_class': 'bottle',
    'min_stock': 10,
    'price': 15.99,
}
```

Then regenerate QR codes:
```bash
python utils/generate_qr_codes.py
```

### Adjusting Zones

Edit zone coordinates in `config.py`:
```python
ZONES = {
    'my_shelf': {
        'x1': 100,
        'y1': 200,
        'x2': 800,
        'y2': 600
    }
}
```

Use `zone_calibration.py` to find coordinates.

### Multi-Camera Support

*Future enhancement - coming soon*

---

## Performance Optimization

### If FPS is Low

1. Lower resolution:
```python
'resolution': (1280, 720)  # Instead of 1080p
```

2. Reduce detection frequency:
```python
QR_CONFIG = {
    'scan_interval': 5,  # Every 5 frames
}
```

3. Use GPU if available

### If Detection is Slow

- Close other applications
- Use lighter YOLO model:
```python
'model': 'yolov8n.pt'  # Nano (fastest)
```

---

## Common Workflows

### Restocking

1. Add items to shelf
2. Ensure QR codes visible
3. Watch inventory update
4. Verify count is correct

### Inventory Check

1. Start monitoring
2. Let system run for 30 seconds
3. Review inventory panel
4. Export to CSV if needed

### Finding Missing Items

1. Check inventory panel
2. Look for 🔴 OUT status
3. Check last seen in database
4. Locate and restock

---

## Keyboard Shortcuts

*In development - coming soon*

---

## Mobile Access

Dashboard is web-based, so you can access from any device on same network:

1. Find computer's IP: `ifconfig` or `ipconfig`
2. On phone/tablet: `http://[IP]:8501`
3. Full functionality available

---

## Support

### Getting Help

1. Check logs in dashboard
2. Run test: `python utils/test_system.py`
3. Review `docs/SETUP.md`
4. Check `README.md`

### Common Issues

See Troubleshooting section in `README.md`

---

**Happy monitoring! 📦**