import unittest
import numpy as np
from detection.eye_monitor import calculate_ear, EyeMonitor


class TestEyeAspectRatio(unittest.TestCase):

    def test_calculate_ear_open_eye(self):
        # Coordinates representing an open eye
        pts = [
            (0, 0),    # p1 (left corner)
            (10, 10),  # p2 (top1)
            (20, 10),  # p3 (top2)
            (30, 0),   # p4 (right corner)
            (20, -10), # p5 (bot1)
            (10, -10)  # p6 (bot2)
        ]
        ear = calculate_ear(pts)
        self.assertGreater(ear, 0.25)

    def test_calculate_ear_closed_eye(self):
        # Coordinates representing a closed eye
        pts = [
            (0, 0),
            (10, 1),
            (20, 1),
            (30, 0),
            (20, -1),
            (10, -1)
        ]
        ear = calculate_ear(pts)
        self.assertLess(ear, 0.15)


if __name__ == "__main__":
    unittest.main()
