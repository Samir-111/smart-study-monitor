import streamlit as st
import cv2
import numpy as np
import time
from PIL import Image

from config.settings_manager import SettingsManager
from detection.face_detector import FaceMeshDetector
from detection.eye_monitor import EyeMonitor
from detection.head_pose import HeadPoseEstimator
from detection.phone_detector import PhoneDetector
from detection.absence_detector import StudentAbsenceDetector
from core.focus_score import FocusScoreCalculator
from utils.alerts import draw_hud_overlay

# Streamlit Page Config & Theme Initialization
st.set_page_config(
    page_title="StudyGuard - Smart Attention Monitor",
    page_icon="??",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Light Glassmorphism CSS Styling
st.markdown('''
<style>
    .stApp {
        background-color: #F1F5F9;
        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
    }
    .metric-card {
        background-color: #FFFFFF;
        border: 1.5px solid #CBD5E1;
        border-radius: 12px;
        padding: 16px;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);
        text-align: center;
    }
    .status-badge-focused {
        background-color: #ECFDF5;
        border: 1.5px solid #10B981;
        color: #059669;
        font-weight: bold;
        padding: 6px 12px;
        border-radius: 20px;
    }
    .status-badge-warning {
        background-color: #FEF2F2;
        border: 1.5px solid #EF4444;
        color: #DC2626;
        font-weight: bold;
        padding: 6px 12px;
        border-radius: 20px;
    }
</style>
''', unsafe_allow_html=True)

# Initialize System Settings & Detectors in Session State
@st.cache_resource
def load_detectors():
    settings_mgr = SettingsManager()
    face_det = FaceMeshDetector()
    eye_mon = EyeMonitor()
    head_pose = HeadPoseEstimator()
    phone_det = PhoneDetector()
    absence_det = StudentAbsenceDetector()
    focus_calc = FocusScoreCalculator()
    return settings_mgr, face_det, eye_mon, head_pose, phone_det, absence_det, focus_calc

settings_mgr, face_det, eye_mon, head_pose, phone_det, absence_det, focus_calc = load_detectors()

# Top Navigation Header Bar
st.markdown("## ?? StudyGuard - Smart Attention Monitor")
st.markdown("##### *Real-Time AI Student Attention & Drowsiness Telemetry System*")
st.markdown("---")

# Sidebar Configuration Controls
st.sidebar.header("?? Detector Settings")
ear_thresh = st.sidebar.slider("Eye Aspect Ratio (EAR) Threshold", 0.15, 0.35, 0.22, 0.01)
drowsy_sec = st.sidebar.slider("Drowsiness Duration (sec)", 1.0, 5.0, 3.0, 0.5)
yaw_thresh = st.sidebar.slider("Head Yaw Threshold (deg)", 10.0, 40.0, 20.0, 5.0)
phone_conf = st.sidebar.slider("Phone Detection Confidence", 0.25, 0.85, 0.45, 0.05)

eye_mon.update_settings(ear_threshold=ear_thresh, drowsiness_duration_sec=drowsy_sec)
head_pose.update_settings(yaw_threshold=yaw_thresh, pitch_threshold=15.0, looking_away_duration_sec=2.0)
phone_det.update_settings(confidence_threshold=phone_conf, consecutive_frames_required=2)

# Main Workspace Columns
col_cam, col_metrics = st.columns([1.2, 0.8])

with col_cam:
    st.subheader("?? Live Camera Feed & Snapshot Input")
    img_file_buffer = st.camera_input("Capture Camera Snapshot for AI Telemetry Analysis")

with col_metrics:
    st.subheader("?? Real-Time Attention Telemetry")
    
    if img_file_buffer is None:
        st.info("?? Click 'Take Photo' above to run live computer vision analysis!")
        st.metric("Focus Score", "100.0%", delta="EXCELLENT")
        st.metric("Eye Status", "READY", delta="OPEN")
        st.metric("Head Posture", "FOCUSED", delta="CENTERED")
        st.metric("Phone Status", "CLEAR", delta="NOT DETECTED")
    else:
        # Decode image buffer to OpenCV numpy array
        bytes_data = img_file_buffer.getvalue()
        cv2_img = cv2.imdecode(np.frombuffer(bytes_data, np.uint8), cv2.IMREAD_COLOR)

        # Step 1: Face Landmark Detection
        face_detected, landmarks_3d, landmarks_pixel = face_det.process(cv2_img)

        # Step 2: Student Absence Detection
        absence_res = absence_det.process(face_detected)

        # Step 3: Eye EAR & Drowsiness Monitoring
        eye_res = eye_mon.process(landmarks_pixel)

        # Step 4: 3D Head Pose & Reading Posture
        pose_res = head_pose.process(landmarks_pixel, cv2_img.shape)

        # Step 5: YOLO Cell Phone Detection
        phone_res = phone_det.process(cv2_img)

        # Telemetry Dictionary
        telemetry = {
            "state": "RUNNING",
            "session_time_str": "LIVE WEB",
            "total_duration_sec": 1.0,
            "face_detected": face_detected,
            "ear": eye_res.get("ear", 0.0),
            "eyes_closed": eye_res.get("eyes_closed", False),
            "drowsy": eye_res.get("drowsy", False),
            "attention": pose_res.get("direction", "FOCUSED"),
            "phone_detected": phone_res.get("phone_detected", False),
            "is_absent": absence_res.get("is_absent", False),
            "focus_score": 100.0,
            "active_alert": None,
            "event_counts": {}
        }

        # Check Active Distractions
        active_alert = None
        if phone_res.get("phone_detected"):
            active_alert = "PUT THE PHONE AWAY!"
            telemetry["focus_score"] -= 10.0
        elif eye_res.get("drowsy") or eye_res.get("eyes_closed"):
            active_alert = "WAKE UP / STAY ALERT!"
            telemetry["focus_score"] -= 8.0
        elif pose_res.get("direction") in ["LOOKING RIGHT", "LOOKING LEFT", "LOOKING UP"]:
            active_alert = f"LOOKING AWAY ({pose_res.get('direction')})"
            telemetry["focus_score"] -= 5.0
        elif absence_res.get("is_absent"):
            active_alert = "PLEASE RETURN TO YOUR STUDY"
            telemetry["focus_score"] -= 5.0

        telemetry["active_alert"] = active_alert

        # Render Metrics Cards
        st.metric("Focus Score", f"{telemetry['focus_score']:.1f}%", delta="EXCELLENT" if telemetry['focus_score'] > 85 else "NEEDS FOCUS")
        st.metric("Eye Aspect Ratio (EAR)", f"{telemetry['ear']:.3f}", delta="CLOSED" if telemetry['eyes_closed'] else "OPEN")
        st.metric("Head Posture", pose_res.get("direction", "FOCUSED"))
        st.metric("Phone Detection", "DETECTED ??" if phone_res.get("phone_detected") else "CLEAR ?")

        if active_alert:
            st.error(f"?? ALERT: {active_alert}")
        else:
            st.success("? STUDENT IS FOCUSED & STUDYING PROPERLY!")

        # Draw HUD overlays on annotated frame
        annotated_frame = draw_hud_overlay(cv2_img, telemetry)
        annotated_rgb = cv2.cvtColor(annotated_frame, cv2.COLOR_BGR2RGB)
        
        with col_cam:
            st.subheader("??? Processed Telemetry HUD Output")
            st.image(annotated_rgb, caption="Real-time Computer Vision HUD Telemetry", use_container_width=True)
