import customtkinter as ctk
import os
from config.settings_manager import SettingsManager
from database.database import DatabaseManager
from core.session_manager import SessionManager
from gui.monitoring_window import MonitoringWindow
from gui.history_window import HistoryWindow
from gui.settings_window import SettingsWindow
from utils.logger import get_logger

logger = get_logger()

# Set CustomTkinter appearance mode to Light Mode with slate glass background
ctk.set_appearance_mode("Light")
ctk.set_default_color_theme("blue")


class DashboardApp(ctk.CTk):
    """
    Main desktop window container for AI Smart Study Monitor:
    1. Holds header navigation and sidebar controls.
    2. Swaps between 3 primary screens: Live Monitoring, Session History, and Settings.
    3. Handles window close events and releases webcam stream safely.
    """

    def __init__(self):
        super().__init__()

        self.title("StudyGuard - Smart Attention Monitor")
        self.geometry("1240x820")
        self.minsize(1024, 700)
        self.configure(fg_color="#F1F5F9")  # Light slate canvas background

        # Initialize core system singletons
        self.settings_mgr = SettingsManager()
        self.db_mgr = DatabaseManager()
        self.session_mgr = SessionManager(self.settings_mgr, self.db_mgr)

        # Register window close listener to stop camera cleanly
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

        # Build UI layout & show Live Monitoring screen by default
        self._build_layout()
        self.show_view("monitoring")

    def _build_layout(self):
        """Constructs top header bar, left sidebar navigation, and main content panel."""

        # 1. Top White Glass Header Bar
        header = ctk.CTkFrame(self, fg_color="#FFFFFF", height=64, corner_radius=0, border_width=1.5, border_color="#E2E8F0")
        header.pack(side="top", fill="x")

        lbl_app_name = ctk.CTkLabel(
            header,
            text="🎓 STUDYGUARD - SMART ATTENTION MONITOR",
            font=ctk.CTkFont(family="Segoe UI", size=16, weight="bold"),
            text_color="#0F172A"
        )
        lbl_app_name.pack(side="left", padx=24, pady=16)

        # Soft Mint Offline Privacy Badge Capsule
        privacy_badge = ctk.CTkFrame(header, fg_color="#ECFDF5", corner_radius=16, border_width=1.5, border_color="#10B981")
        privacy_badge.pack(side="left", padx=16, pady=14)

        lbl_privacy = ctk.CTkLabel(
            privacy_badge,
            text=" 🛡️ 100% OFFLINE PRIVACY ",
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            text_color="#059669"
        )
        lbl_privacy.pack(padx=10, pady=4)

        # 2. Main Workspace Container (Sidebar + Main Content Area)
        workspace = ctk.CTkFrame(self, fg_color="transparent")
        workspace.pack(side="bottom", fill="both", expand=True)

        # Sidebar Navigation Panel (Off-White)
        sidebar = ctk.CTkFrame(workspace, fg_color="#F8FAFC", width=220, corner_radius=0, border_width=1.5, border_color="#E2E8F0")
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        lbl_menu = ctk.CTkLabel(sidebar, text="NAVIGATION", font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"), text_color="#64748B")
        lbl_menu.pack(anchor="w", padx=20, pady=(24, 12))

        # Live Monitor Navigation Button
        self.btn_nav_monitor = ctk.CTkButton(
            sidebar,
            text=" 📊  Live Monitor",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            anchor="w",
            height=44,
            corner_radius=10,
            fg_color="#EFF6FF",
            border_width=1.5,
            border_color="#3B82F6",
            text_color="#1D4ED8",
            hover_color="#F1F5F9",
            command=lambda: self.show_view("monitoring")
        )
        self.btn_nav_monitor.pack(fill="x", padx=16, pady=4)

        # Session History Navigation Button
        self.btn_nav_history = ctk.CTkButton(
            sidebar,
            text=" 📜  Session History",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            anchor="w",
            height=44,
            corner_radius=10,
            fg_color="transparent",
            border_width=0,
            text_color="#64748B",
            hover_color="#F1F5F9",
            command=lambda: self.show_view("history")
        )
        self.btn_nav_history.pack(fill="x", padx=16, pady=4)

        # Settings Library Navigation Button
        self.btn_nav_settings = ctk.CTkButton(
            sidebar,
            text=" ⚙️  Settings Library",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            anchor="w",
            height=44,
            corner_radius=10,
            fg_color="transparent",
            border_width=0,
            text_color="#64748B",
            hover_color="#F1F5F9",
            command=lambda: self.show_view("settings")
        )
        self.btn_nav_settings.pack(fill="x", padx=16, pady=4)

        # Right-side Content Frame for View Screens
        self.content_frame = ctk.CTkFrame(workspace, fg_color="#F1F5F9", corner_radius=0)
        self.content_frame.pack(side="right", fill="both", expand=True)

        # Initialize View Screens
        self.views = {
            "monitoring": MonitoringWindow(self.content_frame, self.session_mgr),
            "history": HistoryWindow(self.content_frame, self.db_mgr),
            "settings": SettingsWindow(self.content_frame, self.settings_mgr, on_save_callback=self.session_mgr.reload_settings)
        }

    def show_view(self, view_name: str):
        """
        Swaps visible screen frame and updates sidebar navigation highlight pill.
        """
        for name, widget in self.views.items():
            if name == view_name:
                widget.pack(fill="both", expand=True)
            else:
                widget.pack_forget()

        # Update Sidebar Button visual states (Active soft blue pill vs inactive transparent)
        buttons = {
            "monitoring": self.btn_nav_monitor,
            "history": self.btn_nav_history,
            "settings": self.btn_nav_settings
        }

        for name, btn in buttons.items():
            if name == view_name:
                btn.configure(fg_color="#EFF6FF", text_color="#1D4ED8", border_width=1.5, border_color="#3B82F6")
            else:
                btn.configure(fg_color="transparent", text_color="#64748B", border_width=0)

        if view_name == "history":
            self.views["history"].load_history()

    def on_closing(self):
        """
        Stops active study session and camera stream cleanly when user closes the window.
        """
        logger.info("Application closing...")
        if self.session_mgr.state != SessionManager.STATE_STOPPED:
            self.session_mgr.stop_session()
        self.destroy()
