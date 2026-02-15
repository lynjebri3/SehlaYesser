"""
Database Manager
SQLite database for inventory tracking and history
"""

import sqlite3
import json
from datetime import datetime
from pathlib import Path

from config import DATABASE_CONFIG, PRODUCTS, SHELVES

class DatabaseManager:
    """Manages warehouse inventory database"""
    
    def __init__(self, db_path=None):
        """Initialize database connection"""
        
        self.db_path = db_path or DATABASE_CONFIG['path']
        
        # Create directory if needed
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        
        # Connect to database
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row  # Return rows as dictionaries
        
        # Initialize tables
        self.init_tables()
        
        print(f"✅ Database connected: {self.db_path}\n")
    
    def init_tables(self):
        """Create database tables if they don't exist"""
        
        cursor = self.conn.cursor()
        
        # Products table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS products (
                product_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                qr_code TEXT,
                cv_class TEXT,
                price REAL,
                min_stock INTEGER,
                max_stock INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Inventory table (current state)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS inventory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id TEXT NOT NULL,
                shelf TEXT,
                quantity INTEGER NOT NULL,
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (product_id) REFERENCES products(product_id)
            )
        ''')
        
        # Detection log (all detections)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS detection_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id TEXT,
                detection_type TEXT,
                quantity INTEGER,
                shelf TEXT,
                confidence REAL,
                raw_data TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Inventory history (snapshots)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS inventory_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                snapshot TEXT NOT NULL,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Alerts table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                alert_type TEXT NOT NULL,
                product_id TEXT,
                shelf TEXT,
                message TEXT,
                severity TEXT,
                resolved BOOLEAN DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                resolved_at TIMESTAMP
            )
        ''')
        
        self.conn.commit()
        
        # Populate products if empty
        self._populate_products()
    
    def _populate_products(self):
        """Add products from config if not in database"""
        
        cursor = self.conn.cursor()
        
        for product_id, info in PRODUCTS.items():
            cursor.execute('SELECT product_id FROM products WHERE product_id = ?', (product_id,))
            
            if not cursor.fetchone():
                cursor.execute('''
                    INSERT INTO products (product_id, name, qr_code, cv_class, price, min_stock, max_stock)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (
                    product_id,
                    info['name'],
                    info.get('qr_code'),
                    info.get('cv_class'),
                    info.get('price'),
                    info.get('min_stock'),
                    info.get('max_stock')
                ))
        
        self.conn.commit()
    
    def log_detection(self, detection):
        """
        Log a detection event
        
        Args:
            detection: Detection dictionary
        """
        
        cursor = self.conn.cursor()
        
        cursor.execute('''
            INSERT INTO detection_log (product_id, detection_type, quantity, shelf, confidence, raw_data)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            detection.get('product_id'),
            detection.get('source', 'unknown'),
            1,  # Single detection
            detection.get('zone', 'unknown'),
            detection.get('confidence', 0.0),
            json.dumps(detection)
        ))
        
        self.conn.commit()
    
    def update_inventory(self, inventory_dict):
        """
        Update current inventory state
        
        Args:
            inventory_dict: {product_id: quantity, ...}
        """
        
        cursor = self.conn.cursor()
        
        # Clear current inventory
        cursor.execute('DELETE FROM inventory')
        
        # Insert new counts
        for product_id, quantity in inventory_dict.items():
            cursor.execute('''
                INSERT INTO inventory (product_id, quantity)
                VALUES (?, ?)
            ''', (product_id, quantity))
        
        self.conn.commit()
    
    def get_current_inventory(self):
        """
        Get current inventory
        
        Returns:
            List of inventory items
        """
        
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT i.product_id, p.name, i.quantity, i.shelf, i.last_updated
            FROM inventory i
            JOIN products p ON i.product_id = p.product_id
            ORDER BY i.product_id
        ''')
        
        return [dict(row) for row in cursor.fetchall()]
    
    def save_snapshot(self, inventory_dict):
        """
        Save inventory snapshot to history
        
        Args:
            inventory_dict: Current inventory
        """
        
        cursor = self.conn.cursor()
        
        cursor.execute('''
            INSERT INTO inventory_history (snapshot)
            VALUES (?)
        ''', (json.dumps(inventory_dict),))
        
        self.conn.commit()
    
    def get_inventory_history(self, limit=100):
        """
        Get inventory history
        
        Args:
            limit: Number of snapshots to return
            
        Returns:
            List of historical snapshots
        """
        
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT id, snapshot, timestamp
            FROM inventory_history
            ORDER BY timestamp DESC
            LIMIT ?
        ''', (limit,))
        
        history = []
        for row in cursor.fetchall():
            history.append({
                'id': row['id'],
                'inventory': json.loads(row['snapshot']),
                'timestamp': row['timestamp']
            })
        
        return history
    
    def create_alert(self, alert_type, product_id, message, severity='INFO', shelf=None):
        """
        Create an alert
        
        Args:
            alert_type: Type of alert
            product_id: Product involved
            message: Alert message
            severity: INFO, WARNING, CRITICAL
            shelf: Shelf location
        """
        
        cursor = self.conn.cursor()
        
        cursor.execute('''
            INSERT INTO alerts (alert_type, product_id, shelf, message, severity)
            VALUES (?, ?, ?, ?, ?)
        ''', (alert_type, product_id, shelf, message, severity))
        
        self.conn.commit()
    
    def get_active_alerts(self):
        """Get all unresolved alerts"""
        
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT * FROM alerts
            WHERE resolved = 0
            ORDER BY created_at DESC
        ''')
        
        return [dict(row) for row in cursor.fetchall()]
    
    def resolve_alert(self, alert_id):
        """Mark alert as resolved"""
        
        cursor = self.conn.cursor()
        cursor.execute('''
            UPDATE alerts
            SET resolved = 1, resolved_at = CURRENT_TIMESTAMP
            WHERE id = ?
        ''', (alert_id,))
        
        self.conn.commit()
    
    def get_product_info(self, product_id):
        """Get product information"""
        
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM products WHERE product_id = ?', (product_id,))
        
        row = cursor.fetchone()
        return dict(row) if row else None
    
    def get_statistics(self):
        """Get database statistics"""
        
        cursor = self.conn.cursor()
        
        stats = {}
        
        # Total detections
        cursor.execute('SELECT COUNT(*) as count FROM detection_log')
        stats['total_detections'] = cursor.fetchone()['count']
        
        # Total products
        cursor.execute('SELECT COUNT(*) as count FROM products')
        stats['total_products'] = cursor.fetchone()['count']
        
        # Total inventory
        cursor.execute('SELECT SUM(quantity) as total FROM inventory')
        result = cursor.fetchone()
        stats['total_items'] = result['total'] if result['total'] else 0
        
        # Active alerts
        cursor.execute('SELECT COUNT(*) as count FROM alerts WHERE resolved = 0')
        stats['active_alerts'] = cursor.fetchone()['count']
        
        return stats
    
    def close(self):
        """Close database connection"""
        
        if self.conn:
            self.conn.close()
            print("💾 Database closed")


# ============================================
# Test Code
# ============================================
if __name__ == "__main__":
    print("\n" + "="*60)
    print("DATABASE MANAGER TEST")
    print("="*60 + "\n")
    
    # Initialize database
    db = DatabaseManager('data/test_warehouse.db')
    
    # Test logging detection
    detection = {
        'product_id': 'ProductA',
        'source': 'qr',
        'confidence': 1.0,
        'zone': 'shelf_1'
    }
    db.log_detection(detection)
    print("✅ Logged detection")
    
    # Test updating inventory
    inventory = {
        'ProductA': 5,
        'ProductB': 3
    }
    db.update_inventory(inventory)
    print("✅ Updated inventory")
    
    # Get current inventory
    current = db.get_current_inventory()
    print("\nCurrent Inventory:")
    for item in current:
        print(f"  {item['name']}: {item['quantity']}")
    
    # Create alert
    db.create_alert('LOW_STOCK', 'ProductB', 'Stock below minimum', 'WARNING')
    print("\n✅ Created alert")
    
    # Get alerts
    alerts = db.get_active_alerts()
    print(f"\nActive Alerts: {len(alerts)}")
    for alert in alerts:
        print(f"  {alert['alert_type']}: {alert['message']}")
    
    # Get statistics
    stats = db.get_statistics()
    print("\nStatistics:")
    for key, value in stats.items():
        print(f"  {key}: {value}")
    
    # Close
    db.close()
    
    print("\n✅ Test complete\n")