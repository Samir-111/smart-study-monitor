import unittest
from core.focus_score import FocusScoreCalculator


class TestFocusScoreCalculator(unittest.TestCase):

    def setUp(self):
        self.calc = FocusScoreCalculator()

    def test_initial_score(self):
        self.assertEqual(self.calc.score, 100.0)
        self.assertEqual(self.calc.get_performance_grade(), "EXCELLENT")

    def test_phone_penalty(self):
        self.calc.apply_event_trigger_penalty("phone")
        self.assertEqual(self.calc.score, 90.0)

    def test_tick_deduction_and_recovery(self):
        # Apply 10 seconds of active phone distraction
        states = {"phone": True, "drowsy": False, "looking_away": False, "absent": False}
        self.calc.tick(10.0, states)
        # Should deduct 10s * 0.5 = 5.0 points
        self.assertEqual(self.calc.score, 95.0)

        # 10 seconds of focused study recovery
        focused_states = {"phone": False, "drowsy": False, "looking_away": False, "absent": False}
        self.calc.tick(10.0, focused_states)
        # Should recover 10s * 0.1 = 1.0 point
        self.assertEqual(self.calc.score, 96.0)

    def test_score_bounds(self):
        # Multiple severe penalties should not go below 0
        for _ in range(20):
            self.calc.apply_event_trigger_penalty("phone")
        self.assertEqual(self.calc.score, 0.0)


if __name__ == "__main__":
    unittest.main()
