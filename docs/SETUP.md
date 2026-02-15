# 🔧 Setup Guide

Detailed setup instructions for Smart Warehouse system.

---

## Prerequisites

### Hardware

**Required:**
- Camera (webcam or 8MP camera)
- Computer (PC/Mac/Linux/Raspberry Pi)

**Optional:**
- RFID reader (MFRC522 or similar)
- Multiple cameras for wider coverage

### Software

- **Python 3.8+** (check: `python3 --version`)
- **pip** (check: `pip --version`)
- **Internet connection** (for installation)

---

## Installation Steps

### Step 1: Download Project
```bash
# Extract the ZIP file
unzip smart-warehouse-cv.zip
cd smart-warehouse-cv
```

### Step 2: Run Setup Script

**Linux/Mac:**
```bash
chmod +x setup.sh
./setup.sh
```

**Windows:**
```powershell
# Install Python packages
pip install -r requirements.txt

# Generate QR codes
python utils/generate_qr_codes.py

# Test system
python utils/test_system.py
```

### Step 3: Verify Installation
```bash
python utils/test_system.py
```

You should see:
```
✅ QR Scanner: PASS
✅ RFID Reader: PASS
✅ Vision Engine: PASS
✅ Inventory Fusion: PASS
✅ Database: PASS
```

---

## Camera Setup

### 1. Connect Camera

- USB webcam: Plug in and verify detected
- Built-in webcam: Already connected
- 8MP camera: Connect via USB

### 2. Test Camera
```bash
# Run vision test
python detection/vision_engine.py
```

Press 'q' to quit if camera feed appears.

### 3. Find Camera ID

If default (0) doesn't work:
```python
# test_cameras.py
import cv2

for i in range(5):
    cap = cv2.VideoCapture(i)
    if cap.isOpened():
        print(f"Camera {i}: Available")
        cap.release()
    else:
        print(f"Camera {i}: Not available")
```

Update `config.py`:
```python
CAMERA_CONFIG = {
    'camera_id': 1,  # Your camera ID
}
```

---

## QR Code Setup

### 1. Generate QR Codes
```bash
python utils/generate_qr_codes.py
```

Output:
- Individual PNG files in `data/qr_codes/`
- Printable sheet: `data/qr_codes/PRINT_THIS.png`

### 2. Print QR Codes

**Settings:**
- Paper: A4 (210×297mm)
- Quality: High/Best
- Scale: 100% (do not fit to page)
- Color: Can be black & white

### 3. Apply QR Codes

1. Cut along dotted lines
2. Stick on products with clear tape
3. Ensure QR code is flat and visible
4. Face toward camera

---

## Camera Positioning

### Recommended Setup
```
           Camera
             ↓
         45° angle
           ↙
    ┌──────────┐
    │ Shelf 3  │
    ├──────────┤
    │ Shelf 2  │
    ├──────────┤
    │ Shelf 1  │
    └──────────┘

Distance: 2-3 meters
Height: Eye level or above top shelf
```

### Checklist

- ✅ All shelves visible in frame
- ✅ Even lighting (no harsh shadows)
- ✅ Camera stable (not shaking)
- ✅ QR codes readable
- ✅ Good focus

---

## Configuration

### Edit config.py

**1. Camera Settings:**
```python
CAMERA_CONFIG = {
    'camera_id': 0,              # Your camera
    'resolution': (1920, 1080),  # 1080p for 8MP
    'fps': 30,
}
```

**2. Enable/Disable Features:**
```python
DETECTION_CONFIG = {
    'enable_cv': True,    # Computer vision
    'enable_qr': True,    # QR codes
    'enable_rfid': False, # RFID (optional)
}
```

**3. Add Your Products:**
```python
PRODUCTS = {
    'MyProduct': {
        'name': 'My Product Name',
        'qr_code': 'MY-PROD-001',
        'cv_class': 'bottle',  # YOLO class
        'min_stock': 5,
        'price': 9.99,
    }
}
```

**4. Define Shelves:**
```python
ZONES = {
    'shelf_1': {'x1': 0, 'y1': 720, 'x2': 1920, 'y2': 1080},
    'shelf_2': {'x1': 0, 'y1': 360, 'x2': 1920, 'y2': 720},
    'shelf_3': {'x1': 0, 'y1': 0, 'x2': 1920, 'y2': 360},
}
```

---

## First Run

### Start Dashboard
```bash
streamlit run dashboard/app.py
```

### What to Expect

1. Browser opens to `http://localhost:8501`
2. Dashboard loads (may take 10-20 seconds)
3. Click "START MONITORING"
4. Camera feed appears
5. System starts detecting

### Verify Detection

Place a product with QR code in view:
- QR code should be highlighted in green
- Product name appears in inventory
- Detection count increases

---

## Troubleshooting

### "No module named 'ultralytics'"
```bash
pip install ultralytics
```

### "Camera not found"

- Check camera is connected
- Try different camera_id
- Close other camera apps

### "QR codes not detected"

- Ensure codes are printed clearly
- Improve lighting
- Move camera closer
- Check QR is facing camera

### Low FPS

- Lower resolution
- Close other apps
- Use GPU if available

---

## Optional: RFID Setup

If you have RFID hardware:

### 1. Install Libraries
```bash
pip install mfrc522 spidev RPi.GPIO
```

### 2. Enable in Config
```python
DETECTION_CONFIG = {
    'enable_rfid': True,
}

RFID_CONFIG = {
    'enabled': True,
    'simulation_mode': False,  # Use real hardware
}
```

### 3. Connect Hardware

Follow MFRC522 wiring guide for your board.

---

## Next Steps

Once setup is complete:

1. ✅ Read `docs/USAGE.md` for operating instructions
2. ✅ Read `docs/DEMO_SCRIPT.md` for presentation guide
3. ✅ Customize products and settings
4. ✅ Start monitoring your inventory!

---

**Setup complete! 🎉**