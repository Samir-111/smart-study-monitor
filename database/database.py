import sqlite3
import os
from typing import List, Dict, Any, Optional
from utils.logger import get_logger

logger = get_logger()

# Set path for SQLite database file in data/ directory
DB_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
DB_PATH = os.path.join(DB_DIR, "study_monitor.db")


class DatabaseManager:
    """
    Handles SQLite database storage for study sessions and distraction event logs.
    - Stores session duration, focus scores, and performance grades.
    - Stores individual distraction events (phone, drowsiness, looking away, absence) with timestamps.
    """

    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self.init_db()

    def get_connection(self) -> sqlite3.Connection:
        """Helper method to open SQLite database connection."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # Returns rows as dictionary-like objects
        return conn

    def init_db(self):
        """Creates 'sessions' and 'events' database tables if they do not exist."""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()

            # 1. Sessions table (stores overall study session statistics)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS sessions (
                    session_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    start_time TEXT NOT NULL,
                    end_time TEXT,
                    total_duration_sec REAL DEFAULT 0.0,
                    focused_time_sec REAL DEFAULT 0.0,
                    distraction_time_sec REAL DEFAULT 0.0,
                    focus_score REAL DEFAULT 100.0,
                    performance_grade TEXT DEFAULT 'EXCELLENT',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # 2. Events table (stores individual distraction occurrences linked to session_id)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS events (
                    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id INTEGER NOT NULL,
                    timestamp TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    duration_sec REAL DEFAULT 0.0,
                    severity TEXT DEFAULT 'MEDIUM',
                    details TEXT,
                    FOREIGN KEY (session_id) REFERENCES sessions (session_id) ON DELETE CASCADE
                )
            """)
            conn.commit()
            conn.close()
            logger.info(f"Database initialized at: {self.db_path}")
        except Exception as e:
            logger.error(f"Failed to initialize database: {e}")

    def create_session(self, start_time: str) -> Optional[int]:
        """Creates a new study session entry and returns generated session_id."""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO sessions (start_time, focus_score)
                VALUES (?, 100.0)
            """, (start_time,))
            conn.commit()
            last_id = cursor.lastrowid
            conn.close()
            return last_id
        except Exception as e:
            logger.error(f"Error creating session: {e}")
            return None

    def update_session(self, session_id: int, end_time: str, total_duration: float,
                       focused_time: float, distraction_time: float,
                       focus_score: float, grade: str) -> bool:
        """Updates completed session statistics when student stops session."""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE sessions
                SET end_time = ?,
                    total_duration_sec = ?,
                    focused_time_sec = ?,
                    distraction_time_sec = ?,
                    focus_score = ?,
                    performance_grade = ?
                WHERE session_id = ?
            """, (end_time, total_duration, focused_time, distraction_time, focus_score, grade, session_id))
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            logger.error(f"Error updating session {session_id}: {e}")
            return False

    def log_event(self, session_id: int, timestamp: str, event_type: str,
                  duration_sec: float, severity: str = "MEDIUM", details: str = "") -> Optional[int]:
        """Logs a single distraction event into SQLite database."""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO events (session_id, timestamp, event_type, duration_sec, severity, details)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (session_id, timestamp, event_type, duration_sec, severity, details))
            conn.commit()
            last_id = cursor.lastrowid
            conn.close()
            return last_id
        except Exception as e:
            logger.error(f"Error logging event for session {session_id}: {e}")
            return None

    def get_all_sessions(self) -> List[Dict[str, Any]]:
        """Retrieves list of all past sessions ordered by newest first."""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM sessions ORDER BY session_id DESC")
            rows = cursor.fetchall()
            result = [dict(row) for row in rows]
            conn.close()
            return result
        except Exception as e:
            logger.error(f"Error fetching all sessions: {e}")
            return []

    def get_session(self, session_id: int) -> Optional[Dict[str, Any]]:
        """Retrieves details of a single study session by session_id."""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM sessions WHERE session_id = ?", (session_id,))
            row = cursor.fetchone()
            result = dict(row) if row else None
            conn.close()
            return result
        except Exception as e:
            logger.error(f"Error fetching session {session_id}: {e}")
            return None

    def get_session_events(self, session_id: int) -> List[Dict[str, Any]]:
        """Retrieves all distraction events associated with a specific session_id."""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM events WHERE session_id = ? ORDER BY event_id ASC", (session_id,))
            rows = cursor.fetchall()
            result = [dict(row) for row in rows]
            conn.close()
            return result
        except Exception as e:
            logger.error(f"Error fetching events for session {session_id}: {e}")
            return []

    def delete_session(self, session_id: int) -> bool:
        """Deletes a session and all its logged distraction events."""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM events WHERE session_id = ?", (session_id,))
            cursor.execute("DELETE FROM sessions WHERE session_id = ?", (session_id,))
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            logger.error(f"Error deleting session {session_id}: {e}")
            return False
