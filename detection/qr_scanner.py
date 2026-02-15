"""
QR Code Scanner
Detects and decodes QR codes from camera frames
"""

import cv2
from pyzbar import pyzbar
from pyzbar.pyzbar import ZBarSymbol
import numpy as np
from datetime import datetime
import json
import os

from config import QR_CONFIG, PRODUCTS

class QRScanner:
    """Scans and identifies products using QR codes"""
    
    def __init__(self):
        """Initialize QR scanner"""
        
        print("📷 Initializing QR Scanner...")
        
        self.enabled = QR_CONFIG['enabled']
        self.scan_interval = QR_CONFIG['scan_interval']
        self.frame_count = 0
        
        # Load QR database
        self.qr_database = self.load_qr_database()
        
        # Detection history
        self.detected_qr_codes = []
        
        print("✅ QR Scanner initialized\n")
    
    def load_qr_database(self):
        """Load QR code to product mapping"""
        
        db_file = QR_CONFIG.get('database', 'data/qr_database.json')
        
        if os.path.exists(db_file):
            with open(db_file, 'r') as f:
                return json.load(f)
        else:
            # Create from PRODUCTS config
            db = {}
            for product_id, product_info in PRODUCTS.items():
                qr_code = product_info['qr_code']
                db[qr_code] = {
                    'product_id': product_id,
                    'name': product_info['name'],
                    'price': product_info['price']
                }
            
            # Save database
            os.makedirs(os.path.dirname(db_file), exist_ok=True)
            with open(db_file, 'w') as f:
                json.dump(db, f, indent=2)
            
            return db
    
    def scan_frame(self, frame):
        """
        Scan frame for QR codes
        
        Args:
            frame: OpenCV image (BGR)
            
        Returns:
            list of detected QR codes with product info
        """
        
        if not self.enabled:
            return []
        
        # Only scan every N frames for performance
        self.frame_count += 1
        if self.frame_count % self.scan_interval != 0:
            return []
        
        # Decode QR codes
        qr_codes = pyzbar.decode(frame, symbols=[ZBarSymbol.QRCODE])
        
        detections = []
        
        for qr in qr_codes:
            # Get QR data
            qr_data = qr.data.decode('utf-8')
            
            # Get bounding box
            x, y, w, h = qr.rect
            
            # Look up product
            product_info = self.qr_database.get(qr_data)
            
            if product_info:
                detection = {
                    'qr_data': qr_data,
                    'product_id': product_info['product_id'],
                    'product_name': product_info['name'],
                    'bbox': (x, y, w, h),
                    'center': (x + w//2, y + h//2),
                    'confidence': 1.0,  # QR codes are 100% reliable
                    'timestamp': datetime.now().isoformat(),
                    'source': 'qr'
                }
                
                detections.append(detection)
        
        return detections
    
    def annotate_frame(self, frame, qr_detections):
        """
        Draw QR code detections on frame
        
        Args:
            frame: OpenCV image
            qr_detections: List of QR detections
            
        Returns:
            annotated frame
        """
        
        annotated = frame.copy()
        
        for detection in qr_detections:
            x, y, w, h = detection['bbox']
            
            # Draw bounding box (green for QR)
            cv2.rectangle(
                annotated,
                (x, y),
                (x + w, y + h),
                (0, 255, 0),  # Green
                3
            )
            
            # Draw label
            label = f"QR: {detection['product_name']}"
            
            # Label background
            (label_w, label_h), _ = cv2.getTextSize(
                label,
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                2
            )
            
            cv2.rectangle(
                annotated,
                (x, y - label_h - 10),
                (x + label_w, y),
                (0, 255, 0),
                -1
            )
            
            # Label text
            cv2.putText(
                annotated,
                label,
                (x, y - 5),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 0, 0),
                2
            )
            
            # Draw center point
            cx, cy = detection['center']
            cv2.circle(annotated, (cx, cy), 5, (0, 255, 0), -1)
        
        return annotated
    
    def get_product_info(self, qr_data):
        """Get full product info from QR data"""
        
        product_info = self.qr_database.get(qr_data)
        
        if product_info:
            product_id = product_info['product_id']
            if product_id in PRODUCTS:
                return PRODUCTS[product_id]
        
        return None


# ============================================
# Test Code
# ============================================
if __name__ == "__main__":
    print("\n" + "="*60)
    print("QR SCANNER TEST")
    print("="*60 + "\n")
    
    scanner = QRScanner()
    
    # Open camera
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    
    print("📷 Camera opened")
    print("Show QR codes to camera...")
    print("Press 'q' to quit\n")
    
    try:
        while True:
            ret, frame = cap.read()
            
            if not ret:
                break
            
            # Scan for QR codes
            qr_detections = scanner.scan_frame(frame)
            
            # Annotate frame
            if qr_detections:
                frame = scanner.annotate_frame(frame, qr_detections)
                
                # Print detections
                for detection in qr_detections:
                    print(f"✅ Detected: {detection['product_name']}")
            
            # Display
            cv2.imshow('QR Scanner Test', frame)
            
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
    
    except KeyboardInterrupt:
        print("\n⏹️  Stopped")
    
    finally:
        cap.release()
        cv2.destroyAllWindows()
        print("\n✅ Test complete\n")