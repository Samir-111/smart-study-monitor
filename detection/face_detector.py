import cv2
import numpy as np
from typing import Optional, Tuple, List
from utils.logger import get_logger

logger = get_logger()

try:
    import mediapipe as mp
    try:
        from mediapipe.solutions import face_mesh as mp_face_mesh
    except Exception:
        try:
            import mediapipe.python.solutions.face_mesh as mp_face_mesh
        except Exception:
            mp_face_mesh = None
    MP_AVAILABLE = True if mp_face_mesh is not None else False
except Exception as e:
    MP_AVAILABLE = False
    mp_face_mesh = None


class FaceMeshDetector:
    """Robust 3D Facial Landmark & Face Detector supporting MediaPipe and OpenCV Haar Cascade backends."""

    def __init__(self, max_num_faces: int = 1, min_detection_confidence: float = 0.3,
                 min_tracking_confidence: float = 0.3):
        self.face_mesh = None
        self.frontal_cascade = None
        self.profile_cascade = None

        # Load OpenCV Haar Cascades as fallback detectors
        try:
            front_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
            prof_path = cv2.data.haarcascades + 'haarcascade_profileface.xml'
            self.frontal_cascade = cv2.CascadeClassifier(front_path)
            self.profile_cascade = cv2.CascadeClassifier(prof_path)
        except Exception as e:
            logger.warning(f"Failed to load OpenCV Haar cascades: {e}")

        if MP_AVAILABLE and mp_face_mesh is not None:
            try:
                self.face_mesh = mp_face_mesh.FaceMesh(
                    max_num_faces=max_num_faces,
                    refine_landmarks=True,
                    min_detection_confidence=min_detection_confidence,
                    min_tracking_confidence=min_tracking_confidence
                )
                logger.info("MediaPipe Face Mesh detector initialized successfully.")
            except Exception as e:
                logger.error(f"Failed to initialize MediaPipe FaceMesh: {e}")

    def process(self, frame: np.ndarray) -> Tuple[bool, Optional[np.ndarray], Optional[List[Tuple[int, int]]]]:
        """
        Processes a BGR OpenCV frame.
        Returns:
            face_detected (bool)
            landmarks_3d (np.ndarray of shape (468+, 3) normalized [0..1] coordinates)
            landmarks_pixel (List of (x, y) pixel coordinates)
        """
        if frame is None:
            return False, None, None

        h, w, _ = frame.shape

        # Step 1: Try Primary MediaPipe Face Mesh Detection
        if self.face_mesh is not None:
            try:
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                results = self.face_mesh.process(rgb_frame)
                if results.multi_face_landmarks:
                    face_landmarks = results.multi_face_landmarks[0]
                    landmarks_3d = []
                    landmarks_pixel = []

                    for lm in face_landmarks.landmark:
                        landmarks_3d.append([lm.x, lm.y, lm.z])
                        px, py = int(lm.x * w), int(lm.y * h)
                        landmarks_pixel.append((px, py))

                    return True, np.array(landmarks_3d), landmarks_pixel
            except Exception as e:
                pass

        # Step 2: Fallback OpenCV Haar Cascade Face Detection
        # Prevents false "Student Missing / Covered Face" alarms when student is looking down reading paper
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = []

        if self.frontal_cascade is not None:
            try:
                faces_f = self.frontal_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=3, minSize=(60, 60))
                if len(faces_f) > 0:
                    faces = faces_f
            except Exception:
                pass

        if len(faces) == 0 and self.profile_cascade is not None:
            try:
                faces_p = self.profile_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=3, minSize=(60, 60))
                if len(faces_p) > 0:
                    faces = faces_p
            except Exception:
                pass

        if len(faces) > 0:
            fx, fy, fw, fh = faces[0]

            # Generate 468 synthetic pixel landmarks from bounding box so PnP & EAR work seamlessly
            cx, cy = fx + fw // 2, fy + fh // 2
            landmarks_pixel = [(cx, cy)] * 468

            # Key Head Pose Landmark Indices: 1 (Nose), 152 (Chin), 33 (L-Eye), 263 (R-Eye), 61 (L-Mouth), 291 (R-Mouth)
            landmarks_pixel[1] = (cx, fy + int(fh * 0.55))
            landmarks_pixel[152] = (cx, fy + int(fh * 0.92))
            landmarks_pixel[33] = (fx + int(fw * 0.28), fy + int(fh * 0.35))
            landmarks_pixel[263] = (fx + int(fw * 0.72), fy + int(fh * 0.35))
            landmarks_pixel[61] = (fx + int(fw * 0.35), fy + int(fh * 0.75))
            landmarks_pixel[291] = (fx + int(fw * 0.65), fy + int(fh * 0.75))

            # Left Eye Indices: 362, 385, 387, 263, 373, 380
            lx, ly = fx + int(fw * 0.28), fy + int(fh * 0.35)
            landmarks_pixel[362] = (lx - 12, ly)
            landmarks_pixel[263] = (lx + 12, ly)
            landmarks_pixel[385] = (lx - 4, ly - 5)
            landmarks_pixel[387] = (lx + 4, ly - 5)
            landmarks_pixel[373] = (lx - 4, ly + 5)
            landmarks_pixel[380] = (lx + 4, ly + 5)

            # Right Eye Indices: 33, 160, 158, 133, 153, 144
            rx, ry = fx + int(fw * 0.72), fy + int(fh * 0.35)
            landmarks_pixel[33] = (rx - 12, ry)
            landmarks_pixel[133] = (rx + 12, ry)
            landmarks_pixel[160] = (rx - 4, ry - 5)
            landmarks_pixel[158] = (rx + 4, ry - 5)
            landmarks_pixel[153] = (rx - 4, ry + 5)
            landmarks_pixel[144] = (rx + 4, ry + 5)

            # Synthetic 3D landmarks normalized [0..1]
            landmarks_3d = np.zeros((468, 3), dtype=float)
            for i, (px, py) in enumerate(landmarks_pixel):
                landmarks_3d[i] = [px / float(w), py / float(h), 0.0]

            return True, landmarks_3d, landmarks_pixel

        return False, None, None

    def close(self):
        if self.face_mesh:
            try:
                self.face_mesh.close()
            except Exception:
                pass

