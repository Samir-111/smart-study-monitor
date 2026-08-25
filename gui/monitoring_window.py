import customtkinter as ctk
import tkinter as tk
import cv2
from PIL import Image, ImageTk
from typing import Dict, Any
from core.session_manager import SessionManager
from gui.report_window import SessionReportWindow


class MonitoringWindow(ctk.CTkFrame):
    """Main live webcam telemetry monitoring window and control dashboard."""

    def __init__(self, parent, session_manager: SessionManager):
        super().__init__(parent, fg_color="#F1F5F9")
        self.session_mgr = session_manager
        self.after_id = None

        self._build_ui()

    def _build_ui(self):
        # Top Container: Left = Video Feed, Right = Telemetry Cards
        main_container = ctk.CTkFrame(self, fg_color="transparent")
        main_container.pack(fill="both", expand=True, padx=24, pady=24)

        # Left Column: Video Feed White Glass Card
        video_box = ctk.CTkFrame(main_container, fg_color="#FFFFFF", corner_radius=14, border_width=1.5, border_color="#CBD5E1")
        video_box.pack(side="left", fill="both", expand=True, padx=(0, 12))

        v_header = ctk.CTkFrame(video_box, fg_color="transparent")
        v_header.pack(fill="x", padx=18, pady=14)

        lbl_v_title = ctk.CTkLabel(v_header, text="🎥 LIVE WEBCAM MONITORING", font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"), text_color="#0F172A")
        lbl_v_title.pack(side="left")

        privacy_badge = ctk.CTkFrame(v_header, fg_color="#ECFDF5", corner_radius=14, border_width=1.5, border_color="#10B981")
        privacy_badge.pack(side="right")

        lbl_privacy = ctk.CTkLabel(privacy_badge, text=" 🛡️ 100% OFFLINE PRIVACY ", font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"), text_color="#059669")
        lbl_privacy.pack(padx=8, pady=3)

        # Camera Canvas Label
        self.lbl_camera = ctk.CTkLabel(
            video_box,
            text="📷  Camera Stream Offline\n\nClick 'START STUDY SESSION' below to begin AI monitoring.",
            font=ctk.CTkFont(family="Segoe UI", size=13),
            text_color="#64748B",
            fg_color="#F8FAFC",
            corner_radius=12
        )
        self.lbl_camera.pack(fill="both", expand=True, padx=18, pady=(0, 18))

        # Right Column: Telemetry Statistics Cards Panel
        telemetry_box = ctk.CTkFrame(main_container, fg_color="#FFFFFF", corner_radius=14, border_width=1.5, border_color="#CBD5E1", width=350)
        telemetry_box.pack(side="right", fill="both", expand=False, padx=(12, 0))
        telemetry_box.pack_propagate(False)

        lbl_t_title = ctk.CTkLabel(telemetry_box, text="📊 REAL-TIME TELEMETRY", font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"), text_color="#2563EB")
        lbl_t_title.pack(anchor="w", padx=18, pady=(18, 12))

        # Card 1: Session Timer (Soft Sapphire Glass Glow)
        self.card_timer_frame, self.card_timer_val = self._create_glowing_card(
            telemetry_box, "⏱️  STUDY SESSION TIME", "00:00:00", "#1D4ED8", "#EFF6FF", "#3B82F6"
        )

        # Card 2: Focus Score (Soft Mint Glass Glow)
        self.card_score_frame, self.card_score_val = self._create_glowing_card(
            telemetry_box, "🎯  FOCUS SCORE", "100 / 100", "#059669", "#ECFDF5", "#10B981"
        )

        # Card 3: Detector Telemetry Grid (Off-White Capsule Rows)
        grid_frame = ctk.CTkFrame(telemetry_box, fg_color="#F8FAFC", corner_radius=12, border_width=1, border_color="#E2E8F0")
        grid_frame.pack(fill="x", padx=18, pady=8)

        self.lbl_face_status = self._create_grid_row(grid_frame, "👤 Face Status:", "Detected", "#059669", "#ECFDF5", "#10B981")
        self.lbl_eye_status = self._create_grid_row(grid_frame, "👁️ Eyes State:", "Open (EAR 0.28)", "#059669", "#ECFDF5", "#10B981")
        self.lbl_attention_status = self._create_grid_row(grid_frame, "🎯 Attention:", "Focused", "#059669", "#ECFDF5", "#10B981")
        self.lbl_phone_status = self._create_grid_row(grid_frame, "📱 Mobile Phone:", "Not Detected", "#059669", "#ECFDF5", "#10B981")

        # Card 4: Active Warning / System Status Box
        self.warn_box = ctk.CTkFrame(telemetry_box, fg_color="#ECFDF5", corner_radius=12, border_width=1.5, border_color="#10B981")
        self.warn_box.pack(fill="x", padx=18, pady=12)

        lbl_w_header = ctk.CTkLabel(self.warn_box, text="SYSTEM STATUS", font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"), text_color="#64748B")
        lbl_w_header.pack(anchor="w", padx=14, pady=(10, 2))

        self.lbl_warning = ctk.CTkLabel(self.warn_box, text="⚡ STUDYING / FOCUSED", font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"), text_color="#059669")
        self.lbl_warning.pack(padx=14, pady=(2, 10))

        # Controls & Test Mode Bar (Bottom Panel)
        control_bar = ctk.CTkFrame(self, fg_color="#FFFFFF", corner_radius=14, border_width=1.5, border_color="#CBD5E1")
        control_bar.pack(fill="x", padx=24, pady=(0, 24))

        # Vibrant Solid Action Pill Buttons
        self.btn_start = ctk.CTkButton(
            control_bar,
            text=" ▶   START STUDY SESSION ",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            fg_color="#059669",
            hover_color="#10B981",
            border_width=1.5,
            border_color="#34D399",
            text_color="#FFFFFF",
            corner_radius=12,
            height=46,
            command=self.start_session
        )
        self.btn_start.pack(side="left", padx=18, pady=14)

        self.btn_pause = ctk.CTkButton(
            control_bar,
            text=" ⏸   PAUSE ",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            fg_color="#D97706",
            hover_color="#F59E0B",
            border_width=1.5,
            border_color="#FBBF24",
            text_color="#FFFFFF",
            corner_radius=12,
            height=46,
            state="disabled",
            command=self.toggle_pause
        )
        self.btn_pause.pack(side="left", padx=(0, 12), pady=14)

        self.btn_stop = ctk.CTkButton(
            control_bar,
            text=" ⏹   STOP SESSION ",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            fg_color="#DC2626",
            hover_color="#EF4444",
            border_width=1.5,
            border_color="#F87171",
            text_color="#FFFFFF",
            corner_radius=12,
            height=46,
            state="disabled",
            command=self.stop_session
        )
        self.btn_stop.pack(side="left", padx=(0, 12), pady=14)

        # Test Mode Selector Widget
        test_frame = ctk.CTkFrame(control_bar, fg_color="transparent")
        test_frame.pack(side="right", padx=18, pady=14)

        lbl_test = ctk.CTkLabel(test_frame, text="🧪 Test Mode:", font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"), text_color="#64748B")
        lbl_test.pack(side="left", padx=(0, 8))

        self.var_test_scenario = ctk.StringVar(value="Normal Camera")
        cb_test = ctk.CTkComboBox(
            test_frame,
            values=["Normal Camera", "Simulate Phone", "Simulate Drowsy", "Simulate Look Away", "Simulate Absent"],
            variable=self.var_test_scenario,
            width=165,
            fg_color="#F8FAFC",
            border_width=1.5,
            border_color="#2563EB",
            button_color="#E2E8F0",
            button_hover_color="#2563EB",
            text_color="#0F172A",
            dropdown_fg_color="#FFFFFF",
            dropdown_hover_color="#F1F5F9",
            dropdown_text_color="#0F172A",
            command=self.on_test_mode_changed
        )
        cb_test.pack(side="left")

    def _create_glowing_card(self, parent, title: str, default_val: str, text_color: str, bg_color: str, border_color: str):
        card = ctk.CTkFrame(parent, fg_color=bg_color, corner_radius=12, border_width=1.5, border_color=border_color)
        card.pack(fill="x", padx=18, pady=6)

        lbl_t = ctk.CTkLabel(card, text=title, font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"), text_color="#64748B")
        lbl_t.pack(anchor="w", padx=14, pady=(8, 2))

        lbl_v = ctk.CTkLabel(card, text=default_val, font=ctk.CTkFont(family="Segoe UI", size=24, weight="bold"), text_color=text_color)
        lbl_v.pack(anchor="w", padx=14, pady=(0, 8))

        return card, lbl_v

    def _create_grid_row(self, parent, label_text: str, default_val: str, color: str, bg_badge="#ECFDF5", border_badge="#10B981") -> ctk.CTkLabel:
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", padx=14, pady=6)

        lbl_k = ctk.CTkLabel(row, text=label_text, font=ctk.CTkFont(family="Segoe UI", size=12), text_color="#64748B")
        lbl_k.pack(side="left")

        lbl_v = ctk.CTkLabel(row, text=f" {default_val} ", font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"), text_color=color, fg_color=bg_badge, corner_radius=6)
        lbl_v.pack(side="right")

        return lbl_v

    def start_session(self):
        """Starts study session and initiates GUI frame refresh loop."""
        test_mode, scenario = self._get_test_mode_params()

        if self.session_mgr.start_session(test_mode=test_mode, test_scenario=scenario):
            self.btn_start.configure(state="disabled", fg_color="#E2E8F0", border_color="#CBD5E1", text_color="#94A3B8")
            self.btn_pause.configure(state="normal", text=" ⏸   PAUSE ", fg_color="#D97706", border_color="#FBBF24", text_color="#FFFFFF")
            self.btn_stop.configure(state="normal", fg_color="#DC2626", border_color="#F87171", text_color="#FFFFFF")

            self._update_loop()

    def toggle_pause(self):
        """Toggles between paused and running states."""
        if self.session_mgr.state == SessionManager.STATE_RUNNING:
            self.session_mgr.pause_session()
            self.btn_pause.configure(text=" ▶   RESUME ", fg_color="#059669", border_color="#34D399", text_color="#FFFFFF")
        elif self.session_mgr.state == SessionManager.STATE_PAUSED:
            self.session_mgr.resume_session()
            self.btn_pause.configure(text=" ⏸   PAUSE ", fg_color="#D97706", border_color="#FBBF24", text_color="#FFFFFF")

    def stop_session(self):
        """Stops study session, cancels refresh loop, and presents visual report window."""
        if self.after_id:
            self.after_cancel(self.after_id)
            self.after_id = None

        summary = self.session_mgr.stop_session()

        self.btn_start.configure(state="normal", fg_color="#059669", border_color="#34D399", text_color="#FFFFFF")
        self.btn_pause.configure(state="disabled", text=" ⏸   PAUSE ", fg_color="#E2E8F0", border_color="#CBD5E1", text_color="#94A3B8")
        self.btn_stop.configure(state="disabled", fg_color="#E2E8F0", border_color="#CBD5E1", text_color="#94A3B8")
        self.lbl_camera.configure(image=None, text="📷  Session Ended.\nReport generated.", text_color="#64748B")

        if summary:
            # Fetch full events list from database
            session_id = summary.get("session_id")
            events = self.session_mgr.db_mgr.get_session_events(session_id) if session_id else []
            SessionReportWindow(self, summary, events)

    def on_test_mode_changed(self, choice: str):
        """Updates camera stream test mode setting on the fly."""
        test_mode, scenario = self._get_test_mode_params()
        self.session_mgr.camera.set_test_mode(test_mode, scenario)

    def _get_test_mode_params(self):
        choice = self.var_test_scenario.get()
        if choice == "Normal Camera":
            return False, "normal"
        elif choice == "Simulate Phone":
            return True, "phone"
        elif choice == "Simulate Drowsy":
            return True, "drowsy"
        elif choice == "Simulate Look Away":
            return True, "looking_away"
        elif choice == "Simulate Absent":
            return True, "absent"
        return False, "normal"

    def _update_loop(self):
        """Per-frame UI update timer callback (approx 30 FPS)."""
        if self.session_mgr.state != SessionManager.STATE_STOPPED:
            ret, frame, telemetry = self.session_mgr.process_frame()

            if ret and frame is not None:
                # Convert BGR frame to RGB ImageTk
                h, w, _ = frame.shape
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                img = Image.fromarray(rgb_frame)
                img_tk = ImageTk.PhotoImage(image=img)

                self.lbl_camera.configure(image=img_tk, text="")
                self.lbl_camera.image = img_tk

            # Update Telemetry Display
            self._update_telemetry_ui(telemetry)

            # Schedule next tick (~33ms = 30 FPS)
            self.after_id = self.after(33, self._update_loop)

    def _update_telemetry_ui(self, t: Dict[str, Any]):
        self.card_timer_val.configure(text=t.get("session_time_str", "00:00:00"))

        score = t.get("focus_score", 100.0)
        score_color = "#059669" if score >= 80 else ("#D97706" if score >= 60 else "#DC2626")
        self.card_score_val.configure(text=f"{score:.0f} / 100", text_color=score_color)

        face_det = t.get("face_detected", False)
        self.lbl_face_status.configure(
            text=" Detected " if face_det else " Absent ",
            text_color="#059669" if face_det else "#DC2626",
            fg_color="#ECFDF5" if face_det else "#FEF2F2"
        )

        ear_val = t.get("ear", 0.0)
        eyes_closed = t.get("eyes_closed", False)
        drowsy = t.get("drowsy", False)
        eyes_str = "Drowsy" if drowsy else ("Closed" if eyes_closed else "Open")
        eyes_col = "#DC2626" if (drowsy or eyes_closed) else "#059669"
        eyes_bg = "#FEF2F2" if (drowsy or eyes_closed) else "#ECFDF5"
        self.lbl_eye_status.configure(
            text=f" {eyes_str} (EAR {ear_val:.2f}) ",
            text_color=eyes_col,
            fg_color=eyes_bg
        )

        att = t.get("attention", "FOCUSED")
        att_col = "#059669" if "FOCUSED" in att else "#DC2626"
        att_bg = "#ECFDF5" if "FOCUSED" in att else "#FEF2F2"
        self.lbl_attention_status.configure(
            text=f" {att} ",
            text_color=att_col,
            fg_color=att_bg
        )

        phone = t.get("phone_detected", False)
        self.lbl_phone_status.configure(
            text=" Detected " if phone else " Not Detected ",
            text_color="#DC2626" if phone else "#059669",
            fg_color="#FEF2F2" if phone else "#ECFDF5"
        )

        active_alert = t.get("active_alert")
        if active_alert:
            self.warn_box.configure(fg_color="#FEF2F2", border_color="#EF4444")
            self.lbl_warning.configure(text=f"🚨  {active_alert}", text_color="#DC2626")
        elif t.get("state") == SessionManager.STATE_PAUSED:
            self.warn_box.configure(fg_color="#FFFBEB", border_color="#F59E0B")
            self.lbl_warning.configure(text="⏸  SESSION PAUSED", text_color="#D97706")
        else:
            self.warn_box.configure(fg_color="#ECFDF5", border_color="#10B981")
            self.lbl_warning.configure(text="⚡  STUDYING / FOCUSED", text_color="#059669")
