import cv2
import threading
import time
import numpy as np
from typing import Optional, Tuple
from utils.logger import get_logger

logger = get_logger()


class CameraStream:
    """
    Manages the webcam video feed in a separate background thread.
    - Prevents the main GUI window from freezing or stuttering.
    - Supports synthetic 'Test Mode' for testing detectors without a real webcam.
    """

    def __init__(self, camera_index: int = 0, target_fps: int = 30):
        self.camera_index = camera_index
        self.target_fps = target_fps
        self.frame_delay = 1.0 / max(target_fps, 1)

        self.cap: Optional[cv2.VideoCapture] = None
        self.current_frame: Optional[np.ndarray] = None
        self.is_running: bool = False
        self.thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()

        # Synthetic Test Mode variables
        self.test_mode: bool = False
        self.test_scenario: str = "normal"  # Scenarios: "normal", "phone", "drowsy", "looking_away", "absent"

    def start(self) -> bool:
        """
        Opens webcam hardware and starts the background frame capture thread.
        """
        if self.is_running:
            return True

        if not self.test_mode:
            logger.info(f"Opening webcam at index {self.camera_index}...")
            # Try DirectShow backend on Windows first for fast startup
            self.cap = cv2.VideoCapture(self.camera_index, cv2.CAP_DSHOW if cv2.os.name == 'nt' else cv2.CAP_ANY)
            if not self.cap.isOpened():
                # Fallback backend if DirectShow is unavailable
                self.cap = cv2.VideoCapture(self.camera_index)

            if not self.cap.isOpened():
                logger.error(f"Failed to open camera at index {self.camera_index}.")
                self.cap = None
                return False

            # Set standard 640x480 resolution for smooth real-time AI processing
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

        self.is_running = True
        self.thread = threading.Thread(target=self._capture_loop, daemon=True)
        self.thread.start()
        logger.info("Camera stream thread started successfully.")
        return True

    def set_test_mode(self, enabled: bool, scenario: str = "normal"):
        """
        Enables or disables synthetic test mode to simulate student actions.
        """
        self.test_mode = enabled
        self.test_scenario = scenario
        logger.info(f"Camera Stream Test Mode set to: {enabled} (Scenario: {scenario})")

    def _capture_loop(self):
        """
        Background loop running continuously to fetch new camera frames.
        """
        while self.is_running:
            start_time = time.time()

            if self.test_mode:
                # Generate synthetic test frame
                frame = self._generate_test_frame()
            else:
                if self.cap is not None and self.cap.isOpened():
                    ret, frame = self.cap.read()
                    if not ret or frame is None:
                        logger.warning("Blank frame received from camera.")
                        frame = self._generate_error_frame("Camera Frame Read Failed")
                else:
                    frame = self._generate_error_frame("Webcam Not Connected")

            # Safely save latest frame using thread lock
            with self._lock:
                self.current_frame = frame

            # Control frame rate (30 FPS)
            elapsed = time.time() - start_time
            sleep_time = self.frame_delay - elapsed
            if sleep_time > 0:
                time.sleep(sleep_time)

    def read(self) -> Tuple[bool, Optional[np.ndarray]]:
        """
        Returns a copy of the latest captured frame safely.
        """
        with self._lock:
            if self.current_frame is not None:
                return True, self.current_frame.copy()
            return False, None

    def stop(self):
        """
        Stops background thread and safely closes webcam hardware.
        """
        self.is_running = False
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=1.0)

        if self.cap is not None:
            self.cap.release()
            self.cap = None

        cv2.destroyAllWindows()
        logger.info("Camera stream stopped and hardware resources released.")

    def _generate_error_frame(self, message: str) -> np.ndarray:
        """
        Creates a simple visual placeholder frame when camera error occurs.
        """
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        cv2.putText(frame, "WEBCAM ERROR", (200, 220),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
        cv2.putText(frame, message, (160, 260),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)
        cv2.putText(frame, "Check camera settings or use Test Mode", (130, 300),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (150, 150, 150), 1)
        return frame

    def _generate_test_frame(self) -> np.ndarray:
        """
        Creates synthetic drawing frames for testing student behavior without a real webcam.
        """
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        # Background fill
        cv2.rectangle(frame, (0, 0), (640, 480), (241, 245, 249), -1)

        cv2.putText(frame, f"TEST MODE: {self.test_scenario.upper()}", (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (37, 99, 235), 2)

        # Draw face unless scenario is "absent"
        if self.test_scenario != "absent":
            # Head shape
            cv2.circle(frame, (320, 240), 100, (200, 200, 200), -1)

            # Eye representation based on scenario
            if self.test_scenario == "drowsy":
                # Closed eye horizontal lines
                cv2.line(frame, (280, 220), (300, 220), (50, 50, 50), 4)
                cv2.line(frame, (340, 220), (360, 220), (50, 50, 50), 4)
            else:
                # Open eyes circles
                cv2.circle(frame, (290, 220), 12, (255, 255, 255), -1)
                cv2.circle(frame, (350, 220), 12, (255, 255, 255), -1)
                cv2.circle(frame, (290, 220), 5, (0, 0, 0), -1)
                cv2.circle(frame, (350, 220), 5, (0, 0, 0), -1)

            # Mouth curve
            cv2.ellipse(frame, (320, 280), (30, 15), 0, 0, 180, (50, 50, 50), 3)

            # Draw mobile phone shape if scenario is "phone"
            if self.test_scenario == "phone":
                cv2.rectangle(frame, (420, 240), (480, 340), (220, 38, 38), -1)
                cv2.rectangle(frame, (430, 250), (470, 320), (255, 255, 255), -1)
                cv2.putText(frame, "PHONE", (425, 230),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (220, 38, 38), 2)

        return frame
