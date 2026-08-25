import unittest
from unittest.mock import MagicMock
from core.event_manager import EventManager
from core.focus_score import FocusScoreCalculator
from utils.alerts import VoiceAlertManager


class TestActionAudioAlerts(unittest.TestCase):

    def setUp(self):
        self.db_mock = MagicMock()
        self.voice_mock = MagicMock(spec=VoiceAlertManager)
        self.event_mgr = EventManager(
            db_manager=self.db_mock,
            voice_manager=self.voice_mock,
            settings={
                "drowsiness_duration_sec": 3.0,
                "drowsiness_screen_msg": "MAT BHAI PADHAI KAR!",
                "drowsiness_voice_prompt": "mat bhaii padhai kar",
                "drowsiness_audio_mode": "file",
                "drowsiness_audio_file": "assets/sounds/drowsiness.wav",

                "phone_screen_msg": "PUT THE PHONE AWAY!",
                "phone_voice_prompt": "Please put your phone away",
                "phone_audio_mode": "file",
                "phone_audio_file": "assets/sounds/phone.wav",

                "looking_away_screen_msg": "FOCUS ON YOUR STUDY!",
                "looking_away_voice_prompt": "Look at your book",
                "looking_away_audio_mode": "file",
                "looking_away_audio_file": "assets/sounds/looking_away.wav",

                "absence_screen_msg": "PLEASE RETURN TO YOUR STUDY",
                "absence_voice_prompt": "Please return to desk",
                "absence_audio_mode": "file",
                "absence_audio_file": "assets/sounds/absence.wav"
            }
        )
        self.focus_calc = FocusScoreCalculator()

    def test_drowsiness_action_alert(self):
        result = self.event_mgr.process_telemetry(
            eye_res={"drowsy": True},
            pose_res={},
            phone_res={},
            absence_res={},
            focus_calculator=self.focus_calc
        )

        self.assertEqual(result["active_alert"], "MAT BHAI PADHAI KAR!")
        self.voice_mock.start_continuous_alert.assert_called_with(
            event_type="drowsiness",
            text="mat bhaii padhai kar",
            audio_file="assets/sounds/drowsiness.wav",
            audio_mode="file"
        )

    def test_phone_action_alert(self):
        result = self.event_mgr.process_telemetry(
            eye_res={},
            pose_res={},
            phone_res={"phone_detected": True},
            absence_res={},
            focus_calculator=self.focus_calc
        )

        self.assertEqual(result["active_alert"], "PUT THE PHONE AWAY!")
        self.voice_mock.start_continuous_alert.assert_called_with(
            event_type="phone",
            text="Please put your phone away",
            audio_file="assets/sounds/phone.wav",
            audio_mode="file"
        )

    def test_looking_away_action_alert(self):
        result = self.event_mgr.process_telemetry(
            eye_res={},
            pose_res={"looking_away": True, "direction": "Left"},
            phone_res={},
            absence_res={},
            focus_calculator=self.focus_calc
        )

        self.assertEqual(result["active_alert"], "FOCUS ON YOUR STUDY!")
        self.voice_mock.start_continuous_alert.assert_called_with(
            event_type="looking_away",
            text="Look at your book",
            audio_file="assets/sounds/looking_away.wav",
            audio_mode="file"
        )

    def test_absence_action_alert(self):
        result = self.event_mgr.process_telemetry(
            eye_res={},
            pose_res={},
            phone_res={},
            absence_res={"is_absent": True, "duration": 4.0},
            focus_calculator=self.focus_calc
        )

        self.assertEqual(result["active_alert"], "PLEASE RETURN TO YOUR STUDY")
        self.voice_mock.start_continuous_alert.assert_called_with(
            event_type="absence",
            text="Please return to desk",
            audio_file="assets/sounds/absence.wav",
            audio_mode="file"
        )

    def test_pause_and_stop_clears_events_and_audio(self):
        from core.session_manager import SessionManager
        settings_mock = MagicMock()
        settings_mock.get.side_effect = lambda key, default=None: default
        session_mgr = SessionManager(settings_manager=settings_mock, db_manager=self.db_mock)
        session_mgr.voice_mgr = self.voice_mock
        session_mgr.event_mgr = self.event_mgr

        session_mgr.state = SessionManager.STATE_RUNNING
        session_mgr.pause_session()
        self.voice_mock.stop_all_alerts.assert_called()
        self.assertEqual(len(self.event_mgr.active_events), 0)

        session_mgr.state = SessionManager.STATE_RUNNING
        session_mgr.stop_session()
        self.voice_mock.stop_all_alerts.assert_called()
        self.assertEqual(len(self.event_mgr.active_events), 0)


if __name__ == "__main__":
    unittest.main()
