# app.py
import av
import threading
from streamlit_webrtc import webrtc_streamer
import streamlit as st
from deepface import DeepFace
from fer.fer import FER
import cv2, time, datetime, sqlite3, hashlib, io
import pandas as pd
import matplotlib.pyplot as plt
import av
from streamlit_webrtc import webrtc_streamer, VideoProcessorBase

# -----------------------------
# CONFIG
# -----------------------------
st.set_page_config(page_title="AI Stress Analyzer", layout="wide")
st.title("🧠 Real-Time Stress Analyzer")

DB_PATH = "stress_data.db"

# -----------------------------
# DATABASE SETUP
# -----------------------------
def get_db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT
        );
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS history(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user TEXT,
            timestamp DATETIME,
            emotion TEXT,
            stress_level TEXT
        );
    """)
    conn.commit()
    conn.close()

def hash_pw(pw):
    return hashlib.sha256(pw.encode()).hexdigest()

def register_user(u, p):
    try:
        conn = get_db()
        conn.execute(
            "INSERT INTO users (username, password) VALUES (?, ?)",
            (u, hash_pw(p))
        )
        conn.commit()
        conn.close()
        return True, "✅ Registered successfully"
    except sqlite3.IntegrityError:
        return False, "⚠️ Username already exists"

def login_user(u, p):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT password FROM users WHERE username=?", (u,))
    r = cur.fetchone()
    conn.close()
    return r and r["password"] == hash_pw(p)

def save_history(user, emotion, stress):
    conn = get_db()
    conn.execute(
        "INSERT INTO history (user, timestamp, emotion, stress_level) VALUES (?, ?, ?, ?)",
        (user, datetime.datetime.now().isoformat(), emotion, stress)
    )
    conn.commit()
    conn.close()

def get_history(user):
    conn = get_db()
    df = pd.read_sql_query(
        "SELECT * FROM history WHERE user=? ORDER BY timestamp ASC",
        conn,
        params=[user]
    )
    conn.close()
    return df

init_db()

# -----------------------------
# STRESS MAPPING (FRAME LEVEL)
# -----------------------------
def map_stress(emotion):
    if emotion in ["angry", "fear", "sad", "disgust"]:
        return "High"
    elif emotion in ["neutral", "surprise"]:
        return "Medium"
    else:
        return "Low"

# -----------------------------
# RECOMMENDATIONS
# -----------------------------
RECOMMEND = {
    "High": {
        "text": "You seem stressed. Try deep breathing or a short walk.",
        "videos": [
            "https://www.youtube.com/watch?v=inpok4MKVLM",
            "https://www.youtube.com/watch?v=ZToicYcHIOU"
        ]
    },
    "Medium": {
        "text": "You're moderately stressed. Relax with a short mindfulness session.",
        "videos": [
            "https://www.youtube.com/watch?v=O-6f5wQXSu8",
            "https://www.youtube.com/watch?v=U9YKY7fdwyg"
        ]
    },
    "Low": {
        "text": "You look calm — great! Keep up healthy habits.",
        "videos": [
            "https://www.youtube.com/watch?v=1ZYbU82GVz4",
            "https://www.youtube.com/watch?v=86m4RC_ADEY"
        ]
    }
}

# -----------------------------
# AUTHENTICATION
# -----------------------------
st.sidebar.header("👤 Account")
mode = st.sidebar.radio("Select", ["Login", "Register"])

if "user" not in st.session_state:
    st.session_state.user = None

if mode == "Register":
    u = st.sidebar.text_input("Username")
    p = st.sidebar.text_input("Password", type="password")
    if st.sidebar.button("Register"):
        ok, msg = register_user(u.strip(), p)
        st.sidebar.info(msg)
else:
    u = st.sidebar.text_input("Username")
    p = st.sidebar.text_input("Password", type="password")
    if st.sidebar.button("Login"):
        if login_user(u.strip(), p):
            st.session_state.user = u.strip()
            st.sidebar.success(f"Welcome {u}!")
        else:
            st.sidebar.error("Invalid login")

if not st.session_state.user:
    st.warning("Login or register to start stress detection.")
    st.stop()

USER = st.session_state.user

# -----------------------------
# CAMERA CONTROLS
# -----------------------------
# CAMERA CONTROLS

# -----------------------------
# CAMERA CONTROLS - WEBRTC
# -----------------------------
st.sidebar.header("📷 Camera Controls")

interval = st.sidebar.slider(
    "Detection Interval (seconds)", 2, 30, 5
)

st.subheader("📷 Live Camera")


class StressVideoProcessor(VideoProcessorBase):

    def __init__(self, user, detection_interval):
        self.user = user
        self.detection_interval = detection_interval
        self.last_detection = 0
        self.emotion = "Waiting for face"
        self.stress = "Waiting"

    def recv(self, frame):

        img = frame.to_ndarray(format="bgr24")

        current_time = time.time()

        if current_time - self.last_detection >= self.detection_interval:

            try:
                result = DeepFace.analyze(
                    img,
                    actions=["emotion"],
                    enforce_detection=False
                )

                emotion = result[0]["dominant_emotion"]
                stress = map_stress(emotion)

                self.emotion = emotion
                self.stress = stress

                save_history(self.user, emotion, stress)

            except Exception as e:
                self.emotion = "Detection error"
                self.stress = "Unknown"

            self.last_detection = current_time

        display_text = (
            f"Emotion: {self.emotion} | Stress: {self.stress}"
        )

        cv2.putText(
            img,
            display_text,
            (20, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2
        )

        return av.VideoFrame.from_ndarray(
            img,
            format="bgr24"
        )


ctx = webrtc_streamer(
    key="stress-camera",
    video_processor_factory=lambda: StressVideoProcessor(
        USER, interval
    ),
    rtc_configuration={
        "iceServers": [
            {"urls": ["stun:stun.l.google.com:19302"]}
        ]
    },
    media_stream_constraints={
        "video": True,
        "audio": False
    },
    async_processing=True
)

if ctx.state.playing:
    st.success("Camera connected. Detecting emotions...")
else:
    st.info(
        "Click START and allow camera permission to begin detection."
    )

# -----------------------------
# ANALYTICS + TIME FILTER
# -----------------------------
# -----------------------------
# ANALYTICS + TIME FILTER
# -----------------------------
st.subheader("📊 Stress & Emotion History")
df = get_history(USER)

if df.empty:
    st.info("No records yet. Start the camera to generate data.")
else:
    df["timestamp"] = pd.to_datetime(df["timestamp"])

    time_filter = st.selectbox(
        "🕒 Select Stress History Range",
        ["All", "Last 24 Hours", "Last 7 Days", "Last 30 Days"]
    )

    now = datetime.datetime.now()

    if time_filter == "Last 24 Hours":
        df = df[df["timestamp"] >= now - datetime.timedelta(hours=24)]
    elif time_filter == "Last 7 Days":
        df = df[df["timestamp"] >= now - datetime.timedelta(days=7)]
    elif time_filter == "Last 30 Days":
        df = df[df["timestamp"] >= now - datetime.timedelta(days=30)]

    if df.empty:
        st.warning("No data available for the selected time range.")
        st.stop()

    # Line chart
    df["numeric"] = df["stress_level"].map({"Low": 1, "Medium": 2, "High": 3})
    st.line_chart(df.set_index("timestamp")["numeric"])

    # Class-wise counts
    counts = df["stress_level"].value_counts()
    low = counts.get("Low", 0)
    med = counts.get("Medium", 0)
    high = counts.get("High", 0)

    # Pie chart
    fig, ax = plt.subplots()
    ax.pie(
        [low, med, high],
        labels=["Low", "Medium", "High"],
        autopct="%1.1f%%"
    )
    st.pyplot(fig)

    # -----------------------------
    # FINAL STRESS (PRIORITY-BASED)
    # Priority: High > Medium > Low
    # -----------------------------
    if high >= med and high >= low:
        final_level = "High"
    elif med >= low:
        final_level = "Medium"
    else:
        final_level = "Low"

    st.success(f"🧠 Final Stress Level: **{final_level}**")
    st.info(f"Counts → Low: {low}, Medium: {med}, High: {high}")

    # Recommendations
    st.markdown("### 💡 Recommendation")
    st.success(RECOMMEND[final_level]["text"])
    st.markdown("### 🎥 Suggested Videos")
    for v in RECOMMEND[final_level]["videos"]:
        st.video(v)

    # Download CSV
    buf = io.StringIO()
    df.to_csv(buf, index=False)
    st.download_button(
        "📥 Download Records as CSV",
        buf.getvalue(),
        "stress_records.csv",
        "text/csv"
    )

