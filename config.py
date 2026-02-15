"""
Smart Warehouse Configuration
Optimized for Local USB Monitoring
"""

# ============================================
# CAMERA SETTINGS
# ============================================
CAM_WIDTH = 1280
CAM_HEIGHT = 720

CAMERA_CONFIG = {
    'camera_id': 0,              # USB Camera (Primary)
    'use_pi_cam': False,         # Local USB mode
    'resolution': (CAM_WIDTH, CAM_HEIGHT), 
    'fps': 30,
}

# ============================================
# STEPPER MOTOR SETTINGS (Shelf Simulated)
# ============================================
SHELF_POSITIONS = {
    'shelf_1': 0,      # Bottom Shelf
    'shelf_2': 1000,   # Middle Shelf
    'shelf_3': 2000,   # Top Shelf
}

# ============================================
# DETECTION SETTINGS
# ============================================
DETECTION_CONFIG = {
    'model': 'yolov8n.pt',
    'confidence': 0.45,
    'iou_threshold': 0.45,
    'max_detections': 50,
    'enable_cv': True,
    'enable_qr': True,
}

# ============================================
# QR CODE SETTINGS
# ============================================
QR_CONFIG = {
    'enabled': True,
    'scan_interval': 3,
    'min_size': 50,
    'database': 'data/qr_database.json',
}

# ============================================
# PRODUCT CATALOG
# ============================================
PRODUCTS = {
    'ProductA': {
        'name': 'Circle',
        'qr_code': 'PROD-A',
        'cv_class': 'circle',
        'price': 1.00,
        'min_stock': 5,
        'max_stock': 20,
        'shelf_locations': ['shelf_1', 'shelf_2', 'shelf_3'],
    },
    'ProductB': {
        'name': 'Square',
        'qr_code': 'PROD-B',
        'cv_class': 'square',
        'price': 1.00,
        'min_stock': 5,
        'max_stock': 20,
        'shelf_locations': ['shelf_1', 'shelf_2', 'shelf_3'],
    },
}

# ============================================
# SHELF CONFIGURATION
# ============================================
SHELVES = {
    'shelf_1': {'name': 'Bottom Shelf', 'height': 40, 'capacity': 15},
    'shelf_2': {'name': 'Middle Shelf', 'height': 80, 'capacity': 15},
    'shelf_3': {'name': 'Top Shelf', 'height': 120, 'capacity': 15},
}

ZONES = {
    'active_view': {'x1': 0, 'y1': 0, 'x2': 1280, 'y2': 720},
}

# ============================================
# INVENTORY FUSION
# ============================================
FUSION_CONFIG = {
    'mode': 'weighted',
    'weights': {'qr': 0.7, 'cv': 0.3},
    'min_confidence': {'qr': 0.95, 'cv': 0.45},
}

# ============================================
# STORAGE & DB
# ============================================
SNAPSHOT_PATH = 'data/snapshots'
DATABASE_CONFIG = {
    'path': 'data/warehouse.db',
    'backup_enabled': True,
    'log_all_detections': True,
}

# Performance
PERFORMANCE_CONFIG = {
    'use_gpu': True,
    'half_precision': True,
    'max_fps': 30,
}

DISPLAY_CONFIG = {
    'show_camera_feed': True,
    'show_qr_overlay': True,
    'show_cv_boxes': True,
    'show_zones': True,
    'fps_display': True,
    'qr_color': (0, 255, 0),
    'cv_color': (255, 165, 0),
    'zone_color': (128, 128, 128),
}