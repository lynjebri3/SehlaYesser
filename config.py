"""
Smart Warehouse Configuration
Focus: Computer Vision + QR Codes + RFID (optional)
"""

# ============================================
# CAMERA SETTINGS
# ============================================
CAM_WIDTH = 1280
CAM_HEIGHT = 720

# ============================================
# CAMERA SETTINGS
# ============================================
CAMERA_CONFIG = {
    'camera_id': 0,              # PC Camera (as per user request)
    'resolution': (CAM_WIDTH, CAM_HEIGHT), 
    'fps': 30,
}

# ============================================
# DETECTION SETTINGS
# ============================================
DETECTION_CONFIG = {
    # YOLO Model
    'model': 'yolov8n.pt',      # Nano model - Ultra-fast for real-time
    'confidence': 0.45,
    'iou_threshold': 0.45,
    'max_detections': 50,
    
    # Detection modes
    'enable_cv': True,          # Computer vision counting
    'enable_qr': True,          # QR code detection ⭐ PRIMARY
}

# ============================================
# QR CODE SETTINGS
# ============================================
QR_CONFIG = {
    'enabled': True,
    'scan_interval': 3,         # Scan for QR every N frames (for speed)
    'min_size': 50,             # Minimum QR size in pixels
    'database': 'data/qr_database.json',
}



# ============================================
# PRODUCT CATALOG
# ============================================
PRODUCTS = {
    'ProductA': {
        'name': 'Circle',
        'qr_code': 'PROD-A',
        'cv_class': 'circle',       # YOLO class (custom or mapped)
        'price': 1.00,
        'min_stock': 5,
        'max_stock': 20,
        'shelf_locations': ['shelf_1'],
    },
    'ProductB': {
        'name': 'Square',
        'qr_code': 'PROD-B',
        'cv_class': 'square',
        'price': 1.00,
        'min_stock': 5,
        'max_stock': 20,
        'shelf_locations': ['shelf_1'],
    },
}

# ============================================
# SHELF CONFIGURATION
# ============================================
SHELVES = {
    'shelf_1': {
        'name': 'Bottom Shelf',
        'height': 40,           # cm from ground
        'capacity': 15,
    },
    'shelf_2': {
        'name': 'Middle Shelf',
        'height': 80,
        'capacity': 15,
    },
    'shelf_3': {
        'name': 'Top Shelf',
        'height': 120,
        'capacity': 15,
    },
}

# Detection zones (update based on camera angle)
# Moving camera on belt -> Single active view (not split)
ZONES = {
    'active_view': {'x1': 0, 'y1': 0, 'x2': 1280, 'y2': 720},
}

# ============================================
# INVENTORY FUSION
# ============================================
FUSION_CONFIG = {
    'mode': 'weighted',         # 'qr_priority', 'cv_priority', 'weighted'
    
    # Weight for each detection method
    'weights': {
        'qr': 0.7,              # QR codes most reliable
        'cv': 0.3,              # CV for counting
    },
    
    # Confidence thresholds
    'min_confidence': {
        'qr': 0.95,             # QR very reliable
        'cv': 0.45,             # CV adjustable
    },
}

# ============================================
# ALERT SETTINGS
# ============================================
ALERT_CONFIG = {
    'low_stock': True,
    'out_of_stock': True,
    'mismatch': True,           # QR says "A" but CV sees "Square"
    'unknown_item': True,       # CV detected item without QR
}

# ============================================
# DATABASE
# ============================================
DATABASE_CONFIG = {
    'path': 'data/warehouse.db',
    'backup_enabled': True,
    'log_all_detections': True,
}

# ============================================
# DISPLAY & STORAGE
# ============================================
DISPLAY_CONFIG = {
    'show_camera_feed': True,
    'show_qr_overlay': True,
    'show_cv_boxes': True,
    'show_zones': True,
    'fps_display': True,
    
    # Colors (BGR for OpenCV)
    'qr_color': (0, 255, 0),        # Green
    'cv_color': (255, 165, 0),      # Orange
    'zone_color': (128, 128, 128),  # Gray
}

# Snapshot Storage (Local)
SNAPSHOT_PATH = 'data/snapshots'

# ============================================
# PERFORMANCE
# ============================================
PERFORMANCE_CONFIG = {
    'use_gpu': True,
    'half_precision': True,
    'max_fps': 30,
}