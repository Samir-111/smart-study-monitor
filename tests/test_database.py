import unittest
import os
from database.database import DatabaseManager


class TestDatabaseManager(unittest.TestCase):

    def setUp(self):
        import uuid
        self.db_path = f"data/test_study_monitor_{uuid.uuid4().hex[:8]}.db"
        self.db = DatabaseManager(self.db_path)

    def tearDown(self):
        if os.path.exists(self.db_path):
            try:
                os.remove(self.db_path)
            except Exception:
                pass

    def test_create_and_update_session(self):
        session_id = self.db.create_session("2026-08-23 10:00:00")
        self.assertIsNotNone(session_id)

        success = self.db.update_session(
            session_id=session_id,
            end_time="2026-08-23 10:30:00",
            total_duration=1800.0,
            focused_time=1500.0,
            distraction_time=300.0,
            focus_score=85.0,
            grade="GOOD"
        )
        self.assertTrue(success)

        sess = self.db.get_session(session_id)
        self.assertEqual(sess["focus_score"], 85.0)
        self.assertEqual(sess["performance_grade"], "GOOD")

    def test_log_event(self):
        session_id = self.db.create_session("2026-08-23 10:00:00")
        event_id = self.db.log_event(
            session_id=session_id,
            timestamp="2026-08-23 10:15:00",
            event_type="phone",
            duration_sec=12.5,
            severity="HIGH",
            details="Phone detected"
        )
        self.assertIsNotNone(event_id)

        events = self.db.get_session_events(session_id)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["event_type"], "phone")


if __name__ == "__main__":
    unittest.main()
