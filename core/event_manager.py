import time
from typing import Dict, Any, Optional
from utils.alerts import VoiceAlertManager
from database.database import DatabaseManager
from utils.logger import get_logger

logger = get_logger()


class EventManager:
    """
    Manages student behavioral distraction events.
    - Evaluates real-time telemetry from detectors (phone, drowsiness, looking away, absence).
    - Logs distraction events into SQLite database with timestamp and duration.
    - Triggers custom sound effects / voice alerts when distraction events occur.
    - Stops audio instantly when student returns to study focus.
    """

    def __init__(self, db_manager: DatabaseManager, voice_manager: VoiceAlertManager, settings: dict = None):
        self.db = db_manager
        self.voice = voice_manager

        self.current_session_id: Optional[int] = None

        # Dictionary tracking start timestamps of active distraction events
        self.active_events: Dict[str, float] = {}

        # Counter for total times each distraction event occurred in current session
        self.event_counts = {
            "phone": 0,
            "drowsiness": 0,
            "looking_away": 0,
            "absence": 0
        }

        self.total_distraction_time: float = 0.0
        self.continuous_alerts_enabled: bool = True

        # Custom sound settings for each action
        self.action_settings: Dict[str, Dict[str, Any]] = {
            "drowsiness": {
                "voice_prompt": "mat bhaii padhai kar",
                "screen_msg": "MAT BHAI PADHAI KAR!",
                "audio_mode": "file",
                "audio_file": "assets/sounds/drowsiness.wav"
            },
            "phone": {
                "voice_prompt": "Please put your phone away and focus on study",
                "screen_msg": "PUT THE PHONE AWAY!",
                "audio_mode": "file",
                "audio_file": "assets/sounds/phone.wav"
            },
            "looking_away": {
                "voice_prompt": "Please focus your attention on your book",
                "screen_msg": "FOCUS ON YOUR STUDY!",
                "audio_mode": "file",
                "audio_file": "assets/sounds/looking_away.wav"
            },
            "absence": {
                "voice_prompt": "Please uncover your face and return to your study desk",
                "screen_msg": "FACE COVERED / MISSING! UNCOVER FACE & SIT PROPERLY!",
                "audio_mode": "file",
                "audio_file": "assets/sounds/absence.wav"
            }
        }

        if settings:
            self.update_settings(settings)

    def update_settings(self, settings: dict):
        """Updates voice prompts, screen messages, and custom audio file settings."""
        self.continuous_alerts_enabled = settings.get("continuous_alerts_enabled", True)
        for evt in ["drowsiness", "phone", "looking_away", "absence"]:
            self.action_settings[evt]["voice_prompt"] = settings.get(
                f"{evt}_voice_prompt", self.action_settings[evt]["voice_prompt"]
            )
            self.action_settings[evt]["screen_msg"] = settings.get(
                f"{evt}_screen_msg", self.action_settings[evt]["screen_msg"]
            )
            self.action_settings[evt]["audio_mode"] = settings.get(
                f"{evt}_audio_mode", self.action_settings[evt]["audio_mode"]
            )
            self.action_settings[evt]["audio_file"] = settings.get(
                f"{evt}_audio_file", self.action_settings[evt]["audio_file"]
            )

    def start_session(self, session_id: int):
        """Initializes event tracking for a new study session."""
        self.current_session_id = session_id
        self.reset_states()
        self.event_counts = {
            "phone": 0,
            "drowsiness": 0,
            "looking_away": 0,
            "absence": 0
        }
        self.total_distraction_time = 0.0

    def reset_states(self):
        """Clears all active event tracking states and halts all voice/sound alerts immediately."""
        self.active_events.clear()
        self.voice.stop_all_alerts()

    def process_telemetry(self, eye_res: dict, pose_res: dict, phone_res: dict, absence_res: dict,
                          focus_calculator) -> Dict[str, Any]:
        """
        Main function checking all 4 detectors every frame tick:
        1. Mobile Phone Detection
        2. Eye Closure / Drowsiness (>3s)
        3. Looking Away (Head Pose)
        4. Student Absence / Covered Face
        """
        now = time.time()
        active_states = {
            "phone": phone_res.get("phone_detected", False),
            "drowsy": eye_res.get("drowsy", False),
            "looking_away": pose_res.get("looking_away", False),
            "absent": absence_res.get("is_absent", False) and (absence_res.get("alert") is not None or absence_res.get("duration", 0) >= 3.5)
        }

        # Check for active distractions and trigger/close event handlers
        active_alert = None

        # 1. Mobile Phone
        if active_states["phone"]:
            active_alert = self.action_settings["phone"]["screen_msg"]
            self._handle_event_state("phone", "HIGH", "Mobile phone detected in hand/frame", focus_calculator)
        else:
            self._close_event_state("phone")

        # 2. Drowsiness / Eye Closure
        if active_states["drowsy"]:
            if not active_alert:
                active_alert = self.action_settings["drowsiness"]["screen_msg"]
            self._handle_event_state("drowsiness", "HIGH", "Prolonged eye closure (>3s) detected", focus_calculator)
        else:
            self._close_event_state("drowsiness")

        # 3. Looking Away
        if active_states["looking_away"]:
            if not active_alert:
                active_alert = self.action_settings["looking_away"]["screen_msg"]
            self._handle_event_state("looking_away", "MEDIUM", f"Head turned {pose_res.get('direction', '')}", focus_calculator)
        else:
            self._close_event_state("looking_away")

        # 4. Student Absence / Covered Face
        if active_states["absent"]:
            if not active_alert:
                active_alert = self.action_settings["absence"]["screen_msg"]
            self._handle_event_state("absence", "HIGH", "Student missing or face covered", focus_calculator)
        else:
            self._close_event_state("absence")

        return {
            "active_alert": active_alert,
            "active_states": active_states,
            "event_counts": self.event_counts.copy()
        }

    def _handle_event_state(self, event_type: str, severity: str, details: str, focus_calculator):
        """
        Triggers sound alarm / voice alert when a distraction starts or continues.
        """
        now = time.time()
        cfg = self.action_settings.get(event_type, {})

        if event_type not in self.active_events:
            self.active_events[event_type] = now
            self.event_counts[event_type] = self.event_counts.get(event_type, 0) + 1
            focus_calculator.apply_event_trigger_penalty(event_type)

            logger.info(f"Distraction Event Triggered: {event_type.upper()} ({details})")

            # Start continuous looping sound alert or single voice alert
            if self.continuous_alerts_enabled:
                self.voice.start_continuous_alert(
                    event_type=event_type,
                    text=cfg.get("voice_prompt", ""),
                    audio_file=cfg.get("audio_file", ""),
                    audio_mode=cfg.get("audio_mode", "file")
                )
            else:
                self.voice.play_alert(
                    text=cfg.get("voice_prompt", ""),
                    audio_file=cfg.get("audio_file", ""),
                    audio_mode=cfg.get("audio_mode", "tts"),
                    alert_type=event_type
                )

    def _close_event_state(self, event_type: str):
        """
        Stops sound alarm instantly and logs event to database when distraction ends.
        """
        if event_type in self.active_events:
            start_time = self.active_events.pop(event_type)
            duration = max(0.1, time.time() - start_time)
            self.total_distraction_time += duration

            # Immediately stop continuous looping audio alert when student returns to study
            self.voice.stop_continuous_alert(event_type)

            # Log completed event into SQLite database
            if self.current_session_id is not None:
                timestamp_str = time.strftime("%Y-%m-%d %H:%M:%S")
                self.db.log_event(
                    session_id=self.current_session_id,
                    timestamp=timestamp_str,
                    event_type=event_type,
                    duration_sec=duration,
                    severity="HIGH" if event_type in ["phone", "drowsiness"] else "MEDIUM",
                    details=f"Duration: {duration:.1f}s"
                )
