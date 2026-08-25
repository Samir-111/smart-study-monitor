import os
import customtkinter as ctk
from tkinter import filedialog, messagebox, simpledialog
from config.settings_manager import SettingsManager
from utils.alerts import (
    VoiceAlertManager,
    get_available_sounds,
    import_sound_file,
    delete_sound_file,
    rename_sound_file
)
from utils.logger import get_logger

logger = get_logger()

ACTIONS = [
    ("drowsiness", "😴 Eye Closure (>3s)"),
    ("phone", "📱 Mobile Phone Usage"),
    ("looking_away", "👁️ Looking Away (Not on Book)"),
    ("absence", "🧍 Student Absent / Missing")
]


class SettingsWindow(ctk.CTkFrame):
    """Configuration settings editor panel with comprehensive Sound Effects Manager."""

    def __init__(self, parent, settings_manager: SettingsManager, on_save_callback=None):
        super().__init__(parent, fg_color="#F1F5F9")
        self.settings_mgr = settings_manager
        self.on_save_callback = on_save_callback

        s = self.settings_mgr.settings
        self.temp_voice_mgr = VoiceAlertManager(
            enabled=True,
            cooldown_sec=0.0,
            volume=float(s.get("voice_volume", 0.8))
        )

        # Action-specific variables map
        self.vars_action = {}
        for key, label in ACTIONS:
            audio_mode = s.get(f"{key}_audio_mode", "file")
            mode_str = "Custom Audio File" if audio_mode == "file" else "Text-To-Speech Voice"

            self.vars_action[key] = {
                "screen_msg": ctk.StringVar(value=s.get(f"{key}_screen_msg", "")),
                "voice_prompt": ctk.StringVar(value=s.get(f"{key}_voice_prompt", "")),
                "audio_mode_str": ctk.StringVar(value=mode_str),
                "audio_file": ctk.StringVar(value=s.get(f"{key}_audio_file", f"assets/sounds/{key}.wav"))
            }

        self.current_action_key = "drowsiness"
        self.action_edit_box = None

        self._build_ui()

    def _build_ui(self):
        # Header White Glass Card
        header_frame = ctk.CTkFrame(self, fg_color="#FFFFFF", corner_radius=14, border_width=1.5, border_color="#CBD5E1")
        header_frame.pack(fill="x", padx=24, pady=(24, 12))

        lbl_title = ctk.CTkLabel(
            header_frame,
            text="⚙️  DETECTION & SYSTEM CONFIGURATION",
            font=ctk.CTkFont(family="Segoe UI", size=16, weight="bold"),
            text_color="#0F172A"
        )
        lbl_title.pack(side="left", padx=20, pady=16)

        # Scrollable Settings White Glass Container
        scroll_container = ctk.CTkScrollableFrame(self, fg_color="#FFFFFF", corner_radius=14, border_width=1.5, border_color="#CBD5E1")
        scroll_container.pack(fill="both", expand=True, padx=24, pady=(0, 24))

        s = self.settings_mgr.settings

        # Section 1: Camera & Video Feed
        self._add_section_header(scroll_container, "1. Camera & Video Stream")

        self.var_camera_idx = ctk.StringVar(value=str(s.get("camera_index", 0)))
        self._add_combobox_row(scroll_container, "Webcam Device Index:", self.var_camera_idx, ["0", "1", "2"])

        self.var_fps = ctk.StringVar(value=str(s.get("detection_fps", 30)))
        self._add_combobox_row(scroll_container, "Target Processing FPS:", self.var_fps, ["15", "30", "60"])

        # Section 2: Eye & Drowsiness Monitoring
        self._add_section_header(scroll_container, "2. Eye & Drowsiness Thresholds")

        self.var_ear = ctk.DoubleVar(value=s.get("ear_threshold", 0.24))
        self._add_slider_row(scroll_container, "Eye Aspect Ratio (EAR) Threshold:", self.var_ear, 0.15, 0.35, "%.2f")

        self.var_drowsy_dur = ctk.DoubleVar(value=s.get("drowsiness_duration_sec", 3.0))
        self._add_slider_row(scroll_container, "Eye Closure Alert Duration (seconds):", self.var_drowsy_dur, 1.0, 5.0, "%.1fs")

        # Section 3: Head Pose & Attention
        self._add_section_header(scroll_container, "3. Head Pose & Attention")

        self.var_look_dur = ctk.DoubleVar(value=s.get("looking_away_duration_sec", 2.0))
        self._add_slider_row(scroll_container, "Looking Away Alert Trigger Duration (sec):", self.var_look_dur, 1.0, 5.0, "%.1fs")

        self.var_head_yaw = ctk.DoubleVar(value=s.get("head_yaw_threshold", 20.0))
        self._add_slider_row(scroll_container, "Head Rotation Yaw Angle Threshold (deg):", self.var_head_yaw, 15.0, 45.0, "%.0f deg")

        # Section 4: Mobile Phone Detection
        self._add_section_header(scroll_container, "4. Mobile Phone Detection (YOLO)")

        self.var_phone_conf = ctk.DoubleVar(value=s.get("phone_confidence_threshold", 0.45))
        self._add_slider_row(scroll_container, "Phone Detection Confidence Threshold:", self.var_phone_conf, 0.20, 0.90, "%.2f")

        self.var_phone_frames = ctk.IntVar(value=s.get("phone_consecutive_frames", 4))
        self._add_slider_row(scroll_container, "Consecutive Frame Confirmation Count:", self.var_phone_frames, 2, 10, "%d frames")

        # Section 5: Sound Effects Manager & Audio Configuration
        self._add_section_header(scroll_container, "5. Sound Effects Manager & Audio Alerts")

        # Master Enable Toggle
        self.var_voice_enabled = ctk.BooleanVar(value=s.get("voice_alerts_enabled", True))
        switch_row = ctk.CTkFrame(scroll_container, fg_color="#0f172a", corner_radius=6)
        switch_row.pack(fill="x", padx=15, pady=5)

        lbl_sw = ctk.CTkLabel(switch_row, text="Enable Audio Alerts Globally:", font=ctk.CTkFont(size=12, weight="bold"))
        lbl_sw.pack(side="left", padx=10, pady=8)

        sw_voice = ctk.CTkSwitch(
            switch_row, text="", variable=self.var_voice_enabled,
            progress_color="#38bdf8"
        )
        sw_voice.pack(side="right", padx=10, pady=8)

        # Continuous Looping Toggle
        self.var_continuous_enabled = ctk.BooleanVar(value=s.get("continuous_alerts_enabled", True))
        cont_row = ctk.CTkFrame(scroll_container, fg_color="#0f172a", corner_radius=6)
        cont_row.pack(fill="x", padx=15, pady=5)

        lbl_cont = ctk.CTkLabel(cont_row, text="Loop Sound Alert Continuously Until Student Corrects Posture/Wakes Up:", font=ctk.CTkFont(size=12, weight="bold"))
        lbl_cont.pack(side="left", padx=10, pady=8)

        sw_cont = ctk.CTkSwitch(
            cont_row, text="", variable=self.var_continuous_enabled,
            progress_color="#38bdf8"
        )
        sw_cont.pack(side="right", padx=10, pady=8)

        # Audio Volume Control
        self.var_voice_volume = ctk.DoubleVar(value=float(s.get("voice_volume", 0.8)))
        self._add_slider_row(scroll_container, "System Alert Master Volume:", self.var_voice_volume, 0.0, 1.0, "%.0f%%", is_percent=True)

        # Voice Cooldown Duration
        self.var_voice_cooldown = ctk.DoubleVar(value=float(s.get("voice_cooldown_sec", 4.0)))
        self._add_slider_row(scroll_container, "Alert Cooldown Duration (seconds):", self.var_voice_cooldown, 1.0, 10.0, "%.1fs")

        # Sound Library Card Frame
        lib_box = ctk.CTkFrame(scroll_container, fg_color="#0f172a", corner_radius=8)
        lib_box.pack(fill="x", padx=15, pady=10)

        lib_header_row = ctk.CTkFrame(lib_box, fg_color="transparent")
        lib_header_row.pack(fill="x", padx=15, pady=(12, 5))

        lbl_lib_title = ctk.CTkLabel(
            lib_header_row,
            text="🎵 System Sound Effects Library (assets/sounds)",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="#38bdf8"
        )
        lbl_lib_title.pack(side="left")

        btn_import_sound = ctk.CTkButton(
            lib_header_row,
            text="➕ Import / Add Custom Sound File...",
            fg_color="#10b981",
            hover_color="#059669",
            font=ctk.CTkFont(size=12, weight="bold"),
            command=self._import_custom_sound
        )
        btn_import_sound.pack(side="right")

        # Library items container frame
        self.sound_lib_list_frame = ctk.CTkFrame(lib_box, fg_color="#1e293b", corner_radius=6)
        self.sound_lib_list_frame.pack(fill="x", padx=15, pady=(5, 12))

        # Render sound files list
        self._refresh_sound_library_list()

        # Action Selection Dropdown
        action_selector_row = ctk.CTkFrame(scroll_container, fg_color="#0f172a", corner_radius=6)
        action_selector_row.pack(fill="x", padx=15, pady=(15, 5))

        lbl_act = ctk.CTkLabel(action_selector_row, text="Configure Audio Alert For Distraction Action:", font=ctk.CTkFont(size=12, weight="bold"))
        lbl_act.pack(side="left", padx=10, pady=8)

        labels = [label for _, label in ACTIONS]
        self.var_selected_action_label = ctk.StringVar(value=labels[0])

        cb_action = ctk.CTkComboBox(
            action_selector_row,
            values=labels,
            variable=self.var_selected_action_label,
            width=280,
            command=self._on_action_selection_changed
        )
        cb_action.pack(side="right", padx=10, pady=8)

        # Active Action Settings Frame
        self.action_edit_box = ctk.CTkFrame(scroll_container, fg_color="#0f172a", corner_radius=8)
        self.action_edit_box.pack(fill="x", padx=15, pady=10)

        # Screen Alert Message
        self.active_var_screen_msg = ctk.StringVar()
        self._add_entry_row(self.action_edit_box, "Screen Warning Banner Text:", self.active_var_screen_msg)

        # Voice Speech Text
        self.active_var_voice_prompt = ctk.StringVar()
        self._add_entry_row(self.action_edit_box, "TTS Voice Text Prompt:", self.active_var_voice_prompt)

        # Audio Output Mode
        self.active_var_audio_mode_str = ctk.StringVar()
        self._add_combobox_row(self.action_edit_box, "Alert Audio Source Mode:", self.active_var_audio_mode_str, ["Custom Audio File", "Text-To-Speech Voice"])

        # Quick Sound Selector Dropdown
        file_select_row = ctk.CTkFrame(self.action_edit_box, fg_color="#1e293b", corner_radius=6)
        file_select_row.pack(fill="x", padx=15, pady=5)

        lbl_quick = ctk.CTkLabel(file_select_row, text="Select Library Audio Sound:", font=ctk.CTkFont(size=12))
        lbl_quick.pack(side="left", padx=10, pady=8)

        self.var_library_sound_choice = ctk.StringVar()
        self.cb_library_sounds = ctk.CTkComboBox(
            file_select_row,
            values=self._get_sound_filenames_list(),
            variable=self.var_library_sound_choice,
            width=220,
            command=self._on_library_sound_selected
        )
        self.cb_library_sounds.pack(side="left", padx=5, pady=8)

        btn_browse = ctk.CTkButton(
            file_select_row, text="Browse File...", width=90, fg_color="#334155", hover_color="#475569",
            command=self._browse_audio_file
        )
        btn_browse.pack(side="right", padx=10, pady=8)

        # Audio File Path entry
        file_path_row = ctk.CTkFrame(self.action_edit_box, fg_color="#1e293b", corner_radius=6)
        file_path_row.pack(fill="x", padx=15, pady=5)

        lbl_file = ctk.CTkLabel(file_path_row, text="Audio File Relative Path:", font=ctk.CTkFont(size=12))
        lbl_file.pack(side="left", padx=10, pady=8)

        self.active_var_audio_file = ctk.StringVar()
        entry_file = ctk.CTkEntry(file_path_row, textvariable=self.active_var_audio_file, width=280)
        entry_file.pack(side="right", fill="x", expand=True, padx=10, pady=8)

        # Test Sound Button Row
        test_row = ctk.CTkFrame(self.action_edit_box, fg_color="transparent")
        test_row.pack(fill="x", padx=15, pady=8)

        btn_test_audio = ctk.CTkButton(
            test_row,
            text="🔊 Test Audio / Voice Playback for Selected Action",
            fg_color="#0284c7",
            hover_color="#0369a1",
            font=ctk.CTkFont(size=12, weight="bold"),
            command=self._test_audio_playback
        )
        btn_test_audio.pack(side="left")

        # Load initial action values into active UI controls
        self._sync_active_action_fields("drowsiness")

        # Bottom Action Buttons
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=24, pady=16)

        btn_reset = ctk.CTkButton(
            btn_frame,
            text=" 🔄  Reset to Defaults ",
            height=42,
            corner_radius=10,
            fg_color="#F1F5F9",
            border_width=1.5,
            border_color="#CBD5E1",
            text_color="#64748B",
            hover_color="#E2E8F0",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            command=self.reset_defaults
        )
        btn_reset.pack(side="left")

        btn_save = ctk.CTkButton(
            btn_frame,
            text=" 💾  Save Settings ",
            height=42,
            corner_radius=10,
            fg_color="#2563EB",
            hover_color="#1D4ED8",
            text_color="#FFFFFF",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            command=self.save_settings
        )
        btn_save.pack(side="right")

    def _get_sound_filenames_list(self) -> list[str]:
        sounds = get_available_sounds()
        return [s["filename"] for s in sounds] if sounds else ["(No sounds available)"]

    def _refresh_sound_library_list(self):
        """Re-renders sound files list inside sound_lib_list_frame."""
        for w in self.sound_lib_list_frame.winfo_children():
            w.destroy()

        sounds = get_available_sounds()
        if not sounds:
            lbl_empty = ctk.CTkLabel(
                self.sound_lib_list_frame,
                text="No sound files found in assets/sounds/. Click 'Import / Add Custom Sound File' to upload audio.",
                text_color="#94a3b8",
                font=ctk.CTkFont(size=12)
            )
            lbl_empty.pack(padx=15, pady=12)
            return

        for s in sounds:
            row = ctk.CTkFrame(self.sound_lib_list_frame, fg_color="#F8FAFC", corner_radius=8, border_width=1, border_color="#E2E8F0")
            row.pack(fill="x", padx=8, pady=4)

            lbl_name = ctk.CTkLabel(
                row,
                text=f"🎵 {s['filename']} ({s['size_kb']} KB)",
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color="#0F172A"
            )
            lbl_name.pack(side="left", padx=10, pady=6)

            # Button container
            btns_sub = ctk.CTkFrame(row, fg_color="transparent")
            btns_sub.pack(side="right", padx=5, pady=4)

            btn_play = ctk.CTkButton(
                btns_sub,
                text="🔊 Play",
                width=65,
                height=26,
                fg_color="#0284c7",
                hover_color="#0369a1",
                font=ctk.CTkFont(size=11),
                command=lambda p=s["rel_path"]: self._play_sound_file_direct(p)
            )
            btn_play.pack(side="left", padx=3)

            btn_rename = ctk.CTkButton(
                btns_sub,
                text="✏️ Rename",
                width=75,
                height=26,
                fg_color="#334155",
                hover_color="#475569",
                font=ctk.CTkFont(size=11),
                command=lambda fn=s["filename"]: self._rename_sound_prompt(fn)
            )
            btn_rename.pack(side="left", padx=3)

            btn_del = ctk.CTkButton(
                btns_sub,
                text="🗑️ Delete",
                width=70,
                height=26,
                fg_color="#991b1b",
                hover_color="#7f1d1d",
                font=ctk.CTkFont(size=11),
                command=lambda p=s["rel_path"], fn=s["filename"]: self._delete_sound_prompt(p, fn)
            )
            btn_del.pack(side="left", padx=3)

    def _import_custom_sound(self):
        file_path = filedialog.askopenfilename(
            title="Select Audio File to Add to Library",
            filetypes=[("Supported Audio Files", "*.wav *.mp3 *.ogg *.flac *.aac"), ("All Files", "*.*")]
        )
        if file_path:
            try:
                rel_path = import_sound_file(file_path)
                messagebox.showinfo("Sound Imported", f"Successfully imported sound file:\n{rel_path}")
                self._refresh_sound_library_list()
                self._update_library_combo_values()
            except Exception as e:
                messagebox.showerror("Import Error", f"Failed to import audio file:\n{e}")

    def _play_sound_file_direct(self, rel_path: str):
        self.temp_voice_mgr.set_volume(self.var_voice_volume.get())
        self.temp_voice_mgr.test_play(
            text="Test sound playback",
            audio_file=rel_path,
            audio_mode="file"
        )

    def _rename_sound_prompt(self, old_filename: str):
        new_name = simpledialog.askstring(
            "Rename Sound File",
            f"Enter new name for sound file '{old_filename}':",
            initialvalue=os.path.splitext(old_filename)[0]
        )
        if new_name and new_name.strip():
            try:
                new_rel = rename_sound_file(old_filename, new_name.strip())
                # Update references if any action had old file
                old_rel = f"assets/sounds/{old_filename}"
                for k, d in self.vars_action.items():
                    if d["audio_file"].get() == old_rel:
                        d["audio_file"].set(new_rel)
                if self.active_var_audio_file.get() == old_rel:
                    self.active_var_audio_file.set(new_rel)

                self._refresh_sound_library_list()
                self._update_library_combo_values()
                messagebox.showinfo("Renamed", f"Sound file renamed to {new_rel}")
            except Exception as e:
                messagebox.showerror("Rename Error", f"Failed to rename sound file:\n{e}")

    def _delete_sound_prompt(self, rel_path: str, filename: str):
        confirm = messagebox.askyesno(
            "Delete Sound File",
            f"Are you sure you want to delete '{filename}' from assets/sounds/?\nThis action cannot be undone.\n(Note: The distraction alert action will remain fully active using Text-To-Speech voice alert)."
        )
        if confirm:
            if delete_sound_file(rel_path):
                # Clear references in vars_action so if an action used this file, it gracefully reverts to TTS
                for k, d in self.vars_action.items():
                    if d["audio_file"].get() == rel_path or os.path.basename(d["audio_file"].get()) == filename:
                        d["audio_file"].set("")
                        d["audio_mode_str"].set("Text-To-Speech Voice")
                if self.active_var_audio_file.get() == rel_path or os.path.basename(self.active_var_audio_file.get()) == filename:
                    self.active_var_audio_file.set("")
                    self.active_var_audio_mode_str.set("Text-To-Speech Voice")

                self._refresh_sound_library_list()
                self._update_library_combo_values()

    def _update_library_combo_values(self):
        sounds = self._get_sound_filenames_list()
        self.cb_library_sounds.configure(values=sounds)

    def _on_library_sound_selected(self, choice_filename: str):
        if choice_filename and choice_filename != "(No sounds available)":
            rel_path = f"assets/sounds/{choice_filename}"
            self.active_var_audio_file.set(rel_path)
            self.active_var_audio_mode_str.set("Custom Audio File")

    def _sync_active_action_fields(self, target_key: str):
        """Copies values from self.vars_action[target_key] into active UI fields."""
        self.current_action_key = target_key
        d = self.vars_action[target_key]
        self.active_var_screen_msg.set(d["screen_msg"].get())
        self.active_var_voice_prompt.set(d["voice_prompt"].get())
        self.active_var_audio_mode_str.set(d["audio_mode_str"].get())
        self.active_var_audio_file.set(d["audio_file"].get())

        current_file = os.path.basename(d["audio_file"].get())
        self.var_library_sound_choice.set(current_file)

    def _flush_active_action_fields(self):
        """Flushes active UI fields back into self.vars_action[self.current_action_key]."""
        d = self.vars_action[self.current_action_key]
        d["screen_msg"].set(self.active_var_screen_msg.get())
        d["voice_prompt"].set(self.active_var_voice_prompt.get())
        d["audio_mode_str"].set(self.active_var_audio_mode_str.get())
        d["audio_file"].set(self.active_var_audio_file.get())

    def _on_action_selection_changed(self, choice_label: str):
        self._flush_active_action_fields()
        target_key = "drowsiness"
        for key, label in ACTIONS:
            if label == choice_label:
                target_key = key
                break
        self._sync_active_action_fields(target_key)

    def _add_section_header(self, parent, text: str):
        lbl = ctk.CTkLabel(parent, text=text, font=ctk.CTkFont(size=14, weight="bold"), text_color="#38bdf8")
        lbl.pack(anchor="w", padx=15, pady=(15, 5))

    def _add_combobox_row(self, parent, label_text: str, var: ctk.StringVar, values: list):
        is_action_box = hasattr(self, 'action_edit_box') and self.action_edit_box is not None and parent == self.action_edit_box
        row = ctk.CTkFrame(parent, fg_color="#1e293b" if is_action_box else "#0f172a", corner_radius=6)
        row.pack(fill="x", padx=15, pady=5)

        lbl = ctk.CTkLabel(row, text=label_text, font=ctk.CTkFont(size=12))
        lbl.pack(side="left", padx=10, pady=8)

        cb = ctk.CTkComboBox(row, values=values, variable=var, width=180)
        cb.pack(side="right", padx=10, pady=8)

    def _add_entry_row(self, parent, label_text: str, var: ctk.StringVar):
        is_action_box = hasattr(self, 'action_edit_box') and self.action_edit_box is not None and parent == self.action_edit_box
        row = ctk.CTkFrame(parent, fg_color="#1e293b" if is_action_box else "#0f172a", corner_radius=6)
        row.pack(fill="x", padx=15, pady=5)

        lbl = ctk.CTkLabel(row, text=label_text, font=ctk.CTkFont(size=12))
        lbl.pack(side="left", padx=10, pady=8)

        entry = ctk.CTkEntry(row, textvariable=var, width=280)
        entry.pack(side="right", padx=10, pady=8)

    def _add_slider_row(self, parent, label_text: str, var, from_val: float, to_val: float, fmt_str: str, is_percent: bool = False):
        row = ctk.CTkFrame(parent, fg_color="#0f172a", corner_radius=6)
        row.pack(fill="x", padx=15, pady=5)

        lbl = ctk.CTkLabel(row, text=label_text, font=ctk.CTkFont(size=12))
        lbl.pack(side="left", padx=10, pady=8)

        disp_val = (var.get() * 100) if is_percent else var.get()
        val_lbl = ctk.CTkLabel(row, text=fmt_str % disp_val, font=ctk.CTkFont(size=12, weight="bold"), width=65)
        val_lbl.pack(side="right", padx=10, pady=8)

        def on_slide(val):
            v_disp = (val * 100) if is_percent else val
            val_lbl.configure(text=fmt_str % v_disp)

        slider = ctk.CTkSlider(
            row, from_=from_val, to=to_val, variable=var,
            command=on_slide, progress_color="#38bdf8"
        )
        slider.pack(side="right", fill="x", expand=True, padx=10, pady=8)

    def _browse_audio_file(self):
        sounds_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "sounds")
        file_path = filedialog.askopenfilename(
            title=f"Select Custom Audio File for {self.current_action_key}",
            initialdir=sounds_dir if os.path.exists(sounds_dir) else None,
            filetypes=[("Audio Files", "*.mp3 *.wav *.ogg *.flac *.aac"), ("All Files", "*.*")]
        )
        if file_path:
            # If selected file is outside assets/sounds, offer to import it
            if not file_path.replace("\\", "/").startswith(sounds_dir.replace("\\", "/")):
                import_confirm = messagebox.askyesno("Import Sound", "Do you want to import and copy this sound file into assets/sounds/?")
                if import_confirm:
                    try:
                        file_path = import_sound_file(file_path)
                        self._refresh_sound_library_list()
                        self._update_library_combo_values()
                    except Exception as e:
                        logger.error(f"Failed sound import: {e}")

            self.active_var_audio_file.set(file_path)
            self.active_var_audio_mode_str.set("Custom Audio File")

    def _test_audio_playback(self):
        audio_mode = "file" if self.active_var_audio_mode_str.get() == "Custom Audio File" else "tts"
        self.temp_voice_mgr.set_volume(self.var_voice_volume.get())
        self.temp_voice_mgr.test_play(
            text=self.active_var_voice_prompt.get(),
            audio_file=self.active_var_audio_file.get(),
            audio_mode=audio_mode
        )

    def save_settings(self):
        """Saves values to SettingsManager."""
        self._flush_active_action_fields()

        new_dict = {
            "camera_index": int(self.var_camera_idx.get()),
            "detection_fps": int(self.var_fps.get()),
            "ear_threshold": float(self.var_ear.get()),
            "drowsiness_duration_sec": float(self.var_drowsy_dur.get()),
            "looking_away_duration_sec": float(self.var_look_dur.get()),
            "head_yaw_threshold": float(self.var_head_yaw.get()),
            "phone_confidence_threshold": float(self.var_phone_conf.get()),
            "phone_consecutive_frames": int(self.var_phone_frames.get()),
            "voice_alerts_enabled": bool(self.var_voice_enabled.get()),
            "continuous_alerts_enabled": bool(self.var_continuous_enabled.get()),
            "voice_volume": float(self.var_voice_volume.get()),
            "voice_cooldown_sec": float(self.var_voice_cooldown.get())
        }

        for key, _ in ACTIONS:
            d = self.vars_action[key]
            audio_mode = "file" if d["audio_mode_str"].get() == "Custom Audio File" else "tts"
            new_dict[f"{key}_screen_msg"] = str(d["screen_msg"].get())
            new_dict[f"{key}_voice_prompt"] = str(d["voice_prompt"].get())
            new_dict[f"{key}_audio_mode"] = audio_mode
            new_dict[f"{key}_audio_file"] = str(d["audio_file"].get())

        self.settings_mgr.save_settings(new_dict)
        if self.on_save_callback:
            self.on_save_callback()

    def reset_defaults(self):
        """Resets settings to defaults."""
        self.settings_mgr.reset_to_defaults()
        s = self.settings_mgr.settings

        self.var_camera_idx.set(str(s["camera_index"]))
        self.var_fps.set(str(s["detection_fps"]))
        self.var_ear.set(s["ear_threshold"])
        self.var_drowsy_dur.set(s["drowsiness_duration_sec"])
        self.var_look_dur.set(s["looking_away_duration_sec"])
        self.var_head_yaw.set(s["head_yaw_threshold"])
        self.var_phone_conf.set(s["phone_confidence_threshold"])
        self.var_phone_frames.set(s["phone_consecutive_frames"])
        self.var_voice_enabled.set(s["voice_alerts_enabled"])
        self.var_continuous_enabled.set(s.get("continuous_alerts_enabled", True))
        self.var_voice_volume.set(float(s.get("voice_volume", 0.8)))
        self.var_voice_cooldown.set(float(s.get("voice_cooldown_sec", 4.0)))

        for key, _ in ACTIONS:
            d = self.vars_action[key]
            d["screen_msg"].set(s.get(f"{key}_screen_msg", ""))
            d["voice_prompt"].set(s.get(f"{key}_voice_prompt", ""))
            d["audio_mode_str"].set("Custom Audio File" if s.get(f"{key}_audio_mode") == "file" else "Text-To-Speech Voice")
            d["audio_file"].set(s.get(f"{key}_audio_file", f"assets/sounds/{key}.wav"))

        self._refresh_sound_library_list()
        self._update_library_combo_values()
        self._sync_active_action_fields(self.current_action_key)

        if self.on_save_callback:
            self.on_save_callback()
