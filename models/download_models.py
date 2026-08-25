import os
import sys
import shutil

# Ensure project root is in python path
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from utils.logger import get_logger

logger = get_logger()


def download_or_verify_yolo_model():
    """Downloads or verifies local YOLOv8 model for phone detection."""
    models_dir = os.path.dirname(__file__)
    target_path = os.path.join(models_dir, "yolov8n.pt")

    print("========================================")
    print("  AI SMART STUDY MONITOR - MODEL SETUP  ")
    print("========================================")

    if os.path.exists(target_path):
        print(f"[OK] YOLO model already exists at: {target_path}")
        return True

    print("Downloading lightweight YOLOv8 model (yolov8n.pt)...")
    try:
        from ultralytics import YOLO
        model = YOLO("yolov8n.pt")
        # If downloaded in root directory, move to models/yolov8n.pt
        root_pt = os.path.join(os.path.dirname(models_dir), "yolov8n.pt")
        if os.path.exists(root_pt) and root_pt != target_path:
            shutil.move(root_pt, target_path)
            print(f"[SUCCESS] Moved downloaded model to: {target_path}")
        else:
            print(f"[SUCCESS] Model initialized successfully.")
        return True
    except Exception as e:
        print(f"[ERROR] Failed to download YOLO model: {e}")
        print("Note: The application can still run using Test Mode or auto-downloading when connected.")
        return False


if __name__ == "__main__":
    download_or_verify_yolo_model()
