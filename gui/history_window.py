import customtkinter as ctk
from typing import Dict, Any, List
from database.database import DatabaseManager
from gui.report_window import SessionReportWindow


class HistoryWindow(ctk.CTkFrame):
    """Session history viewer with database table list and detailed session inspector."""

    def __init__(self, parent, db_manager: DatabaseManager):
        super().__init__(parent, fg_color="#F1F5F9")
        self.db = db_manager
        self.selected_session_id = None
        self._build_ui()

    def _build_ui(self):
        # Header White Glass Card
        header_frame = ctk.CTkFrame(self, fg_color="#FFFFFF", corner_radius=14, border_width=1.5, border_color="#CBD5E1")
        header_frame.pack(fill="x", padx=24, pady=(24, 12))

        lbl_title = ctk.CTkLabel(
            header_frame,
            text="📜  STUDY SESSION HISTORY & LOGS",
            font=ctk.CTkFont(family="Segoe UI", size=16, weight="bold"),
            text_color="#0F172A"
        )
        lbl_title.pack(side="left", padx=20, pady=16)

        btn_refresh = ctk.CTkButton(
            header_frame,
            text=" 🔄  Refresh Logs ",
            width=130,
            height=38,
            corner_radius=10,
            fg_color="#EFF6FF",
            border_width=1.5,
            border_color="#3B82F6",
            text_color="#1D4ED8",
            hover_color="#DBEAFE",
            command=self.load_history
        )
        btn_refresh.pack(side="right", padx=20, pady=16)

        # Main Layout: Left = Sessions List, Right = Event Details
        content_frame = ctk.CTkFrame(self, fg_color="transparent")
        content_frame.pack(fill="both", expand=True, padx=24, pady=(0, 24))

        # Left Column: Sessions List White Glass Box
        left_box = ctk.CTkFrame(content_frame, fg_color="#FFFFFF", corner_radius=14, border_width=1.5, border_color="#CBD5E1")
        left_box.pack(side="left", fill="both", expand=True, padx=(0, 12))

        lbl_list_title = ctk.CTkLabel(left_box, text="Past Sessions", font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"), text_color="#2563EB")
        lbl_list_title.pack(anchor="w", padx=18, pady=(18, 8))

        self.scroll_sessions = ctk.CTkScrollableFrame(left_box, fg_color="#F8FAFC", corner_radius=10, border_width=1, border_color="#E2E8F0")
        self.scroll_sessions.pack(fill="both", expand=True, padx=18, pady=(0, 18))

        # Right Column: Event Details White Glass Box
        right_box = ctk.CTkFrame(content_frame, fg_color="#FFFFFF", corner_radius=14, border_width=1.5, border_color="#CBD5E1")
        right_box.pack(side="right", fill="both", expand=True, padx=(12, 0))

        lbl_detail_title = ctk.CTkLabel(right_box, text="Session Events & Details", font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"), text_color="#2563EB")
        lbl_detail_title.pack(anchor="w", padx=18, pady=(18, 8))

        self.txt_details = ctk.CTkTextbox(
            right_box,
            font=ctk.CTkFont(family="Consolas", size=12),
            text_color="#0F172A",
            fg_color="#F8FAFC",
            border_width=1,
            border_color="#E2E8F0",
            corner_radius=10
        )
        self.txt_details.pack(fill="both", expand=True, padx=18, pady=4)

        action_frame = ctk.CTkFrame(right_box, fg_color="transparent")
        action_frame.pack(fill="x", padx=18, pady=18)

        self.btn_view_report = ctk.CTkButton(
            action_frame,
            text=" 📊  View Full Visual Report ",
            height=42,
            corner_radius=10,
            state="disabled",
            fg_color="#2563EB",
            hover_color="#1D4ED8",
            text_color="#FFFFFF",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            command=self.open_selected_report
        )
        self.btn_view_report.pack(side="left", padx=(0, 12))

        self.btn_delete_session = ctk.CTkButton(
            action_frame,
            text=" 🗑️  Delete Session ",
            height=42,
            corner_radius=10,
            state="disabled",
            fg_color="#DC2626",
            hover_color="#EF4444",
            text_color="#FFFFFF",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            command=self.delete_selected_session
        )
        self.btn_delete_session.pack(side="left")

        # Load initial data
        self.load_history()

    def load_history(self):
        """Loads sessions from database into scrollable list."""
        for child in self.scroll_sessions.winfo_children():
            child.destroy()

        sessions = self.db.get_all_sessions()
        if not sessions:
            lbl_empty = ctk.CTkLabel(self.scroll_sessions, text="No study sessions recorded yet.", text_color="#64748B", font=ctk.CTkFont(family="Segoe UI", size=12))
            lbl_empty.pack(pady=20)
            self.txt_details.configure(state="normal")
            self.txt_details.delete("1.0", "end")
            self.txt_details.insert("1.0", "Select a session from the left list to view event logs.")
            self.txt_details.configure(state="disabled")
            self.btn_view_report.configure(state="disabled")
            self.btn_delete_session.configure(state="disabled")
            return

        for sess in sessions:
            s_id = sess["session_id"]
            start_t = sess["start_time"]
            dur = self._format_duration(sess["total_duration_sec"])
            score = sess["focus_score"]
            grade = sess["performance_grade"]

            card = ctk.CTkFrame(self.scroll_sessions, fg_color="#FFFFFF", corner_radius=8, border_width=1, border_color="#E2E8F0")
            card.pack(fill="x", pady=4)

            btn_select = ctk.CTkButton(
                card,
                text=f"  #{s_id} | {start_t} | Dur: {dur} | Score: {score:.0f}% ({grade})",
                font=ctk.CTkFont(family="Segoe UI", size=12),
                fg_color="transparent",
                text_color="#0F172A",
                hover_color="#EFF6FF",
                anchor="w",
                command=lambda sid=s_id: self.select_session(sid)
            )
            btn_select.pack(fill="x", padx=4, pady=4)

    def select_session(self, session_id: int):
        """Selects a session and displays its detailed events."""
        self.selected_session_id = session_id
        session = self.db.get_session(session_id)
        events = self.db.get_session_events(session_id)

        if not session:
            return

        self.btn_view_report.configure(state="normal")
        self.btn_delete_session.configure(state="normal")

        self.txt_details.configure(state="normal")
        self.txt_details.delete("1.0", "end")

        info_text = f"SESSION DETAILS - #{session['session_id']}\n"
        info_text += f"Start: {session['start_time']}\n"
        info_text += f"End: {session['end_time']}\n"
        info_text += f"Duration: {self._format_duration(session['total_duration_sec'])}\n"
        info_text += f"Focus Score: {session['focus_score']:.1f}% ({session['performance_grade']})\n"
        info_text += "=" * 50 + "\n"
        info_text += "LOGGED DISTRACTION EVENTS:\n"

        if not events:
            info_text += "No distraction events recorded during this session.\n"
        else:
            for ev in events:
                info_text += f"[{ev['timestamp']}] {ev['event_type'].upper()} ({ev['severity']}) - {ev['duration_sec']:.1f}s - {ev['details']}\n"

        self.txt_details.insert("1.0", info_text)
        self.txt_details.configure(state="disabled")

    def open_selected_report(self):
        """Opens full SessionReportWindow for the selected session."""
        if self.selected_session_id is not None:
            session = self.db.get_session(self.selected_session_id)
            events = self.db.get_session_events(self.selected_session_id)
            if session:
                SessionReportWindow(self, session, events)

    def delete_selected_session(self):
        """Deletes selected session from database."""
        if self.selected_session_id is not None:
            self.db.delete_session(self.selected_session_id)
            self.selected_session_id = None
            self.load_history()

    def _format_duration(self, seconds: float) -> str:
        secs = int(seconds)
        hours = secs // 3600
        minutes = (secs % 3600) // 60
        remainder = secs % 60
        return f"{hours:02d}:{minutes:02d}:{remainder:02d}"
