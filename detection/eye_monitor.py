import time
import numpy as np
from typing import Tuple, Dict, Any, List


def calculate_ear(eye_landmarks: List[Tuple[int, int]]) -> float:
    """
    Calculates Eye Aspect Ratio (EAR) using Euclidean distance formula.
    EAR formula:
        EAR = (||p2 - p6|| + ||p3 - p5||) / (2 * ||p1 - p4||)
    - High EAR (e.g., 0.28+) = Eyes are open.
    - Low EAR (e.g., <0.22) = Eyes are closed.
    """
    if len(eye_landmarks) < 6:
        return 0.0

    p1, p2, p3, p4, p5, p6 = [np.array(p, dtype=float) for p in eye_landmarks]

    # Calculate vertical distances between eye lid landmarks
    v1 = np.linalg.norm(p2 - p6)
    v2 = np.linalg.norm(p3 - p5)

    # Calculate horizontal distance between eye corners
    h = np.linalg.norm(p1 - p4)

    if h < 1e-6:
        return 0.0

    ear = (v1 + v2) / (2.0 * h)
    return float(ear)


class EyeMonitor:
    """
    Monitors student eye aspect ratio (EAR) and detects drowsiness.
    - If eyes stay closed (EAR < threshold) for more than 3.0 seconds, drowsiness is flagged.
    - Uses moving average smoothing over 5 frames to prevent flicker.
    """

    # MediaPipe 468-Face Mesh landmark indices for left and right eyes
    LEFT_EYE_INDICES = [362, 385, 387, 263, 373, 380]
    RIGHT_EYE_INDICES = [33, 160, 158, 133, 153, 144]

    def __init__(self, ear_threshold: float = 0.24, drowsiness_duration_sec: float = 3.0):
        self.ear_threshold = ear_threshold
        self.drowsiness_duration_sec = drowsiness_duration_sec

        self.closed_start_time: float = 0.0
        self.is_eyes_closed: bool = False
        self.drowsy_triggered: bool = False

        self.ear_history: List[float] = []
        self.history_size: int = 5

    def update_settings(self, ear_threshold: float, drowsiness_duration_sec: float):
        """Updates EAR threshold and drowsiness alert trigger time."""
        self.ear_threshold = ear_threshold
        self.drowsiness_duration_sec = drowsiness_duration_sec

    def process(self, landmarks_pixel: List[Tuple[int, int]]) -> Dict[str, Any]:
        """
        Extracts eye landmarks, computes average EAR, and checks if eyes are closed.
        """
        if not landmarks_pixel or len(landmarks_pixel) < 468:
            self._reset_state()
            return {
                "ear": 0.0,
                "eyes_closed": False,
                "drowsy": False,
                "closed_duration": 0.0,
                "alert": None
            }

        # Step 1: Get (x, y) coordinates for left and right eye landmarks
        left_eye_pts = [landmarks_pixel[idx] for idx in self.LEFT_EYE_INDICES]
        right_eye_pts = [landmarks_pixel[idx] for idx in self.RIGHT_EYE_INDICES]

        # Step 2: Compute EAR for both eyes
        left_ear = calculate_ear(left_eye_pts)
        right_ear = calculate_ear(right_eye_pts)
        avg_ear = (left_ear + right_ear) / 2.0

        # Step 3: Moving average smoothing across 5 frames
        self.ear_history.append(avg_ear)
        if len(self.ear_history) > self.history_size:
            self.ear_history.pop(0)

        smoothed_ear = float(np.mean(self.ear_history))

        # Step 4: Compare smoothed EAR against threshold
        now = time.time()
        eyes_closed_now = smoothed_ear < self.ear_threshold

        closed_duration = 0.0
        drowsy_alert = None

        if eyes_closed_now:
            if not self.is_eyes_closed:
                self.is_eyes_closed = True
                self.closed_start_time = now
            else:
                closed_duration = now - self.closed_start_time
                if closed_duration >= self.drowsiness_duration_sec:
                    self.drowsy_triggered = True
                    drowsy_alert = "WAKE UP / STAY ALERT!"
        else:
            # Eyes are open, reset timer
            self._reset_state()

        return {
            "ear": smoothed_ear,
            "eyes_closed": eyes_closed_now,
            "drowsy": self.drowsy_triggered,
            "closed_duration": closed_duration,
            "alert": drowsy_alert,
            "left_eye_pts": left_eye_pts,
            "right_eye_pts": right_eye_pts
        }

    def _reset_state(self):
        """Resets eye closure timer when eyes reopen."""
        self.is_eyes_closed = False
        self.closed_start_time = 0.0
        self.drowsy_triggered = False
