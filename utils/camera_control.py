"""
Local Simulation Utilities
Replaces Raspberry Pi logic for USB-only environments
"""

from config import SHELF_POSITIONS

def move_camera_to_shelf(shelf_id):
    """
    Simulates camera movement to the given shelf_id.
    This is now a local-only mock to support USB camera environments.
    """
    if shelf_id not in SHELF_POSITIONS:
        print(f"⚠️ Unknown shelf ID: {shelf_id}")
        return False
        
    print(f"🏗️ Simulating movement to: {shelf_id}")
    return True

if __name__ == "__main__":
    move_camera_to_shelf("shelf_1")
