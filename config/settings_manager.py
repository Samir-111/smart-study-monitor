import os
import json
from typing import Dict, Any

# Path to local JSON configuration file
SETTINGS_FILE_PATH = os.path.join(os.path.dirname(__file__), "settings.json")

# Default configuration settings dictionary
DEFAULT_SETTINGS: Dict[str, Any] = {
    "camera_index": 0,
    "detection_fps": 30,
    "ear_threshold": 0.22,
    "drowsiness_duration_sec": 3.0,
    "looking_away_duration_sec": 2.0,
    "absence_duration_sec": 3.5,
    "head_yaw_threshold": 20.0,
    "head_pitch_threshold": 15.0,
    "phone_confidence_threshold": 0.45,
    "phone_consecutive_frames": 4,
    "voice_alerts_enabled": True,
    "voice_cooldown_sec": 4.0,
    "voice_volume": 0.8,
    "continuous_alerts_enabled": True,

    # Custom Action Screen Messages & Sound Files
    "drowsiness_voice_prompt": "mat bhaii padhai kar",
    "drowsiness_screen_msg": "MAT BHAI PADHAI KAR!",
    "drowsiness_audio_mode": "file",
    "drowsiness_audio_file": "assets/sounds/drowsiness.wav",

    "phone_voice_prompt": "Please put your phone away and focus on study",
    "phone_screen_msg": "PUT THE PHONE AWAY!",
    "phone_audio_mode": "file",
    "phone_audio_file": "assets/sounds/phone.wav",

    "looking_away_voice_prompt": "Please focus your attention on your book",
    "looking_away_screen_msg": "FOCUS ON YOUR STUDY!",
    "looking_away_audio_mode": "file",
    "looking_away_audio_file": "assets/sounds/looking_away.wav",

    "absence_voice_prompt": "Please uncover your face and return to your study desk",
    "absence_screen_msg": "FACE COVERED / MISSING! UNCOVER FACE & SIT PROPERLY!",
    "absence_audio_mode": "file",
    "absence_audio_file": "assets/sounds/absence.wav",

    # Focus Score Penalty Configuration
    "focus_penalties": {
        "phone_event": 10.0,
        "phone_sec": 0.5,
        "drowsiness_event": 8.0,
        "drowsiness_sec": 0.4,
        "looking_away_event": 5.0,
        "looking_away_sec": 0.3,
        "absence_event": 5.0,
        "absence_sec": 0.2
    },
    "focus_recovery_rate": 0.1
}


class SettingsManager:
    """
    Manages loading, updating, saving, and resetting application settings to settings.json.
    """

    def __init__(self, settings_path: str = SETTINGS_FILE_PATH):
        self.settings_path = settings_path
        self.settings: Dict[str, Any] = self.load_settings()

    def load_settings(self) -> Dict[str, Any]:
        """
        Reads settings from settings.json file. Returns default settings if file doesn't exist.
        """
        if not os.path.exists(self.settings_path):
            self.save_settings(DEFAULT_SETTINGS)
            return DEFAULT_SETTINGS.copy()
        try:
            with open(self.settings_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                # Merge loaded JSON data with default settings to prevent missing key errors
                merged = DEFAULT_SETTINGS.copy()
                merged.update(data)
                return merged
        except Exception as e:
            print(f"[SettingsManager] Failed to load settings ({e}), resetting to default.")
            return DEFAULT_SETTINGS.copy()

    def save_settings(self, new_settings: Dict[str, Any] = None) -> bool:
        """
        Saves updated configuration dictionary to settings.json file on disk.
        """
        if new_settings is not None:
            self.settings.update(new_settings)
        try:
            os.makedirs(os.path.dirname(self.settings_path), exist_ok=True)
            with open(self.settings_path, "w", encoding="utf-8") as f:
                json.dump(self.settings, f, indent=2)
            return True
        except Exception as e:
            print(f"[SettingsManager] Failed to save settings: {e}")
            return False

    def get(self, key: str, default: Any = None) -> Any:
        """Gets a configuration setting value by key."""
        return self.settings.get(key, default)

    def set(self, key: str, value: Any) -> bool:
        """Updates a configuration setting key and writes changes to disk."""
        self.settings[key] = value
        return self.save_settings()

    def reset_to_defaults(self) -> bool:
        """Resets all settings back to default configuration."""
        self.settings = DEFAULT_SETTINGS.copy()
        return self.save_settings()
