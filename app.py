import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import json
import os
import sounddevice as sd
import queue
from vosk import Model, KaldiRecognizer

# ---------------------------
# CONFIG
# ---------------------------
DATA_PATH = "data/buses.csv"
VOSK_MODEL_PATH = "models/vosk-en"

# ---------------------------
# LOAD DATA
# ---------------------------
if not os.path.exists(DATA_PATH):
    # create a sample dataset if not exists
    df = pd.DataFrame({
        "bus_id": ["B101", "B102", "B103", "B201", "B202"],
        "source": ["Delhi", "Delhi", "Jaipur", "Lucknow", "Delhi"],
        "destination": ["Jaipur", "Agra", "Delhi", "Delhi", "Lucknow"],
        "time": ["08:00", "09:30", "10:00", "07:45", "18:00"]
    })
    os.makedirs("data", exist_ok=True)
    df.to_csv(DATA_PATH, index=False)

buses = pd.read_csv(DATA_PATH)

# ---------------------------
# ASR (Speech-to-Text)
# ---------------------------
def speech_to_text(duration=5):
    if not os.path.exists(VOSK_MODEL_PATH):
        return "VOSK model not found. Please download and place in models/vosk-en"

    model = Model(VOSK_MODEL_PATH)
    rec = KaldiRecognizer(model, 16000)
    q = queue.Queue()

    def callback(indata, frames, time, status):
        if status:
            print(status)
        q.put(bytes(indata))

    with sd.RawInputStream(samplerate=16000, blocksize=8000, dtype="int16",
                           channels=1, callback=callback):
        st.info("🎤 Speak now...")
        result = ""
        for _ in range(int(duration * 16000 / 8000)):
            data = q.get()
            if rec.AcceptWaveform(data):
                result = json.loads(rec.Result())["text"]
        final = json.loads(rec.FinalResult())["text"]
        return result + " " + final

# ---------------------------
# RECOMMENDATION ENGINE
# ---------------------------
def recommend_buses(source, destination):
    subset = buses[(buses["source"].str.lower() == source.lower()) &
                   (buses["destination"].str.lower() == destination.lower())]
    return subset

# ---------------------------
# STREAMLIT UI
# ---------------------------
st.set_page_config(page_title="Smart Yatri", layout="wide")

menu = st.sidebar.radio("📌 Navigation", ["🚌 Bus Finder", "📊 Dashboard"])

# MULTI-LANGUAGE SUPPORT
lang = st.sidebar.selectbox("🌍 Language", ["English", "हिंदी"])

def t(text_en, text_hi):
    return text_en if lang == "English" else text_hi

# ---------------------------
# BUS FINDER PAGE
# ---------------------------
if menu == "🚌 Bus Finder":
    st.markdown(
        "<h1 style='text-align: center; color: #FF6B6B;'>🚍 Smart Yatri - Bus Recommender</h1>",
        unsafe_allow_html=True
    )

    col1, col2 = st.columns(2)

    with col1:
        source = st.text_input(t("Enter Source", "स्रोत दर्ज करें"))
    with col2:
        destination = st.text_input(t("Enter Destination", "गंतव्य दर्ज करें"))

    if st.button("🎤 " + t("Use Mic Input", "माइक इनपुट का उपयोग करें")):
        spoken = speech_to_text(duration=5)
        st.success(f"You said: {spoken}")
        parts = spoken.split()
        if len(parts) >= 2:
            source, destination = parts[0], parts[-1]

    if st.button(t("🔍 Find Buses", "🔍 बस खोजें")):
        if source and destination:
            results = recommend_buses(source, destination)
            if not results.empty:
                st.success(t("✅ Buses Found", "✅ बसें मिलीं"))
                st.dataframe(results)
            else:
                st.error(t("❌ No buses found", "❌ कोई बस नहीं मिली"))

# ---------------------------
# DASHBOARD PAGE
# ---------------------------
elif menu == "📊 Dashboard":
    st.markdown(
        "<h1 style='text-align: center; color: #4ECDC4;'>📊 Smart Yatri Dashboard</h1>",
        unsafe_allow_html=True
    )

    fig, ax = plt.subplots(figsize=(6,4))
    buses["source"].value_counts().plot(kind="bar", ax=ax, color="skyblue")
    plt.title("Buses by Source")
    st.pyplot(fig)

    fig2, ax2 = plt.subplots(figsize=(6,4))
    buses["destination"].value_counts().plot(kind="bar", ax=ax2, color="orange")
    plt.title("Buses by Destination")
    st.pyplot(fig2)

    st.metric("Total Buses", len(buses))
