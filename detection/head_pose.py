import cv2
import numpy as np
import time
from typing import Tuple, Dict, Any, List


class HeadPoseEstimator:
    """
    Estimates student 3D head pose (Yaw, Pitch, Roll angles) using Perspective-n-Point (solvePnP).
    - Detects when student turns head left, right, or up away from study materials.
    - Classifies downward pitch (0° to 35°) as valid 'READING / FOCUSED' posture so students reading books/paper are not falsely alerted!
    """

    # 3D generic facial landmark model coordinates in millimeters (Nose, Chin, Eyes, Mouth corners)
    MODEL_POINTS = np.array([
        (0.0, 0.0, 0.0),          # Nose tip (Landmark 1)
        (0.0, -330.0, -65.0),     # Chin (Landmark 152)
        (-225.0, 170.0, -135.0),  # Left Eye Outer Corner (Landmark 33)
        (225.0, 170.0, -135.0),   # Right Eye Outer Corner (Landmark 263)
        (-150.0, -150.0, -125.0), # Left Mouth Corner (Landmark 61)
        (150.0, -150.0, -125.0)   # Right Mouth Corner (Landmark 291)
    ], dtype=np.float64)

    LANDMARK_INDICES = [1, 152, 33, 263, 61, 291]

    def __init__(self, yaw_threshold: float = 20.0, pitch_threshold: float = 15.0,
                 looking_away_duration_sec: float = 1.5):
        self.yaw_threshold = yaw_threshold
        self.pitch_threshold = pitch_threshold
        self.looking_away_duration_sec = looking_away_duration_sec

        self.looking_away_start_time: float = 0.0
        self.is_looking_away: bool = False
        self.looking_away_triggered: bool = False

    def update_settings(self, yaw_threshold: float, pitch_threshold: float, looking_away_duration_sec: float):
        """Updates head turn angle thresholds and alert trigger time."""
        self.yaw_threshold = yaw_threshold
        self.pitch_threshold = pitch_threshold
        self.looking_away_duration_sec = looking_away_duration_sec

    def process(self, landmarks_pixel: List[Tuple[int, int]], frame_shape: Tuple[int, int, int]) -> Dict[str, Any]:
        """
        Estimates 3D head pose angles (Yaw, Pitch, Roll) and determines student focus direction.
        """
        h, w, _ = frame_shape
        if not landmarks_pixel or len(landmarks_pixel) < 292:
            self._reset_state()
            return {
                "pitch": 0.0, "yaw": 0.0, "roll": 0.0,
                "direction": "UNKNOWN",
                "looking_away": False,
                "duration": 0.0,
                "alert": None
            }

        # Step 1: Extract 2D image coordinates for 6 key face landmarks
        image_points = np.array([
            landmarks_pixel[idx] for idx in self.LANDMARK_INDICES
        ], dtype=np.float64)

        # Step 2: Approximate camera intrinsic matrix (focal length & principal point center)
        focal_length = w
        center = (w / 2.0, h / 2.0)
        camera_matrix = np.array([
            [focal_length, 0, center[0]],
            [0, focal_length, center[1]],
            [0, 0, 1]
        ], dtype=np.float64)

        dist_coeffs = np.zeros((4, 1))

        # Step 3: Execute OpenCV solvePnP to find rotation vector (rvec) and translation vector (tvec)
        success, rvec, tvec = cv2.solvePnP(
            self.MODEL_POINTS, image_points, camera_matrix, dist_coeffs, flags=cv2.SOLVEPNP_ITERATIVE
        )

        if not success:
            self._reset_state()
            return {
                "pitch": 0.0, "yaw": 0.0, "roll": 0.0,
                "direction": "FOCUSED",
                "looking_away": False,
                "duration": 0.0,
                "alert": None
            }

        # Step 4: Decompose 3D rotation matrix into Euler Angles (Pitch, Yaw, Roll)
        rmat, _ = cv2.Rodrigues(rvec)
        proj_matrix = np.hstack((rmat, tvec))
        _, _, _, _, _, _, euler_angles = cv2.decomposeProjectionMatrix(proj_matrix)

        pitch = float(euler_angles[0][0])
        yaw = float(euler_angles[1][0])
        roll = float(euler_angles[2][0])

        # Normalize angles to range [-180, 180]
        yaw = (yaw + 180) % 360 - 180
        pitch = (pitch + 180) % 360 - 180

        # Step 5: Classify student attention posture
        # Moderate downward pitch (0° to 35°) while centered is valid READING / FOCUSED posture
        if yaw > self.yaw_threshold:
            direction = "LOOKING RIGHT"
        elif yaw < -self.yaw_threshold:
            direction = "LOOKING LEFT"
        elif pitch < -20.0:
            direction = "LOOKING UP"
        elif pitch > 45.0:
            direction = "EXTREME SLUMP"
        elif 0.0 <= pitch <= 35.0:
            direction = "READING / FOCUSED"
        else:
            direction = "FOCUSED"

        now = time.time()
        is_distracted = (direction in ["LOOKING RIGHT", "LOOKING LEFT", "LOOKING UP", "EXTREME SLUMP"])

        duration = 0.0
        alert = None

        # Step 6: Track continuous looking away duration
        if is_distracted:
            if not self.is_looking_away:
                self.is_looking_away = True
                self.looking_away_start_time = now
            else:
                duration = now - self.looking_away_start_time
                if duration >= self.looking_away_duration_sec:
                    self.looking_away_triggered = True
                    alert = "FOCUS ON YOUR STUDY!"
        else:
            self._reset_state()

        return {
            "pitch": pitch,
            "yaw": yaw,
            "roll": roll,
            "direction": direction,
            "looking_away": self.looking_away_triggered,
            "duration": duration,
            "alert": alert
        }

    def _reset_state(self):
        """Resets timer when student looks back at study area."""
        self.is_looking_away = False
        self.looking_away_start_time = 0.0
        self.looking_away_triggered = False
