from typing import Dict, Any


class FocusScoreCalculator:
    """
    Calculates the student's real-time focus score (from 0 to 100).
    - When student is focused: Score recovers gradually up to 100%.
    - When student is distracted: Penalties deduct points based on distraction type and time.
    """

    def __init__(self, penalties: Dict[str, float] = None, recovery_rate: float = 0.1):
        # Starting score is 100 (perfect focus)
        self.score: float = 100.0

        # Default penalty amounts for starting an event and per second of distraction
        self.penalties = penalties or {
            "phone_event": 10.0,
            "phone_sec": 0.5,
            "drowsiness_event": 8.0,
            "drowsiness_sec": 0.4,
            "looking_away_event": 5.0,
            "looking_away_sec": 0.3,
            "absence_event": 5.0,
            "absence_sec": 0.2
        }

        # Points recovered per second when focused
        self.recovery_rate = recovery_rate

    def update_settings(self, penalties: Dict[str, float], recovery_rate: float):
        """Updates penalty points and recovery rate from user settings."""
        if penalties:
            self.penalties = penalties
        self.recovery_rate = recovery_rate

    def reset(self):
        """Resets score back to 100 at the start of a new study session."""
        self.score = 100.0

    def apply_event_trigger_penalty(self, event_type: str):
        """
        Deducts a one-time penalty when a new distraction event is triggered.
        Example: Using phone deducts 10 points immediately.
        """
        key = f"{event_type}_event"
        deduction = self.penalties.get(key, 5.0)
        self.score = max(0.0, self.score - deduction)

    def tick(self, delta_time: float, active_states: Dict[str, bool]) -> float:
        """
        Updates the focus score every frame tick based on time passed (delta_time).
        """
        if delta_time <= 0:
            return self.score

        # Check if any distraction is currently active
        is_any_distraction = any(active_states.values())

        if is_any_distraction:
            # Calculate total point deduction for active distractions per second
            total_deduction = 0.0
            if active_states.get("phone", False):
                total_deduction += self.penalties.get("phone_sec", 0.5) * delta_time
            if active_states.get("drowsy", False):
                total_deduction += self.penalties.get("drowsiness_sec", 0.4) * delta_time
            if active_states.get("looking_away", False):
                total_deduction += self.penalties.get("looking_away_sec", 0.3) * delta_time
            if active_states.get("absent", False):
                total_deduction += self.penalties.get("absence_sec", 0.2) * delta_time

            # Subtract deduction from score (cannot go below 0)
            self.score = max(0.0, self.score - total_deduction)
        else:
            # Gradually increase score when student is fully focused (cannot exceed 100)
            self.score = min(100.0, self.score + (self.recovery_rate * delta_time))

        return round(self.score, 1)

    def get_performance_grade(self) -> str:
        """
        Converts numerical focus score into a simple letter performance grade.
        """
        if self.score >= 90:
            return "EXCELLENT"
        elif self.score >= 75:
            return "GOOD"
        elif self.score >= 60:
            return "AVERAGE"
        else:
            return "NEEDS IMPROVEMENT"
