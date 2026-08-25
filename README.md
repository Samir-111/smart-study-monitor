# 🎓 StudyGuard - Smart Attention Monitor (`smart-study-monitor`)

An offline, computer-vision powered **Smart Study & Attention Monitor** built in Python. The application monitors a student during study sessions in real-time through a webcam, detecting drowsiness, looking-away behavior, mobile phone usage, and student absence, while providing instant continuous sound alerts and live focus telemetry.

---

## 🔄 How the System Works (System Workflow)

The system captures live webcam frames and processes them locally through 4 computer vision detectors every frame:

```text
                  ┌───────────────────────┐
                  │   Live Webcam Stream  │
                  └───────────┬───────────┘
                              │
                              ▼
        ┌───────────────────────────────────────────┐
        │    AI Computer Vision Detection Engine    │
        ├───────────────┬───────────────┬───────────┤
        │  Eye Monitor  │   Head Pose   │   YOLO    │
        │  (EAR < 0.22) │  (solvePnP)   │  (Phone)  │
        └───────┬───────┴───────┬───────┴─────┬─────┘
                │               │             │
                └───────────────┼─────────────┘
                                ▼
                ┌──────────────────────────────┐
                │ Focus Score & Event Manager  │
                └───────────────┬──────────────┘
                                │
        ┌───────────────────────┴───────────────────────┐
        ▼                                               ▼
┌──────────────────────────────┐     ┌───────────────────────────────────┐
│ Continuous Audio Alarm Loop  │     │ Light Mode Telemetry GUI Dashboard│
│ (Stops when student resumes) │     │ (Live Score, EAR, Action Buttons) │
└──────────────────────────────┘     └───────────────────────────────────┘
```

### Detection Rules:
1. **Drowsiness & Eye Closure (EAR)**: Measures Eye Aspect Ratio. If eyes remain closed for >3.0 seconds, continuous alarm triggers until eyes reopen.
2. **Head Pose & Reading Posture**: Uses 3D OpenCV `solvePnP` to estimate Pitch, Yaw, and Roll. Downward tilt (0° to 35°) is detected as valid **Reading/Study** posture, while turning left, right, or looking up triggers a focus alert after >2.0s.
3. **Mobile Phone Usage (YOLOv8)**: Detects cell phones in hand using YOLOv8 nano model with 4-frame debouncing to prevent false alarms.
4. **Student Absence & Covered Face**: Detects if the student leaves their seat or covers their face for >3.5 seconds.
5. **Instant Audio Silence**: All audio alarms immediately stop when the student pauses (`⏸`) or stops (`⏹`) the session.

---

## 🌟 Key Features

- 🎨 **Light Mode Glassmorphism UI**: Clean off-white canvas `#F1F5F9` with translucent white glass cards and glowing stat badges.
- 🔊 **Continuous Sound Alarms**: Alarm loops continuously until the student resumes studying.
- ⏸️ **Instant Audio Cancellation**: Instantly silences all sounds on session pause or stop.
- 🎵 **Sound Customization**: Support for importing, playing, and assigning custom `.wav` sounds in Settings.
- 🔒 **100% Offline & Private**: All video processing runs on your local CPU/GPU. No video frames leave your machine.
- 📊 **SQLite Analytics & Reports**: Automatically records session duration, focus scores, and distraction events in `study_monitor.db`.
- 🧪 **Interactive Test Mode**: Demo scenarios (Phone, Drowsiness, Look Away, Absence) without needing a webcam.

---

## 🚀 Quick Setup & How to Run

### 1. Clone & Setup Virtual Environment
Open your terminal inside the project directory:

```bash
# Create virtual environment
python -m venv .venv

# Activate virtual environment
# On Windows (PowerShell):
.venv\Scripts\activate
# On Linux/macOS:
source .venv/bin/activate
```

### 2. Install Required Packages
```bash
pip install -r requirements.txt
```

### 3. Download YOLO Model (One-Time Setup)
Run the script to download the lightweight `yolov8n.pt` model into `models/`:
```bash
python models/download_models.py
```

### 4. Run the Project! 🎓
```bash
python main.py
```

---

## 🎮 How to Use the Application

1. Click **Live Monitor** -> **START STUDY SESSION**.
2. Position yourself in front of the camera and begin studying.
3. If you get sleepy, look away, or pick up a phone, the system will issue visual and sound alerts.
4. When taking a break, click **PAUSE** (`⏸`) — all alarms silence immediately.
5. Click **STOP** (`⏹`) to finish your study session, record your score, and view post-session visual analytics.

---

## 📁 Clean File Structure

```text
smart-study-monitor/
├── main.py                     # App launcher & splash screen
├── config/
│   ├── settings.json           # Application settings JSON file
│   └── settings_manager.py     # Configuration loader & saver
├── core/
│   ├── session_manager.py      # Session lifecycle, timers & per-frame loop
│   ├── event_manager.py        # Distraction debouncing & audio trigger
│   ├── focus_score.py          # Real-time focus score algorithm
│   └── camera.py               # Threaded OpenCV camera stream with Test Mode
├── detection/
│   ├── eye_monitor.py          # Eye Aspect Ratio (EAR) & drowsiness timer
│   ├── head_pose.py            # 3D Head pose & reading posture detector
│   ├── phone_detector.py       # YOLOv8 cell phone detector
│   ├── absence_detector.py     # Student presence & covered face tracker
│   └── face_detector.py        # MediaPipe face mesh landmarks extractor
├── gui/
│   ├── dashboard.py            # Main Light Mode window & sidebar navigation
│   ├── monitoring_window.py    # Live camera view & telemetry HUD
│   ├── history_window.py       # Session history table & event logs
│   ├── report_window.py        # Summary report modal with visual charts
│   └── settings_window.py      # Settings & sound manager UI
├── database/
│   └── database.py             # SQLite database storage (study_monitor.db)
└── utils/
    ├── alerts.py               # Pygame audio alert manager & instant cancellation
    └── logger.py               # System logger
```

---

## 🧪 Running Unit Tests

Run the automated test suite to verify system stability:
```bash
python -m unittest discover -s tests -p "test_*.py"
```

---

## 📄 License & Attribution

Built for **College CS / AI-ML Project Demonstration**. Open-source under the MIT License.
