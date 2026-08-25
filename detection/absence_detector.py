import time
from typing import Dict, Any


class StudentAbsenceDetector:
    """
    Monitors whether the student is sitting at their desk.
    - If no face is detected (student left desk or covered face) for more than 3.5 seconds, absence alert is triggered.
    - Prevents false alarms from short head turns or temporary occlusions.
    """

    def __init__(self, absence_duration_sec: float = 3.5):
        self.absence_duration_sec = absence_duration_sec
        self.absence_start_time: float = 0.0
        self.is_absent: bool = False
        self.absence_alert_triggered: bool = False

    def update_settings(self, absence_duration_sec: float):
        """Updates absence alert trigger duration threshold."""
        self.absence_duration_sec = absence_duration_sec

    def process(self, face_detected: bool) -> Dict[str, Any]:
        """
        Tracks absence start time and returns absence alert state.
        """
        now = time.time()
        duration = 0.0
        alert = None

        if not face_detected:
            if not self.is_absent:
                self.is_absent = True
                self.absence_start_time = now
            else:
                duration = now - self.absence_start_time
                if duration >= self.absence_duration_sec:
                    self.absence_alert_triggered = True
                    alert = "PLEASE RETURN TO YOUR STUDY"
        else:
            # Face detected, reset absence state
            self._reset_state()

        return {
            "face_detected": face_detected,
            "is_absent": self.is_absent,
            "duration": duration,
            "alert": alert
        }

    def _reset_state(self):
        """Resets absence timer when student returns to study desk."""
        self.is_absent = False
        self.absence_start_time = 0.0
        self.absence_alert_triggered = False
