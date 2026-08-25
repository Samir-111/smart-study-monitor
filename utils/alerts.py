import os
import time
import threading
from typing import Optional, Dict, Any, List
import cv2
import numpy as np
import shutil
from utils.logger import get_logger

logger = get_logger()

try:
    import pyttsx3
    TTS_AVAILABLE = True
except Exception as e:
    TTS_AVAILABLE = False
    logger.warning(f"pyttsx3 is not available for voice alerts: {e}")

try:
    import pygame
    PYGAME_AVAILABLE = True
except Exception as e:
    PYGAME_AVAILABLE = False
    logger.warning(f"pygame is not available for custom audio: {e}")


def get_sounds_dir() -> str:
    """Returns absolute path to assets/sounds directory."""
    root_dir = os.path.dirname(os.path.dirname(__file__))
    sounds_dir = os.path.join(root_dir, "assets", "sounds")
    os.makedirs(sounds_dir, exist_ok=True)
    return sounds_dir


def get_available_sounds() -> list[dict]:
    """Scans assets/sounds and returns metadata for supported audio files."""
    sounds_dir = get_sounds_dir()
    supported_exts = {".wav", ".mp3", ".ogg", ".flac", ".aac"}
    sounds = []

    if os.path.exists(sounds_dir):
        for f in sorted(os.listdir(sounds_dir)):
            ext = os.path.splitext(f)[1].lower()
            if ext in supported_exts:
                full_path = os.path.join(sounds_dir, f)
                rel_path = f"assets/sounds/{f}"
                size_kb = round(os.path.getsize(full_path) / 1024, 1)
                sounds.append({
                    "filename": f,
                    "rel_path": rel_path,
                    "full_path": full_path,
                    "ext": ext,
                    "size_kb": size_kb
                })
    return sounds


def import_sound_file(source_path: str, target_name: str = "") -> str:
    """Copies an external audio file into assets/sounds/ directory."""
    if not os.path.isfile(source_path):
        raise FileNotFoundError(f"Source audio file does not exist: {source_path}")

    ext = os.path.splitext(source_path)[1].lower()
    if ext not in {".wav", ".mp3", ".ogg", ".flac", ".aac"}:
        raise ValueError(f"Unsupported audio format: '{ext}'. Supported: .wav, .mp3, .ogg, .flac")

    sounds_dir = get_sounds_dir()
    if not target_name:
        target_name = os.path.basename(source_path)

    # Ensure target extension matches
    if not target_name.lower().endswith(ext):
        target_name += ext

    # Clean target filename
    target_name = "".join([c for c in target_name if c.isalnum() or c in "._- "]).strip()
    destination = os.path.join(sounds_dir, target_name)

    shutil.copy2(source_path, destination)
    logger.info(f"Imported audio file to assets/sounds/{target_name}")
    return f"assets/sounds/{target_name}"


def delete_sound_file(rel_or_full_path: str) -> bool:
    """Deletes a sound file from assets/sounds/."""
    sounds_dir = get_sounds_dir()
    filename = os.path.basename(rel_or_full_path)
    full_path = os.path.join(sounds_dir, filename)

    if os.path.exists(full_path):
        try:
            os.remove(full_path)
            logger.info(f"Deleted audio file: {full_path}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete audio file {full_path}: {e}")
            return False
    return False


def rename_sound_file(old_filename: str, new_display_name: str) -> str:
    """Renames a sound file in assets/sounds/."""
    sounds_dir = get_sounds_dir()
    old_full = os.path.join(sounds_dir, os.path.basename(old_filename))
    if not os.path.exists(old_full):
        raise FileNotFoundError(f"Original audio file not found: {old_full}")

    ext = os.path.splitext(old_filename)[1].lower()
    new_filename = new_display_name if new_display_name.lower().endswith(ext) else (new_display_name + ext)
    new_filename = "".join([c for c in new_filename if c.isalnum() or c in "._- "]).strip()
    new_full = os.path.join(sounds_dir, new_filename)

    os.rename(old_full, new_full)
    logger.info(f"Renamed audio file '{old_filename}' to '{new_filename}'")
    return f"assets/sounds/{new_filename}"


class VoiceAlertManager:
    """
    Manages audio playback (Custom .wav audio files and Text-To-Speech voice alerts).
    - Plays custom sound files via Pygame Mixer or winsound.
    - Loops alarms continuously while student is distracted.
    - Instantly stops all sound alerts when student returns to study or when session is paused/stopped.
    """

    def __init__(self, enabled: bool = True, cooldown_sec: float = 4.0, volume: float = 0.8):
        self.enabled = enabled
        self.cooldown_sec = cooldown_sec
        self.volume = max(0.0, min(1.0, volume))
        self.last_speech_time: dict[str, float] = {}
        self.active_loop_event: Optional[str] = None
        self._playback_token: int = 0
        self._lock = threading.Lock()

        # Initialize Pygame Mixer engine for custom audio playback
        if PYGAME_AVAILABLE:
            try:
                if not pygame.mixer.get_init():
                    pygame.mixer.init()
            except Exception as e:
                logger.warning(f"Failed to initialize pygame.mixer: {e}")

    def set_enabled(self, enabled: bool):
        """Enables or disables sound alerts."""
        self.enabled = enabled
        if not enabled:
            self.stop_all_alerts()

    def set_cooldown(self, cooldown_sec: float):
        """Sets minimum cooldown seconds between repeated voice alerts."""
        self.cooldown_sec = cooldown_sec

    def set_volume(self, volume: float):
        """Adjusts audio volume level (0.0 to 1.0)."""
        self.volume = max(0.0, min(1.0, volume))
        if PYGAME_AVAILABLE and pygame.mixer.get_init():
            try:
                pygame.mixer.music.set_volume(self.volume)
            except Exception:
                pass

    def start_continuous_alert(self, event_type: str, text: str = "", audio_file: str = "", audio_mode: str = "file"):
        """
        Starts playing a continuous looping alarm for an active distraction (e.g. Drowsiness or Mobile Phone).
        """
        if not self.enabled:
            return

        with self._lock:
            if self.active_loop_event == event_type:
                return  # Alarm is already playing for this distraction

            # Increment playback token and stop previous audio loop
            self._playback_token += 1
            token = self._playback_token
            self._stop_music_internal()
            self.active_loop_event = event_type

            # Run audio loop worker in background thread
            threading.Thread(
                target=self._loop_worker,
                args=(event_type, text, audio_file, audio_mode, token),
                daemon=True
            ).start()

    def stop_continuous_alert(self, event_type: Optional[str] = None):
        """
        Stops active continuous audio alert when distraction resolves.
        """
        with self._lock:
            if event_type is None or self.active_loop_event == event_type:
                self.active_loop_event = None
                self._playback_token += 1
                self._stop_music_internal()

    def stop_all_alerts(self):
        """
        Immediately stops all active continuous alarms and voice alerts.
        Called on Pause, Stop Session, or Settings reset.
        """
        with self._lock:
            self.active_loop_event = None
            self._playback_token += 1
            self._stop_music_internal()

    def _stop_music_internal(self):
        """Internal helper to stop Pygame audio player."""
        if PYGAME_AVAILABLE:
            try:
                if pygame.mixer.get_init():
                    pygame.mixer.music.stop()
            except Exception as e:
                logger.warning(f"Error stopping pygame music: {e}")

    def play_alert(self, text: str = "mat bhaii padhai kar", audio_file: str = "", audio_mode: str = "tts", alert_type: str = "general"):
        """Queues single custom audio playback or TTS speech outside cooldown window."""
        if not self.enabled:
            return

        now = time.time()
        last_time = self.last_speech_time.get(alert_type, 0.0)

        if (now - last_time) < self.cooldown_sec:
            return

        self.last_speech_time[alert_type] = now

        with self._lock:
            token = self._playback_token

        threading.Thread(
            target=self._play_worker,
            args=(text, audio_file, audio_mode, token),
            daemon=True
        ).start()

    def speak(self, text: str, alert_type: str = "general"):
        """Legacy compatibility wrapper for TTS speech."""
        self.play_alert(text=text, alert_type=alert_type)

    def test_play(self, text: str = "mat bhaii padhai kar", audio_file: str = "", audio_mode: str = "tts"):
        """Bypasses cooldown to test audio/voice alert directly."""
        self.stop_all_alerts()
        with self._lock:
            token = self._playback_token
        threading.Thread(
            target=self._play_worker,
            args=(text, audio_file, audio_mode, token),
            daemon=True
        ).start()

    def _loop_worker(self, event_type: str, text: str, audio_file: str, audio_mode: str, token: int):
        resolved_file = audio_file
        if audio_file and not os.path.isabs(audio_file):
            root_dir = os.path.dirname(os.path.dirname(__file__))
            resolved_file = os.path.join(root_dir, audio_file)

        # Loop custom audio file indefinitely using pygame.mixer.music.play(-1)
        if audio_mode == "file" and resolved_file and os.path.isfile(resolved_file):
            try:
                if PYGAME_AVAILABLE:
                    pygame.mixer.music.load(resolved_file)
                    pygame.mixer.music.set_volume(self.volume)
                    pygame.mixer.music.play(-1)  # -1 = infinite loop

                    while self.active_loop_event == event_type and self._playback_token == token and self.enabled:
                        time.sleep(0.05)

                    pygame.mixer.music.stop()
                    return
            except Exception as e:
                logger.error(f"Error in continuous file audio loop ({resolved_file}): {e}")

        # Fallback loop for TTS
        while self.active_loop_event == event_type and self._playback_token == token and self.enabled:
            if TTS_AVAILABLE and text:
                try:
                    engine = pyttsx3.init()
                    engine.setProperty('rate', 160)
                    engine.setProperty('volume', self.volume)
                    engine.say(text)
                    engine.runAndWait()
                except Exception as e:
                    logger.error(f"Error during TTS loop: {e}")
            time.sleep(0.5)

    def _play_worker(self, text: str, audio_file: str, audio_mode: str, token: int):
        resolved_file = audio_file
        if audio_file and not os.path.isabs(audio_file):
            root_dir = os.path.dirname(os.path.dirname(__file__))
            resolved_file = os.path.join(root_dir, audio_file)

        if audio_mode == "file" and resolved_file and os.path.isfile(resolved_file):
            try:
                if PYGAME_AVAILABLE:
                    pygame.mixer.music.load(resolved_file)
                    pygame.mixer.music.set_volume(self.volume)
                    pygame.mixer.music.play()
                    while pygame.mixer.music.get_busy() and self._playback_token == token and self.enabled:
                        time.sleep(0.05)
                    if self._playback_token != token:
                        pygame.mixer.music.stop()
                    return
                else:
                    import winsound
                    winsound.PlaySound(resolved_file, winsound.SND_FILENAME)
                    return
            except Exception as e:
                logger.error(f"Failed to play custom audio file ({resolved_file}): {e}")

        if TTS_AVAILABLE and self._playback_token == token and self.enabled:
            try:
                engine = pyttsx3.init()
                engine.setProperty('rate', 160)
                engine.setProperty('volume', self.volume)
                engine.say(text)
                engine.runAndWait()
            except Exception as e:
                logger.error(f"Error during TTS voice alert: {e}")


def draw_hud_overlay(frame: np.ndarray, metrics: dict) -> np.ndarray:
    """
    Draws a modern HUD banner with privacy indicator, metrics, and alerts on OpenCV frame.
    """
    h, w, _ = frame.shape

    # Draw semi-transparent Top Banner for telemetry
    overlay = frame.copy()
    banner_height = 85
    cv2.rectangle(overlay, (0, 0), (w, banner_height), (15, 23, 42), -1)
    cv2.addWeighted(overlay, 0.75, frame, 0.25, 0, frame)

    # Title & Privacy badge
    cv2.putText(frame, "AI SMART STUDY MONITOR", (15, 25),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2, cv2.LINE_AA)

    cv2.putText(frame, "[OFFLINE PRIVACY MODE]", (w - 230, 25),
                cv2.FONT_HERSHEY_SIMPLEX, 0.45, (34, 197, 94), 1, cv2.LINE_AA)

    # Telemetry Line: Face, Eye Ratio, Attention, Phone, Score
    face_str = "Detected" if metrics.get("face_detected", False) else "Absent"
    face_color = (34, 197, 94) if metrics.get("face_detected", False) else (239, 68, 68)

    ear_val = metrics.get("ear", 0.0)
    eyes_str = "Closed" if metrics.get("drowsy", False) else "Open"

    attention_str = metrics.get("attention", "FOCUSED")
    phone_str = "Detected" if metrics.get("phone_detected", False) else "Not Detected"
    phone_color = (239, 68, 68) if metrics.get("phone_detected", False) else (34, 197, 94)

    score_val = metrics.get("focus_score", 100)

    hud_line1 = f"Face: {face_str} | Eyes: {eyes_str} (EAR: {ear_val:.2f}) | Phone: {phone_str}"
    hud_line2 = f"Attention: {attention_str} | Focus Score: {score_val}%"

    cv2.putText(frame, hud_line1, (15, 52),
                cv2.FONT_HERSHEY_SIMPLEX, 0.48, (226, 232, 240), 1, cv2.LINE_AA)
    cv2.putText(frame, hud_line2, (15, 74),
                cv2.FONT_HERSHEY_SIMPLEX, 0.48, (226, 232, 240), 1, cv2.LINE_AA)

    # Active Warning Banner (bottom overlay)
    active_alert = metrics.get("active_alert", None)
    if active_alert:
        alert_bg = (0, 0, 180)  # Red warning background
        alert_box = frame.copy()
        cv2.rectangle(alert_box, (0, h - 80), (w, h), alert_bg, -1)
        cv2.addWeighted(alert_box, 0.85, frame, 0.15, 0, frame)

        cv2.putText(frame, "WARNING!", (w // 2 - 70, h - 50),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2, cv2.LINE_AA)

        cv2.putText(frame, active_alert, (w // 2 - (len(active_alert) * 10), h - 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.85, (0, 255, 255), 2, cv2.LINE_AA)

    return frame
