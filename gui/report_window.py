import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from typing import Dict, Any, List
from analytics.report_generator import ReportGenerator


class SessionReportWindow(ctk.CTkToplevel):
    """Post-session report window with embedded Matplotlib analytics graphs."""

    def __init__(self, parent, session_data: Dict[str, Any], events_data: List[Dict[str, Any]]):
        super().__init__(parent)
        self.title(f"Study Session Report - Session #{session_data.get('session_id', 'N/A')}")
        self.geometry("900 ... 700")
        self.geometry("900x700")
        self.configure(fg_color="#0f172a")

        self.session_data = session_data
        self.events_data = events_data

        # Make window modal and focus
        self.grab_set()
        self.focus_set()

        self._build_ui()

    def _build_ui(self):
        # Title Header
        header_frame = ctk.CTkFrame(self, fg_color="#1e293b", corner_radius=10)
        header_frame.pack(fill="x", padx=20, pady=(20, 10))

        lbl_title = ctk.CTkLabel(
            header_frame,
            text="STUDY SESSION REPORT",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color="#38bdf8"
        )
        lbl_title.pack(pady=12)

        # Tab view or split container (Left: Text Report, Right: Visual Graphs)
        container = ctk.CTkFrame(self, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=20, pady=10)

        # Left Column: Structured Text Report
        left_frame = ctk.CTkFrame(container, fg_color="#1e293b", corner_radius=10)
        left_frame.pack(side="left", fill="both", expand=True, padx=(0, 10))

        text_report = ReportGenerator.generate_text_report(self.session_data, self.events_data)
        txt_widget = ctk.CTkTextbox(
            left_frame,
            font=ctk.CTkFont(family="Courier", size=12),
            text_color="#f8fafc",
            fg_color="#0f172a"
        )
        txt_widget.pack(fill="both", expand=True, padx=10, pady=10)
        txt_widget.insert("1.0", text_report)
        txt_widget.configure(state="disabled")

        # Right Column: Matplotlib Graphs
        right_frame = ctk.CTkFrame(container, fg_color="#1e293b", corner_radius=10)
        right_frame.pack(side="right", fill="both", expand=True, padx=(10, 0))

        fig = ReportGenerator.create_analytics_figure(self.session_data, self.events_data)
        canvas = FigureCanvasTkAgg(fig, master=right_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True, padx=10, pady=10)

        # Bottom Controls
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=20, pady=(0, 20))

        btn_close = ctk.CTkButton(
            btn_frame,
            text="Close Report",
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#38bdf8",
            hover_color="#0284c7",
            text_color="#0f172a",
            command=self.destroy
        )
        btn_close.pack(side="right", padx=10)
