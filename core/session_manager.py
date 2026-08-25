import time
import numpy as np
from typing import Dict, Any, Optional, Tuple
from config.settings_manager import SettingsManager
from core.camera import CameraStream
from core.focus_score import FocusScoreCalculator
from core.event_manager import EventManager
from detection.face_detector import FaceMeshDetector
from detection.eye_monitor import EyeMonitor
from detection.head_pose import HeadPoseEstimator
from detection.phone_detector import PhoneDetector
from detection.absence_detector import StudentAbsenceDetector
from database.database import DatabaseManager
from utils.alerts import VoiceAlertManager, draw_hud_overlay
from utils.logger import get_logger

logger = get_logger()


class SessionManager:
    """
    Orchestrates the entire AI Smart Study Monitor system:
    1. Manages study session lifecycle (Start, Pause, Resume, Stop).
    2. Runs 4 computer vision detectors every frame tick (Face, Eye EAR, Head Pose, YOLO Phone).
    3. Calculates real-time focus score and triggers/stops sound alerts.
    4. Records session details and logs into SQLite database.
    """

    STATE_STOPPED = "STOPPED"
    STATE_RUNNING = "RUNNING"
    STATE_PAUSED = "PAUSED"

    def __init__(self, settings_manager: SettingsManager, db_manager: DatabaseManager):
        self.settings_mgr = settings_manager
        self.db_mgr = db_manager

        # Initialize voice alert & sound manager
        self.voice_mgr = VoiceAlertManager(
            enabled=self.settings_mgr.get("voice_alerts_enabled", True),
            cooldown_sec=self.settings_mgr.get("voice_cooldown_sec", 4.0),
            volume=self.settings_mgr.get("voice_volume", 0.8)
        )

        # Initialize background webcam camera stream
        self.camera = CameraStream(
            camera_index=self.settings_mgr.get("camera_index", 0),
            target_fps=self.settings_mgr.get("detection_fps", 30)
        )

        # Initialize all 4 computer vision detectors
        self.face_detector = FaceMeshDetector()
        self.eye_monitor = EyeMonitor(
            ear_threshold=self.settings_mgr.get("ear_threshold", 0.24),
            drowsiness_duration_sec=self.settings_mgr.get("drowsiness_duration_sec", 3.0)
        )
        self.head_pose = HeadPoseEstimator(
            yaw_threshold=self.settings_mgr.get("head_yaw_threshold", 25.0),
            pitch_threshold=self.settings_mgr.get("head_pitch_threshold", 20.0),
            looking_away_duration_sec=self.settings_mgr.get("looking_away_duration_sec", 2.0)
        )
        self.phone_detector = PhoneDetector(
            confidence_threshold=self.settings_mgr.get("phone_confidence_threshold", 0.45),
            consecutive_frames_required=self.settings_mgr.get("phone_consecutive_frames", 4)
        )
        self.absence_detector = StudentAbsenceDetector(
            absence_duration_sec=self.settings_mgr.get("absence_duration_sec", 3.0)
        )

        # Focus score calculator and distraction event manager
        self.focus_calculator = FocusScoreCalculator(
            penalties=self.settings_mgr.get("focus_penalties"),
            recovery_rate=self.settings_mgr.get("focus_recovery_rate", 0.1)
        )
        self.event_mgr = EventManager(self.db_mgr, self.voice_mgr, settings=self.settings_mgr.settings)

        # Session state & timer variables
        self.state: str = self.STATE_STOPPED
        self.current_session_id: Optional[int] = None
        self.start_time: float = 0.0
        self.pause_start_time: float = 0.0
        self.total_paused_duration: float = 0.0
        self.last_tick_time: float = 0.0

        self.focused_time_sec: float = 0.0
        self.distraction_time_sec: float = 0.0

    def reload_settings(self):
        """Reloads user settings into all detectors and managers."""
        s = self.settings_mgr.settings
        self.voice_mgr.set_enabled(s.get("voice_alerts_enabled", True))
        self.voice_mgr.set_cooldown(s.get("voice_cooldown_sec", 4.0))
        self.voice_mgr.set_volume(s.get("voice_volume", 0.8))

        self.eye_monitor.update_settings(s.get("ear_threshold", 0.24), s.get("drowsiness_duration_sec", 3.0))
        self.head_pose.update_settings(s.get("head_yaw_threshold", 25.0), s.get("head_pitch_threshold", 20.0),
                                        s.get("looking_away_duration_sec", 2.0))
        self.phone_detector.update_settings(s.get("phone_confidence_threshold", 0.45),
                                             s.get("phone_consecutive_frames", 4))
        self.absence_detector.update_settings(s.get("absence_duration_sec", 3.0))
        self.focus_calculator.update_settings(s.get("focus_penalties"), s.get("focus_recovery_rate", 0.1))
        self.event_mgr.update_settings(s)

    def start_session(self, test_mode: bool = False, test_scenario: str = "normal") -> bool:
        """Starts a new study monitoring session."""
        if self.state == self.STATE_RUNNING:
            return True

        self.reload_settings()
        self.camera.set_test_mode(test_mode, test_scenario)

        if not self.camera.start():
            logger.error("Could not start camera for study session.")
            return False

        # Create session record in SQLite database
        now_str = time.strftime("%Y-%m-%d %H:%M:%S")
        self.current_session_id = self.db_mgr.create_session(now_str)

        self.state = self.STATE_RUNNING
        self.start_time = time.time()
        self.last_tick_time = self.start_time
        self.total_paused_duration = 0.0
        self.focused_time_sec = 0.0
        self.distraction_time_sec = 0.0

        self.focus_calculator.reset()
        self.event_mgr.start_session(self.current_session_id)

        logger.info(f"Study Session Started. Session ID: {self.current_session_id}")
        return True

    def pause_session(self):
        """Pauses active session timer and stops all alert sounds immediately."""
        if self.state == self.STATE_RUNNING:
            self.state = self.STATE_PAUSED
            self.pause_start_time = time.time()
            self.event_mgr.reset_states()
            self.voice_mgr.stop_all_alerts()
            logger.info("Session Paused and all sound alerts stopped.")

    def resume_session(self):
        """Resumes paused study session."""
        if self.state == self.STATE_PAUSED:
            paused_delta = time.time() - self.pause_start_time
            self.total_paused_duration += paused_delta
            self.state = self.STATE_RUNNING
            self.last_tick_time = time.time()
            logger.info("Session Resumed.")

    def stop_session(self) -> Optional[Dict[str, Any]]:
        """Stops active session, halts all audio alerts, saves database record, and releases camera."""
        if self.state == self.STATE_STOPPED:
            return None

        # Stop all playing alerts and reset event states immediately
        self.event_mgr.reset_states()
        self.voice_mgr.stop_all_alerts()

        end_time_str = time.strftime("%Y-%m-%d %H:%M:%S")
        total_duration = max(1.0, time.time() - self.start_time - self.total_paused_duration)

        final_score = self.focus_calculator.score
        grade = self.focus_calculator.get_performance_grade()

        # Update database with final session duration and score
        if self.current_session_id is not None:
            self.db_mgr.update_session(
                session_id=self.current_session_id,
                end_time=end_time_str,
                total_duration=total_duration,
                focused_time=self.focused_time_sec,
                distraction_time=self.distraction_time_sec,
                focus_score=final_score,
                grade=grade
            )

        session_summary = {
            "session_id": self.current_session_id,
            "start_time": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(self.start_time)),
            "end_time": end_time_str,
            "total_duration_sec": total_duration,
            "focused_time_sec": self.focused_time_sec,
            "distraction_time_sec": self.distraction_time_sec,
            "focus_score": final_score,
            "performance_grade": grade,
            "event_counts": self.event_mgr.event_counts.copy()
        }

        self.state = self.STATE_STOPPED
        self.camera.stop()
        logger.info(f"Study Session Stopped. Final Focus Score: {final_score:.1f}% ({grade})")

        return session_summary

    def process_frame(self) -> Tuple[bool, Optional[np.ndarray], Dict[str, Any]]:
        """
        Main per-frame processing pipeline.
        Executes all 4 detectors (Face, EAR, Head Pose, YOLO Phone) and draws real-time HUD overlays.
        """
        ret, frame = self.camera.read()

        elapsed_total = 0.0
        if self.state == self.STATE_RUNNING:
            elapsed_total = max(0.0, time.time() - self.start_time - self.total_paused_duration)
        elif self.state == self.STATE_PAUSED:
            elapsed_total = max(0.0, self.pause_start_time - self.start_time - self.total_paused_duration)

        telemetry = {
            "state": self.state,
            "session_time_str": self._format_seconds(elapsed_total),
            "total_duration_sec": elapsed_total,
            "face_detected": False,
            "ear": 0.0,
            "eyes_closed": False,
            "drowsy": False,
            "attention": "FOCUSED",
            "phone_detected": False,
            "is_absent": False,
            "focus_score": self.focus_calculator.score,
            "active_alert": None,
            "event_counts": self.event_mgr.event_counts.copy()
        }

        if not ret or frame is None:
            return False, None, telemetry

        if self.state != self.STATE_RUNNING:
            # Draw HUD status overlay even when session is paused or stopped
            frame = draw_hud_overlay(frame, telemetry)
            return True, frame, telemetry

        now = time.time()
        delta_time = now - self.last_tick_time
        self.last_tick_time = now

        # Step 1: Face Landmark Detection (MediaPipe / Haar Cascade fallback)
        face_detected, landmarks_3d, landmarks_pixel = self.face_detector.process(frame)
        telemetry["face_detected"] = face_detected

        # Step 2: Student Absence / Covered Face Detection
        absence_res = self.absence_detector.process(face_detected)
        telemetry["is_absent"] = absence_res.get("is_absent", False)

        # Step 3: Eye Aspect Ratio (EAR) & Drowsiness Monitoring
        eye_res = self.eye_monitor.process(landmarks_pixel)
        telemetry["ear"] = eye_res.get("ear", 0.0)
        telemetry["eyes_closed"] = eye_res.get("eyes_closed", False)
        telemetry["drowsy"] = eye_res.get("drowsy", False)

        # Step 4: Head Pose & Reading Posture Estimation
        pose_res = self.head_pose.process(landmarks_pixel, frame.shape)
        telemetry["attention"] = pose_res.get("direction", "FOCUSED")

        # Step 5: Mobile Phone Detection (YOLOv8)
        phone_res = self.phone_detector.process(frame)
        telemetry["phone_detected"] = phone_res.get("phone_detected", False)

        # Step 6: Event Management & Alert Evaluation
        event_res = self.event_mgr.process_telemetry(eye_res, pose_res, phone_res, absence_res, self.focus_calculator)
        telemetry["active_alert"] = event_res.get("active_alert")
        telemetry["event_counts"] = event_res.get("event_counts", {})

        # Step 7: Focus Score Calculation & Time Accumulation
        active_states = event_res.get("active_states", {})
        is_distracted = any(active_states.values())

        if is_distracted:
            self.distraction_time_sec += delta_time
        else:
            self.focused_time_sec += delta_time

        telemetry["focus_score"] = self.focus_calculator.tick(delta_time, active_states)

        # Step 8: Draw HUD Overlays on output frame
        annotated_frame = draw_hud_overlay(frame, telemetry)

        return True, annotated_frame, telemetry

    def _format_seconds(self, seconds: float) -> str:
        """Formats seconds into HH:MM:SS string."""
        secs = int(seconds)
        hours = secs // 3600
        minutes = (secs % 3600) // 60
        remainder_secs = secs % 60
        return f"{hours:02d}:{minutes:02d}:{remainder_secs:02d}"
