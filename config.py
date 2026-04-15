"""
AI Surveillance System - Configuration
"""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ── Camera Settings ──────────────────────────────────────────────
# DroidCam WiFi URL - update the IP to match your phone
CAMERA_URL = os.environ.get("CAMERA_URL", "http://your_droidcam_ip:4747/video")
CAMERA_FALLBACK = 0  # Fallback to system webcam if DroidCam fails
FRAME_WIDTH = 1280
FRAME_HEIGHT = 720
FPS = 30

# ── Face Recognition Settings ───────────────────────────────────
KNOWN_FACES_DIR = os.path.join(BASE_DIR, "known_faces")
FACE_RECOGNITION_THRESHOLD = 0.4  # Lower = stricter matching
FACE_DETECTION_INTERVAL = 0.5  # Seconds between face detection runs
FACE_DB_POLL_INTERVAL = 5  # Seconds between checking for new faces in directory

# ── VLM Settings ─────────────────────────────────────────────────
OLLAMA_BASE_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
VLM_MODEL = os.environ.get("VLM_MODEL", "moondream")  # Lightweight vision model
VLM_ANALYSIS_INTERVAL = 3  # Seconds between VLM analysis runs
VLM_PROMPT = """Analyze this surveillance camera frame. Look for any of these situations:
1. SMOKE or FIRE: Any smoke, flames, or signs of fire
2. INTRUSION: Someone breaking in, climbing fences, forcing doors/windows
3. VIOLENCE: Physical altercation, fighting, aggressive behavior
4. WEAPON: Any visible weapons
5. FALLEN_PERSON: Someone lying on the ground who may need help
6. SUSPICIOUS: Any other suspicious or hazardous activity

Respond with ONLY a JSON object in this exact format:
{"alert": true/false, "type": "NONE|SMOKE|FIRE|INTRUSION|VIOLENCE|WEAPON|FALLEN_PERSON|SUSPICIOUS", "confidence": 0.0-1.0, "description": "brief description of what you see"}

If nothing unusual is detected, respond: {"alert": false, "type": "NONE", "confidence": 0.0, "description": "Normal scene"}"""

# ── Alert Settings ───────────────────────────────────────────────
ALERT_COOLDOWN = 30  # Seconds before same type of alert can trigger again
DATABASE_PATH = os.path.join(BASE_DIR, "database", "alerts.db")

# ── Recording Settings ──────────────────────────────────────────
RECORDINGS_DIR = os.path.join(BASE_DIR, "recordings")
BUFFER_SECONDS = 10  # Seconds of pre-event footage to keep
POST_EVENT_SECONDS = 10  # Seconds of post-event footage to record
RECORDING_FPS = 15

# ── Web Dashboard ────────────────────────────────────────────────
HOST = "0.0.0.0"
PORT = 5000
SECRET_KEY = os.environ.get("SECRET_KEY", "ai-surveillance-secret-key-change-me")

# ── Create directories ──────────────────────────────────────────
for d in [KNOWN_FACES_DIR, RECORDINGS_DIR, os.path.join(BASE_DIR, "database")]:
    os.makedirs(d, exist_ok=True)
