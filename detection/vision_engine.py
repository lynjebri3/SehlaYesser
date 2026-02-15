"""
Computer Vision Engine
YOLOv8-based object detection and counting
"""

import cv2
import numpy as np
from ultralytics import YOLO
import time
from collections import defaultdict, deque
from datetime import datetime
import sys
import os

# Add parent directory to path for imports
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from config import (
    CAMERA_CONFIG,
    DETECTION_CONFIG,
    ZONES,
    PRODUCTS,
    DISPLAY_CONFIG,
    PERFORMANCE_CONFIG,
    SNAPSHOT_PATH
)
import threading
from queue import Queue

class VisionEngine:
    """Computer vision engine with background monitoring thread"""
    
    def __init__(self, camera_id=None, model_path=None):
        """Initialize vision engine"""
        
        print("🤖 Initializing Vision Engine...")
        
        # Camera setup
        self.camera_source = camera_id or CAMERA_CONFIG['camera_id']
        
        self.model_path = model_path or DETECTION_CONFIG['model']
        
        # Load YOLO model
        print(f"📦 Loading YOLO model: {self.model_path}")
        self.model = YOLO(self.model_path)
        
        # GPU support
        if PERFORMANCE_CONFIG['use_gpu']:
            try:
                import torch
                if torch.cuda.is_available():
                    self.model.to('cuda')
                    print("✅ GPU acceleration enabled")
                else:
                    print("⚠️  GPU not available, using CPU")
            except:
                print("⚠️  PyTorch not configured for GPU")
        
        # Initialize camera
        print(f"📹 Initializing Local Camera (ID {self.camera_source})...")
        
        # Threading state
        self.running = False
        self.thread = None
        self.lock = threading.Lock()
        
        # Shared Buffer for dashboard
        self.latest_frame = None
        self.latest_detections = []
        self.latest_counts = {}
        
        # Ensure snapshot dir exists
        os.makedirs(SNAPSHOT_PATH, exist_ok=True)
        
        # Zoom state
        self.zoom_level = 1.0
        self.max_zoom = 3.0
        
        # Detection settings
        self.confidence_threshold = DETECTION_CONFIG['confidence']
        self.zones = ZONES
        
        # Performance settings
        self.inference_frequency = 5
        self.inference_downscale_target = 640
        
        self.frame_count = 0
        self.fps = 0
        self.frame_times = deque(maxlen=30)
        
        self._init_camera()
        print("✅ Vision Engine ready\n")

    def _init_camera(self):
        """Initialize or Re-initialize camera source"""
        # cap_dshow for windows performance
        self.cap = cv2.VideoCapture(self.camera_source, cv2.CAP_DSHOW)
            
        if not self.cap.isOpened():
             print(f"❌ Could not open camera source: {self.camera_source}")
             return False
        
        # Set resolution
        self.width, self.height = CAMERA_CONFIG['resolution']
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
        
        actual_width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        actual_height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        print(f"✅ Camera resolution confirmed: {actual_width}x{actual_height}")
        
        return True

    def start_background_loop(self):
        """Start the background monitoring thread"""
        if self.running: return
        self.running = True
        self.thread = threading.Thread(target=self._background_loop, daemon=True)
        self.thread.start()
        print("🧵 Background monitoring thread started")

    def stop_background_loop(self):
        """Stop the background monitoring thread"""
        self.running = False
        if self.thread:
            self.thread.join(timeout=1.0)
        print("⏹️  Background monitoring thread stopped")

    def _background_loop(self):
        """Internal background processing loop with reconnection for IP streams"""
        while self.running:
            success, annotated, detections = self.process_frame()
            if success:
                with self.lock:
                    self.latest_frame = annotated
                    self.latest_detections = detections
                    self.latest_counts = self.count_inventory(detections)
            else:
                if self.use_pi_cam:
                    print("⚠️ Pi Stream lost. Attempting reconnection...")
                    self.cap.release()
                    time.sleep(2)
                    self._init_camera()
                else:
                    time.sleep(1) # Wait longer for local camera issues
            
            time.sleep(0.01)

    def save_snapshot(self, shelf_id="unknown"):
        """Save a screenshot of the current processed frame and return counts"""
        with self.lock:
            if self.latest_frame is None: return None, {}
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"snapshot_{shelf_id}_{timestamp}.jpg"
            filepath = os.path.join(SNAPSHOT_PATH, filename)
            
            cv2.imwrite(filepath, self.latest_frame)
            print(f"📸 Snapshot saved: {filename}")
            return filepath, self.latest_counts.copy()

    def detect_objects(self, frame):
        """
        Run YOLO detection on frame
        
        Args:
            frame: OpenCV image (BGR)
            
        Returns:
            YOLO results object
        """
        
        results = self.model(
            frame,
            conf=self.confidence_threshold,
            iou=DETECTION_CONFIG['iou_threshold'],
            max_det=DETECTION_CONFIG['max_detections'],
            verbose=False
        )
        
        return results[0]
    
    def process_detections(self, results):
        """
        Process YOLO results into structured detections
        
        Args:
            results: YOLO results
            
        Returns:
            List of detection dictionaries
        """
        
        detections = []
        
        if len(results.boxes) > 0:
            for box in results.boxes.data:
                x1, y1, x2, y2, conf, cls = box
                
                # Get class name
                class_id = int(cls)
                class_name = self.model.names[class_id]
                
                # Calculate center
                cx = int((x1 + x2) / 2)
                cy = int((y1 + y2) / 2)
                
                # Determine zone
                zone = self.get_zone(cx, cy)
                
                # Map to product (if possible)
                product_id = self.map_class_to_product(class_name)
                
                detection = {
                    'bbox': (int(x1), int(y1), int(x2), int(y2)),
                    'center': (cx, cy),
                    'class': class_name,
                    'product_id': product_id,
                    'confidence': float(conf),
                    'zone': zone,
                    'timestamp': datetime.now().isoformat(),
                    'source': 'cv'
                }
                
                detections.append(detection)
        
        return detections
    
    def _detect_geometric_shapes(self, frame):
        """
        Detect geometric shapes (circles, squares) using OpenCV contours
        
        Args:
            frame: OpenCV image
            
        Returns:
            List of detection dictionaries
        """
        
        detections = []
        
        # Pre-process for contour detection
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        
        # Adaptive thresholding to handle lighting variations
        thresh = cv2.adaptiveThreshold(
            blurred, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
            cv2.THRESH_BINARY_INV, 11, 2
        )
        
        # Find contours
        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        for cnt in contours:
            area = cv2.contourArea(cnt)
            # Filter by size (ignore noise and too large objects)
            if area < 1000 or area > (frame.shape[0] * frame.shape[1] * 0.8):
                continue
                
            peri = cv2.arcLength(cnt, True)
            approx = cv2.approxPolyDP(cnt, 0.04 * peri, True)
            
            # Circle detection using circularity
            # circularity = 4 * pi * Area / Perimeter^2
            circularity = (4 * np.pi * area) / (peri**2) if peri > 0 else 0
            
            x, y, w, h = cv2.boundingRect(approx)
            cx, cy = x + w // 2, y + h // 2
            
            class_name = None
            product_id = None
            
            # 1. Check for Circle (circularity > 0.75 - 0.8)
            if circularity > 0.75:
                class_name = 'circle'
                product_id = 'ProductA'
            
            # 2. Check for Square (4 vertices and aspect ratio ~1.0)
            elif len(approx) == 4:
                aspect_ratio = float(w) / h
                if 0.8 <= aspect_ratio <= 1.2:
                    class_name = 'square'
                    product_id = 'ProductB'
            
            if class_name:
                detection = {
                    'bbox': (int(x), int(y), int(x + w), int(y + h)),
                    'center': (cx, cy),
                    'class': class_name,
                    'product_id': product_id,
                    'confidence': min(1.0, circularity if class_name == 'circle' else 0.9),
                    'zone': self.get_zone(cx, cy),
                    'timestamp': datetime.now().isoformat(),
                    'source': 'cv'
                }
                detections.append(detection)
                
        return detections
    
    def map_class_to_product(self, class_name):
        """
        Map YOLO class to product ID
        
        Args:
            class_name: YOLO class (e.g., 'bottle', 'cup')
            
        Returns:
            product_id or None
        """
        
        for product_id, product_info in PRODUCTS.items():
            if product_info.get('cv_class') == class_name:
                return product_id
        
        return None
    
    def get_zone(self, x, y):
        """Determine which zone a point belongs to"""
        
        for zone_name, coords in self.zones.items():
            if (coords['x1'] <= x <= coords['x2'] and
                coords['y1'] <= y <= coords['y2']):
                return zone_name
        
        return 'unknown'
    
    def count_inventory(self, detections):
        """
        Count items by product type
        
        Args:
            detections: List of detections
            
        Returns:
            Dictionary of counts by product_id
        """
        
        counts = defaultdict(int)
        
        for detection in detections:
            product_id = detection.get('product_id')
            if product_id:
                counts[product_id] += 1
        
        return dict(counts)
    
    def annotate_frame(self, frame, detections):
        """
        Draw detections on frame
        
        Args:
            frame: OpenCV image
            detections: List of detections
            
        Returns:
            Annotated frame
        """
        
        annotated = frame.copy()
        
        # Draw zones
        if DISPLAY_CONFIG['show_zones']:
            for zone_name, coords in self.zones.items():
                cv2.rectangle(
                    annotated,
                    (coords['x1'], coords['y1']),
                    (coords['x2'], coords['y2']),
                    DISPLAY_CONFIG['zone_color'],
                    2
                )
                
                cv2.putText(
                    annotated,
                    zone_name,
                    (coords['x1'] + 10, coords['y1'] + 30),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    DISPLAY_CONFIG['zone_color'],
                    2
                )
        
        # Draw detections
        if DISPLAY_CONFIG['show_cv_boxes']:
            for detection in detections:
                x1, y1, x2, y2 = detection['bbox']
                
                # Bounding box
                cv2.rectangle(
                    annotated,
                    (x1, y1),
                    (x2, y2),
                    DISPLAY_CONFIG['cv_color'],
                    2
                )
                
                # Label
                product_id = detection.get('product_id', 'Unknown')
                conf = detection['confidence']
                label = f"CV: {product_id} {conf:.2f}"
                
                # Label background
                (w, h), _ = cv2.getTextSize(
                    label,
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    2
                )
                
                cv2.rectangle(
                    annotated,
                    (x1, y1 - h - 10),
                    (x1 + w, y1),
                    DISPLAY_CONFIG['cv_color'],
                    -1
                )
                
                # Label text
                cv2.putText(
                    annotated,
                    label,
                    (x1, y1 - 5),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    (0, 0, 0),
                    2
                )
        
        # Draw FPS
        if DISPLAY_CONFIG['fps_display']:
            cv2.putText(
                annotated,
                f"FPS: {self.fps:.1f}",
                (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (0, 255, 0),
                2
            )
            
        # Draw Zoom Level
        if self.zoom_level > 1.0:
            cv2.putText(
                annotated,
                f"Zoom: {self.zoom_level:.1f}x",
                (10, 70),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (255, 255, 0),
                2
            )
        
        return annotated
        
    def process_frame(self):
        """
        Capture and process one frame
        
        Returns:
            success, annotated_frame, detections
        """
        
        start_time = time.time()
        
        # Capture frame
        ret, frame = self.cap.read()
        
        if not ret:
            return False, None, []
            
        # --------------------------------------------
        # DIGITAL ZOOM LOGIC
        # --------------------------------------------
        if self.zoom_level > 1.0:
            h, w, _ = frame.shape
            center_x, center_y = w // 2, h // 2
            radius_x = int(w / (2 * self.zoom_level))
            radius_y = int(h / (2 * self.zoom_level))
            
            min_x, max_x = center_x - radius_x, center_x + radius_x
            min_y, max_y = center_y - radius_y, center_y + radius_y
            
            # Crop and resize back to original size
            cropped = frame[min_y:max_y, min_x:max_x]
            frame = cv2.resize(cropped, (w, h), interpolation=cv2.INTER_LINEAR)
        
        # --------------------------------------------
        # PERFORMANCE OPTIMIZATION: FRAME SKIPPING
        # --------------------------------------------
        should_detect = (self.frame_count % self.inference_frequency == 0)
        
        if should_detect:
            # 1. Inference Downscale (process at lower resolution for speed)
            inf_h, inf_w = frame.shape[:2]
            scale = self.inference_downscale_target / inf_w if inf_w > 0 else 1.0
            
            if scale < 1.0:
                small_frame = cv2.resize(frame, (0, 0), fx=scale, fy=scale)
            else:
                small_frame = frame
                scale = 1.0
                
            # 2. Detect objects (YOLO)
            results = self.detect_objects(small_frame)
            
            # 3. Process detections (YOLO)
            detections = self.process_detections(results)
            
            # 4. Rescale detections back to original resolution
            if scale < 1.0:
                for d in detections:
                    # Rescale bbox
                    x1, y1, x2, y2 = d['bbox']
                    d['bbox'] = (int(x1/scale), int(y1/scale), int(x2/scale), int(y2/scale))
                    # Rescale center
                    cx, cy = d['center']
                    d['center'] = (int(cx/scale), int(cy/scale))
            
            # 5. Supplement with Geometric Shape Detection (OpenCV)
            # We run shape detection on the full frame (it's fast)
            shape_detections = self._detect_geometric_shapes(frame)
            
            # 6. Merge detections
            for shape in shape_detections:
                is_duplicate = False
                for existing in detections:
                    dist = np.sqrt(
                        (shape['center'][0] - existing['center'][0])**2 +
                        (shape['center'][1] - existing['center'][1])**2
                    )
                    if dist < 50 and shape['product_id'] == existing['product_id']:
                        is_duplicate = True
                        break
                if not is_duplicate:
                    detections.append(shape)
            
            self.current_detections = detections
            self.inventory_count = self.count_inventory(detections)
        else:
            # Use cached detections for smoothness
            detections = self.current_detections
            
        # Annotate frame (Every frame for visual feedback)
        annotated = self.annotate_frame(frame, detections)
        
        # Calculate FPS
        frame_time = time.time() - start_time
        self.frame_times.append(frame_time)
        if self.frame_times:
            self.fps = 1.0 / np.mean(self.frame_times)
        
        self.frame_count += 1
        
        return True, annotated, detections

    def get_frame(self):
        """Get current frame without processing"""
        ret, frame = self.cap.read()
        return ret, frame
    
    def release(self):
        """Release camera"""
        if self.cap:
            self.cap.release()
        cv2.destroyAllWindows()
        print("📹 Camera released")

    def switch_camera(self, new_camera_id):
        """Switch to a different camera"""
        if new_camera_id == self.camera_id:
            return
            
        print(f"\n🔄 Switching to camera ID {new_camera_id}...")
        
        # Release current
        if self.cap:
            self.cap.release()
            
        # Initialize new
        try:
            self.cap = cv2.VideoCapture(new_camera_id, cv2.CAP_DSHOW)
            if not self.cap.isOpened():
                print(f"❌ Camera {new_camera_id} not available. Reverting to {self.camera_id}")
                self.cap = cv2.VideoCapture(self.camera_id, cv2.CAP_DSHOW)
            else:
                self.camera_id = new_camera_id
                self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
                self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
                print(f"✅ Switched to camera {self.camera_id}")
                
        except Exception as e:
            print(f"❌ Error switching camera: {e}")

# ... (rest of class) ...

# ============================================
# Test Code
# ============================================
if __name__ == "__main__":
    print("\n" + "="*60)
    print("VISION ENGINE TEST")
    print("="*60 + "\n")
    
    engine = VisionEngine()
    
    print("📹 Controls:")
    print("  'q' - Quit")
    print("  '0' - Switch to Camera 0 (PC)")
    print("  '1' - Switch to Camera 1 (External)")
    print("  'z' - Zoom In")
    print("  'Z' - Zoom Out")
    print("  'x' - Reset Zoom")
    print("\n")
    
    try:
        while True:
            success, frame, detections = engine.process_frame()
            
            if not success:
                print("⚠️ Failed to grab frame. Retrying...")
                time.sleep(1)
                continue
            
            # Display
            cv2.imshow('Vision Engine Test', frame)
            
            # Print counts
            if detections:
                counts = engine.inventory_count
                print(f"\rInventory: {counts} | FPS: {engine.fps:.1f} | Zoom: {engine.zoom_level:.1f}x", end='')
            
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('z'):
                engine.zoom_level = min(engine.max_zoom, engine.zoom_level + 0.1)
            elif key == ord('Z'):
                engine.zoom_level = max(1.0, engine.zoom_level - 0.1)
            elif key == ord('x'):
                engine.zoom_level = 1.0
            elif key == ord('0'):
                engine.switch_camera(0)
            elif key == ord('1'):
                engine.switch_camera(1)
    
    except KeyboardInterrupt:
        print("\n⏹️  Stopped")
    
    finally:
        engine.release()
        print("\n✅ Test complete\n")