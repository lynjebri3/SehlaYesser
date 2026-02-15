"""
Inventory Fusion System
Combines detections from QR, CV, and RFID for accurate inventory
"""

from collections import defaultdict
from datetime import datetime
import numpy as np

from config import FUSION_CONFIG, PRODUCTS, SHELVES

class InventoryFusion:
    """Fuses multiple detection sources for accurate inventory"""
    
    def __init__(self):
        """Initialize fusion system"""
        
        print("🔗 Initializing Inventory Fusion...")
        
        self.mode = FUSION_CONFIG['mode']
        self.weights = FUSION_CONFIG['weights']
        self.min_confidence = FUSION_CONFIG['min_confidence']
        
        # Storage
        self.fused_inventory = defaultdict(lambda: defaultdict(int))
        self.detection_history = []
        
        print(f"✅ Fusion mode: {self.mode}\n")
    
    def fuse_detections(self, qr_detections=None, cv_detections=None):
        """
        Fuse detections from multiple sources
        
        Args:
            qr_detections: List of QR detections
            cv_detections: List of CV detections
            
        Returns:
            Fused inventory dictionary
        """
        
        # Initialize counts
        qr_counts = self._count_by_source(qr_detections, 'qr')
        cv_counts = self._count_by_source(cv_detections, 'cv')
        
        # Fuse based on mode
        if self.mode == 'qr_priority':
            fused = self._qr_priority_fusion(qr_counts, cv_counts)
        
        elif self.mode == 'cv_priority':
            fused = self._cv_priority_fusion(qr_counts, cv_counts)
        
        elif self.mode == 'weighted':
            fused = self._weighted_fusion(qr_counts, cv_counts)
        
        else:
            # Default: use all available
            fused = self._simple_fusion(qr_counts, cv_counts)
        
        self.fused_inventory = fused
        
        # Store in history
        self.detection_history.append({
            'timestamp': datetime.now().isoformat(),
            'qr_counts': qr_counts,
            'cv_counts': cv_counts,
            'fused': fused
        })
        
        return fused
    
    def _count_by_source(self, detections, source):
        """Count detections by product from one source"""
        
        counts = defaultdict(int)
        
        if detections:
            for detection in detections:
                product_id = detection.get('product_id')
                if product_id:
                    counts[product_id] += 1
        
        return dict(counts)
    
    def _qr_priority_fusion(self, qr_counts, cv_counts):
        """
        QR Priority: Trust QR codes first, use CV for counting
        
        Logic:
        - QR identifies WHAT items are (type)
        - CV counts HOW MANY items (quantity)
        """
        
        fused = defaultdict(int)
        
        # QR codes give us product types
        identified_products = set(qr_counts.keys())
        
        if identified_products:
            # We know what products are present from QR
            # Use CV to get total count
            total_cv_count = sum(cv_counts.values())
            
            # Distribute count among identified products
            for product_id in identified_products:
                qr_count = qr_counts.get(product_id, 0)
                fused[product_id] = qr_count
        else:
            # No QR detections, fall back to CV
            fused = cv_counts.copy()
        
        return dict(fused)
    
    def _cv_priority_fusion(self, qr_counts, cv_counts):
        """
        CV Priority: Trust computer vision counting
        
        Logic:
        - CV determines total count
        - QR helps identify what those items are
        """
        
        fused = cv_counts.copy()
        
        # Add items detected by QR but missed by CV
        for product_id, count in qr_counts.items():
            if product_id not in fused:
                fused[product_id] = count
        
        return dict(fused)
    
    def _weighted_fusion(self, qr_counts, cv_counts):
        """
        Weighted fusion: Combine sources with confidence weights
        
        Logic:
        - Each source has a weight (reliability)
        - Final count is weighted average
        """
        
        fused = defaultdict(float)
        
        # Get all products mentioned by any source
        all_products = set()
        all_products.update(qr_counts.keys())
        all_products.update(cv_counts.keys())
        
        # Calculate weighted average for each product
        for product_id in all_products:
            qr_count = qr_counts.get(product_id, 0)
            cv_count = cv_counts.get(product_id, 0)
            
            # Weighted sum
            weighted_sum = (
                qr_count * self.weights['qr'] +
                cv_count * self.weights['cv']
            )
            
            # Normalize by total weight used
            total_weight = 0
            if qr_count > 0:
                total_weight += self.weights['qr']
            if cv_count > 0:
                total_weight += self.weights['cv']
            
            if total_weight > 0:
                fused[product_id] = round(weighted_sum / total_weight)
        
        return dict(fused)
    
    def _simple_fusion(self, qr_counts, cv_counts):
        """
        Simple fusion: Take maximum count from any source
        """
        
        fused = defaultdict(int)
        
        # Collect all products
        all_products = set()
        all_products.update(qr_counts.keys())
        all_products.update(cv_counts.keys())
        
        # Take max count
        for product_id in all_products:
            fused[product_id] = max(
                qr_counts.get(product_id, 0),
                cv_counts.get(product_id, 0)
            )
        
        return dict(fused)
    
    def check_mismatches(self, qr_detections, cv_detections):
        """
        Check for mismatches between QR and CV
        
        Returns:
            List of mismatch alerts
        """
        
        alerts = []
        
        if not qr_detections or not cv_detections:
            return alerts
        
        # Build product -> location mapping from QR
        qr_locations = {}
        for qr in qr_detections:
            product_id = qr['product_id']
            center = qr.get('center', (0, 0))
            qr_locations[center] = product_id
        
        # Check if CV detections at same location match
        for cv in cv_detections:
            cv_product = cv.get('product_id')
            cv_center = cv.get('center', (0, 0))
            
            # Find nearest QR code
            min_dist = float('inf')
            nearest_qr_product = None
            
            for qr_center, qr_product in qr_locations.items():
                dist = np.sqrt(
                    (cv_center[0] - qr_center[0])**2 +
                    (cv_center[1] - qr_center[1])**2
                )
                
                if dist < min_dist:
                    min_dist = dist
                    nearest_qr_product = qr_product
            
            # If close enough and products don't match
            if min_dist < 100 and nearest_qr_product != cv_product:
                alerts.append({
                    'type': 'MISMATCH',
                    'location': cv_center,
                    'qr_product': nearest_qr_product,
                    'cv_product': cv_product,
                    'message': f"QR says {nearest_qr_product} but CV detects {cv_product}"
                })
        
        return alerts
    
    def get_confidence_score(self, product_id):
        """
        Calculate confidence score for a product's inventory count
        
        Returns:
            Confidence score (0-1)
        """
        
        if not self.detection_history:
            return 0.0
        
        latest = self.detection_history[-1]
        
        # Check how many sources detected this product
        sources_count = 0
        
        if product_id in latest['qr_counts']:
            sources_count += 1
        if product_id in latest['cv_counts']:
            sources_count += 1
        
        # More sources = higher confidence
        confidence = sources_count / 2.0
        
        return confidence


# ============================================
# Test Code
# ============================================
if __name__ == "__main__":
    print("\n" + "="*60)
    print("INVENTORY FUSION TEST")
    print("="*60 + "\n")
    
    fusion = InventoryFusion()
    
    # Simulate detections
    qr_detections = [
        {'product_id': 'ProductA', 'center': (100, 100)},
        {'product_id': 'ProductA', 'center': (200, 100)},
        {'product_id': 'ProductB', 'center': (300, 100)},
    ]
    
    cv_detections = [
        {'product_id': 'ProductA', 'center': (105, 105)},
        {'product_id': 'ProductA', 'center': (205, 105)},
        {'product_id': 'ProductB', 'center': (305, 105)},
        {'product_id': 'ProductC', 'center': (400, 100)},  # CV sees extra item
    ]
    
    rfid_detections = [
        {'product_id': 'ProductA'},
        {'product_id': 'ProductB'},
    ]
    
    # Fuse
    print("QR Counts:", fusion._count_by_source(qr_detections, 'qr'))
    print("CV Counts:", fusion._count_by_source(cv_detections, 'cv'))
    print("RFID Counts:", fusion._count_by_source(rfid_detections, 'rfid'))
    print()
    
    fused = fusion.fuse_detections(qr_detections, cv_detections)
    
    print("="*60)
    print("FUSED INVENTORY:")
    for product_id, count in fused.items():
        confidence = fusion.get_confidence_score(product_id)
        print(f"  {product_id}: {count} (confidence: {confidence:.2f})")
    print("="*60)
    
    # Check mismatches
    mismatches = fusion.check_mismatches(qr_detections, cv_detections)
    
    if mismatches:
        print("\n⚠️  MISMATCHES DETECTED:")
        for mismatch in mismatches:
            print(f"  {mismatch['message']}")
    
    print("\n✅ Test complete\n")