import streamlit as st
import cv2
import numpy as np
import time
import pandas as pd
import matplotlib.pyplot as plt
from PIL import Image

from config.settings_manager import SettingsManager
from detection.face_detector import FaceMeshDetector
from detection.eye_monitor import EyeMonitor
from detection.head_pose import HeadPoseEstimator
from detection.phone_detector import PhoneDetector
from detection.absence_detector import StudentAbsenceDetector
from core.focus_score import FocusScoreCalculator
from utils.alerts import draw_hud_overlay

# Streamlit Page Configuration
st.set_page_config(
    page_title="StudyGuard - Smart Attention Monitor",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Light Glassmorphism CSS Styling
st.markdown("""
<style>
    .stApp {
        background-color: #F1F5F9;
        font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
    }
    .main-header {
        background-color: #FFFFFF;
        padding: 20px;
        border-radius: 12px;
        border: 1.5px solid #E2E8F0;
        margin-bottom: 20px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.02);
    }
    .metric-card {
        background-color: #FFFFFF;
        border: 1.5px solid #CBD5E1;
        border-radius: 12px;
        padding: 16px;
        margin-bottom: 12px;
    }
    .stButton>button {
        border-radius: 8px;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)

# Session State Initialization
if 'session_active' not in st.session_state:
    st.session_state.session_active = False
if 'session_paused' not in st.session_state:
    st.session_state.session_paused = False
if 'start_time' not in st.session_state:
    st.session_state.start_time = 0
if 'focus_score' not in st.session_state:
    st.session_state.focus_score = 100.0

@st.cache_resource
def init_detectors():
    return (
        SettingsManager(),
        FaceMeshDetector(),
        EyeMonitor(),
        HeadPoseEstimator(),
        PhoneDetector(),
        StudentAbsenceDetector(),
        FocusScoreCalculator()
    )

settings_mgr, face_det, eye_mon, head_pose, phone_det, absence_det, focus_calc = init_detectors()

# Top Navigation Header Bar
st.markdown("""
<div class="main-header">
    <h2 style="color: #0F172A; margin: 0;">🎓 STUDYGUARD - SMART ATTENTION MONITOR</h2>
    <p style="color: #64748B; margin: 4px 0 0 0;">AI-Powered Real-Time Student Attention, Drowsiness and Behavioral Telemetry Dashboard</p>
</div>
""", unsafe_allow_html=True)

# Sidebar Controls
st.sidebar.markdown("### ⚙️ Session Controls")

col_start, col_pause, col_stop = st.sidebar.columns(3)
if col_start.button("▶ START", type="primary", use_container_width=True):
    st.session_state.session_active = True
    st.session_state.session_paused = False
    st.session_state.start_time = time.time()
    st.session_state.focus_score = 100.0
    focus_calc.reset()

if col_pause.button("⏸ PAUSE", use_container_width=True):
    if st.session_state.session_active:
        st.session_state.session_paused = not st.session_state.session_paused

if col_stop.button("⏹ STOP", use_container_width=True):
    st.session_state.session_active = False
    st.session_state.session_paused = False

st.sidebar.markdown("---")
st.sidebar.markdown("### 🎛️ AI Sensitivity Controls")
ear_thresh = st.sidebar.slider("Eye Aspect Ratio (EAR) Threshold", 0.15, 0.35, 0.22, 0.01)
drowsy_sec = st.sidebar.slider("Drowsiness Duration (sec)", 1.0, 5.0, 3.0, 0.5)
yaw_thresh = st.sidebar.slider("Head Yaw Threshold (deg)", 10.0, 40.0, 20.0, 5.0)
phone_conf = st.sidebar.slider("Phone Detection Confidence", 0.25, 0.85, 0.45, 0.05)

eye_mon.update_settings(ear_threshold=ear_thresh, drowsiness_duration_sec=drowsy_sec)
head_pose.update_settings(yaw_threshold=yaw_thresh, pitch_threshold=15.0, looking_away_duration_sec=2.0)
phone_det.update_settings(confidence_threshold=phone_conf, consecutive_frames_required=2)

# Main Grid Layout
col_feed, col_stats = st.columns([1.2, 0.8])

with col_feed:
    st.markdown("### 📹 Live Camera Feed & Telemetry Input")
    img_buffer = st.camera_input("Camera Telemetry Stream")

with col_stats:
    st.markdown("### 📊 Live Focus Telemetry")
    
    # Session Status Banner
    if not st.session_state.session_active:
        st.info("💡 Click **▶ START** in the sidebar to begin monitoring your study session!")
    elif st.session_state.session_paused:
        st.warning("⏸ Session Paused — All sound alarms silenced.")
    else:
        elapsed = int(time.time() - st.session_state.start_time)
        mins, secs = divmod(elapsed, 60)
        st.success(f"🟢 SESSION RUNNING — Duration: {mins:02d}:{secs:02d}")

    if img_buffer is None:
        st.info("👋 Take a camera snapshot to run live AI computer vision analysis!")
        st.metric("Focus Score", "100.0%", delta="EXCELLENT")
        st.metric("Eye Status", "READY", delta="OPEN")
        st.metric("Head Posture", "FOCUSED", delta="CENTERED")
        st.metric("Phone Status", "CLEAR", delta="NOT DETECTED")
    else:
        # Decode image buffer to OpenCV numpy array
        bytes_data = img_buffer.getvalue()
        cv2_img = cv2.imdecode(np.frombuffer(bytes_data, np.uint8), cv2.IMREAD_COLOR)

        # Detectors Processing
        face_detected, landmarks_3d, landmarks_pixel = face_det.process(cv2_img)
        absence_res = absence_det.process(face_detected)
        eye_res = eye_mon.process(landmarks_pixel)
        pose_res = head_pose.process(landmarks_pixel, cv2_img.shape)
        phone_res = phone_det.process(cv2_img)

        # Calculate Focus Score & Active Alerts
        active_alert = None
        if phone_res.get("phone_detected"):
            active_alert = "PUT THE PHONE AWAY!"
            if st.session_state.session_active and not st.session_state.session_paused:
                st.session_state.focus_score = max(0.0, st.session_state.focus_score - 10.0)
        elif eye_res.get("drowsy") or eye_res.get("eyes_closed"):
            active_alert = "WAKE UP / STAY ALERT!"
            if st.session_state.session_active and not st.session_state.session_paused:
                st.session_state.focus_score = max(0.0, st.session_state.focus_score - 8.0)
        elif pose_res.get("direction") in ["LOOKING RIGHT", "LOOKING LEFT", "LOOKING UP"]:
            active_alert = f"LOOKING AWAY ({pose_res.get('direction')})"
            if st.session_state.session_active and not st.session_state.session_paused:
                st.session_state.focus_score = max(0.0, st.session_state.focus_score - 5.0)
        elif absence_res.get("is_absent"):
            active_alert = "PLEASE RETURN TO YOUR STUDY"
            if st.session_state.session_active and not st.session_state.session_paused:
                st.session_state.focus_score = max(0.0, st.session_state.focus_score - 5.0)

        # Telemetry Metrics Rendering
        score = st.session_state.focus_score
        st.metric("Focus Score", f"{score:.1f} / 100", delta="EXCELLENT" if score >= 85 else "NEEDS FOCUS")
        
        m1, m2 = st.columns(2)
        m1.metric("Eye EAR Ratio", f"{eye_res.get('ear', 0.0):.3f}", delta="CLOSED" if eye_res.get('eyes_closed') else "OPEN")
        m2.metric("Head Posture", pose_res.get("direction", "FOCUSED"))
        
        m3, m4 = st.columns(2)
        m3.metric("Phone Status", "DETECTED 📱" if phone_res.get("phone_detected") else "CLEAR ✅")
        m4.metric("Face Presence", "PRESENT ✅" if face_detected else "ABSENT ❌")

        if active_alert:
            st.error(f"🚨 ACTIVE ALERT: {active_alert}")
        else:
            st.success("✨ STUDENT IS FOCUSED AND STUDYING PROPERLY!")

        # Render OpenCV HUD annotated image
        telemetry = {
            "state": "RUNNING" if st.session_state.session_active else "STOPPED",
            "session_time_str": "LIVE WEB",
            "total_duration_sec": 1.0,
            "face_detected": face_detected,
            "ear": eye_res.get("ear", 0.0),
            "eyes_closed": eye_res.get("eyes_closed"),
            "drowsy": eye_res.get("drowsy"),
            "attention": pose_res.get("direction", "FOCUSED"),
            "phone_detected": phone_res.get("phone_detected"),
            "is_absent": absence_res.get("is_absent"),
            "focus_score": score,
            "active_alert": active_alert,
            "event_counts": {}
        }

        annotated_frame = draw_hud_overlay(cv2_img, telemetry)
        annotated_rgb = cv2.cvtColor(annotated_frame, cv2.COLOR_BGR2RGB)

        with col_feed:
            st.markdown("#### 🖼️ Real-Time Computer Vision HUD Telemetry")
            st.image(annotated_rgb, use_container_width=True)
