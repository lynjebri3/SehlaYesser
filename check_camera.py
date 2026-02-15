import cv2

def check_camera_capabilities(camera_id=1):
    print(f"Checking capabilities for Camera {camera_id}...")
    cap = cv2.VideoCapture(camera_id, cv2.CAP_DSHOW)
    
    if not cap.isOpened():
        print(f"❌ Could not open camera {camera_id}")
        return

    # Check common resolutions
    resolutions = [
        (1920, 1080), (1280, 720), (640, 480), (320, 240)
    ]
    
    print("\nSupported Resolutions:")
    for width, height in resolutions:
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        actual_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        actual_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        
        if actual_w == width and actual_h == height:
            print(f"  ✅ {width}x{height}")
        else:
            print(f"  ❌ {width}x{height} (Got {actual_w}x{actual_h})")

    # Check Properties
    print("\nCamera Properties:")
    
    # Zoom
    zoom = cap.get(cv2.CAP_PROP_ZOOM)
    print(f"  Zoom Level: {zoom} (Supported if != -1)")
    
    # Focus
    focus = cap.get(cv2.CAP_PROP_FOCUS)
    print(f"  Focus: {focus}")
    
    cap.release()

if __name__ == "__main__":
    check_camera_capabilities(1) # Check external camera
    print("\nDone.")
