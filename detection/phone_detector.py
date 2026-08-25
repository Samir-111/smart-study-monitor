import os
import cv2
import numpy as np
from typing import Dict, Any, List, Tuple
from utils.logger import get_logger

logger = get_logger()

# Check if ultralytics YOLO library is installed
try:
    from ultralytics import YOLO
    YOLO_AVAILABLE = True
except Exception as e:
    YOLO_AVAILABLE = False
    logger.error(f"Ultralytics YOLO import error: {e}")

MODEL_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "models")
MODEL_PATH = os.path.join(MODEL_DIR, "yolov8n.pt")


class PhoneDetector:
    """
    Detects mobile phone usage in real-time using YOLOv8 object detection model.
    - Filters detections specifically for COCO class ID 67 ('cell phone').
    - Debounces detection across 4 consecutive frames to prevent accidental false alarms.
    """

    # COCO dataset class ID 67 corresponds to 'cell phone'
    COCO_CELL_PHONE_CLASS_ID = 67

    def __init__(self, confidence_threshold: float = 0.45, consecutive_frames_required: int = 4,
                 model_path: str = MODEL_PATH):
        self.confidence_threshold = confidence_threshold
        self.consecutive_frames_required = consecutive_frames_required
        self.model = None
        self.consecutive_count: int = 0
        self.phone_detected_confirmed: bool = False

        if YOLO_AVAILABLE:
            try:
                os.makedirs(MODEL_DIR, exist_ok=True)
                # Load lightweight YOLOv8 nano model file
                target_path = model_path if os.path.exists(model_path) else "yolov8n.pt"
                logger.info(f"Loading YOLO model from: {target_path}")
                self.model = YOLO(target_path)
                logger.info("YOLO Phone Detector loaded successfully.")
            except Exception as e:
                logger.error(f"Failed to load YOLO model: {e}")

    def update_settings(self, confidence_threshold: float, consecutive_frames_required: int):
        """Updates confidence threshold and frame confirmation count."""
        self.confidence_threshold = confidence_threshold
        self.consecutive_frames_required = consecutive_frames_required

    def process(self, frame: np.ndarray) -> Dict[str, Any]:
        """
        Runs YOLOv8 model inference on camera frame to detect mobile phones.
        """
        if self.model is None or frame is None:
            return {
                "phone_detected": False,
                "confidence": 0.0,
                "boxes": [],
                "alert": None
            }

        phone_in_frame = False
        max_conf = 0.0
        boxes_out: List[Tuple[int, int, int, int, float]] = []

        try:
            # Step 1: Run YOLO model inference on input image frame
            results = self.model.predict(source=frame, verbose=False, conf=self.confidence_threshold)

            # Step 2: Parse bounding box outputs for cell phone class (ID 67)
            for result in results:
                if result.boxes is not None:
                    for box in result.boxes:
                        cls_id = int(box.cls[0].item())
                        conf = float(box.conf[0].item())

                        if cls_id == self.COCO_CELL_PHONE_CLASS_ID:
                            phone_in_frame = True
                            if conf > max_conf:
                                max_conf = conf
                            x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
                            boxes_out.append((x1, y1, x2, y2, conf))

        except Exception as e:
            logger.error(f"Error during YOLO phone detection: {e}")

        # Step 3: Require phone detection across 4 consecutive frames before confirming alert
        alert = None
        if phone_in_frame:
            self.consecutive_count += 1
            if self.consecutive_count >= self.consecutive_frames_required:
                self.phone_detected_confirmed = True
                alert = "PUT THE PHONE AWAY!"
        else:
            self.consecutive_count = 0
            self.phone_detected_confirmed = False

        # Step 4: Draw bounding box on frame for visual indication
        annotated_frame = frame
        if boxes_out:
            for (x1, y1, x2, y2, conf) in boxes_out:
                cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), (0, 0, 255), 2)
                label = f"PHONE {int(conf * 100)}%"
                cv2.putText(annotated_frame, label, (x1, max(y1 - 10, 15)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)

        return {
            "phone_detected": self.phone_detected_confirmed,
            "confidence": max_conf,
            "boxes": boxes_out,
            "alert": alert
        }
