#!/usr/bin/env python3
"""
Generate synthetic raw events and a training parquet to test the pipeline.
Writes:
 - data/raw/sample_events.json
 - data/train/observations.parquet
"""
import os
import json
import random
from datetime import datetime, timedelta
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RAW_DIR = os.path.join(ROOT, "data", "raw")
TRAIN_DIR = os.path.join(ROOT, "data", "train")
os.makedirs(RAW_DIR, exist_ok=True)
os.makedirs(TRAIN_DIR, exist_ok=True)

ROUTES = [f"R{r:03d}" for r in range(1, 21)]
STOPS = [f"S{n:04d}" for n in range(1, 201)]
users = [f"user_{i}" for i in range(1, 51)]
actions = ["view_route", "select_bus", "favorite_route", "catch_bus"]

now = datetime.utcnow()
observations = []
for i in range(1000):
    u = random.choice(users)
    route = random.choice(ROUTES)
    stop = random.choice(STOPS)
    ev = {
        "user_id": u,
        "event_type": random.choices(actions, weights=[6, 3, 1, 1])[0],
        "entity_type": "route",
        "entity_id": route,
        "timestamp": (now - timedelta(minutes=random.randint(0, 60 * 24))).isoformat() + "Z",
        "meta": {"stop_id": stop, "lat": round(random.uniform(12.0, 13.0), 6), "lon": round(random.uniform(77.0, 78.0), 6)},
    }
    observations.append(ev)

sample_fp = os.path.join(RAW_DIR, "sample_events.json")
with open(sample_fp, "w", encoding="utf-8") as f:
    json.dump(observations, f, ensure_ascii=False, indent=2)
print("Wrote synthetic raw events to:", sample_fp)

df = pd.json_normalize(observations)
parquet_fp = os.path.join(TRAIN_DIR, "observations.parquet")
df.to_parquet(parquet_fp, index=False)
print("Wrote synthetic training parquet to:", parquet_fp)
#!/usr/bin/env python3
"""
Optional Playwright extractor to capture bus-like JSON payloads from the SPA.
Requires: playwright installed and browsers: python -m playwright install
"""
import os
import json
from datetime import datetime
from playwright.sync_api import sync_playwright

URL = "https://smart-yatri-1bff0200.base44.app"  # change if needed
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT_DIR = os.path.join(ROOT, "data", "raw")
os.makedirs(OUT_DIR, exist_ok=True)

collected = []

def looks_like_bus_payload(obj):
    try:
        s = json.dumps(obj).lower()
    except Exception:
        return False
    keys = ["bus", "bus_no", "bus_number", "vehicle", "timestamp", "lat", "lng", "lon", "route"]
    return sum(1 for k in keys if k in s) >= 2

def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        def handle_response(resp):
            try:
                ct = (resp.headers.get("content-type") or "").lower()
                if "application/json" in ct or resp.url.endswith(".json"):
                    text = resp.text()
                    if not text:
                        return
                    obj = json.loads(text)
                    if looks_like_bus_payload(obj):
                        collected.append(obj)
            except Exception:
                pass

        page.on("response", handle_response)
        print("Opening", URL)
        page.goto(URL, wait_until="networkidle")
        page.wait_for_timeout(8000)
        browser.close()

    if collected:
        fn = os.path.join(OUT_DIR, f"extracted_{datetime.utcnow().strftime('%Y%m%dT%H%M%SZ')}.json")
        with open(fn, "w", encoding="utf-8") as f:
            json.dump(collected, f, ensure_ascii=False, indent=2)
        print("Saved", fn)
    else:
        print("No bus-like payloads captured. Try run in headful mode and interact manually.")

if __name__ == "__main__":
    main()
#!/usr/bin/env python3
"""
ETL: read raw JSON files (data/raw/*.json), insert normalized buses into SQLite,
and build observations.parquet for training (data/train/observations.parquet).
"""
import os
import glob
import json
import sqlite3
from datetime import datetime
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RAW_GLOB = os.path.join(ROOT, "data", "raw", "*.json")
DB_PATH = os.path.join(ROOT, "data", "smart_yatri.db")
PARQUET_OUT = os.path.join(ROOT, "data", "train", "observations.parquet")

os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
os.makedirs(os.path.dirname(PARQUET_OUT), exist_ok=True)

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()
cur.execute(
    """
CREATE TABLE IF NOT EXISTS buses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    bus_id TEXT, bus_number TEXT, route_id TEXT,
    lat REAL, lon REAL, speed REAL, heading REAL,
    status TEXT, reported_at TEXT, collected_at TEXT
)
"""
)
conn.commit()

def getk(d, *keys):
    for k in keys:
        if isinstance(d, dict) and k in d:
            return d[k]
    return None

bus_rows = []
obs_rows = []
for fp in glob.glob(RAW_GLOB):
    try:
        with open(fp, "r", encoding="utf-8") as f:
            j = json.load(f)
    except Exception:
        continue
    if isinstance(j, list):
        for rec in j:
            # if record looks like observation
            if isinstance(rec, dict) and "event_type" in rec:
                obs_rows.append(rec)
            elif isinstance(rec, dict):
                bus_rows.append(rec)
    elif isinstance(j, dict):
        if "event_type" in j:
            obs_rows.append(j)
        else:
            bus_rows.append(j)

# Insert bus_rows into SQLite (best-effort)
for r in bus_rows:
    try:
        cur.execute(
            """
INSERT INTO buses (bus_id,bus_number,route_id,lat,lon,speed,heading,status,reported_at,collected_at)
VALUES (?,?,?,?,?,?,?,?,?,?)
""",
            (
                getk(r, "id", "bus_id", "vehicle_id"),
                getk(r, "number", "bus_no", "bus_number"),
                getk(r, "route", "route_id"),
                getk(r, "lat", "latitude"),
                getk(r, "lon", "longitude", "lng"),
                getk(r, "speed"),
                getk(r, "heading", "direction"),
                getk(r, "status"),
                getk(r, "timestamp", "time"),
                datetime.utcnow().isoformat(),
            ),
        )
    except Exception:
        pass
conn.commit()

if obs_rows:
    df = pd.json_normalize(obs_rows)
    if "timestamp" in df.columns:
        df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce").fillna(pd.Timestamp.utcnow())
    df.to_parquet(PARQUET_OUT, index=False)
    print("Wrote observations parquet to:", PARQUET_OUT)
else:
    print("No observation rows found in raw files.")

conn.close()
print("ETL complete. SQLite DB at", DB_PATH)
#!/usr/bin/env python3
"""
Train recommender using LightFM if available. Saves:
 - models/lightfm_model.joblib
 - models/mappings.joblib
If LightFM is not available or fails to build, prints instructions and exits.
"""
import os
import joblib
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PARQUET = os.path.join(ROOT, "data", "train", "observations.parquet")
MODELS_DIR = os.path.join(ROOT, "models")
os.makedirs(MODELS_DIR, exist_ok=True)

if not os.path.exists(PARQUET):
    print("No training parquet found at", PARQUET)
    raise SystemExit(1)

df = pd.read_parquet(PARQUET)
# Ensure required columns
if not set(["user_id", "entity_type", "entity_id", "event_type"]).issubset(set(df.columns)):
    print("Training parquet missing required columns. Run ETL or synthetic data generator.")
    raise SystemExit(1)

# Map event types to weights
weight_map = {"view_route": 1, "select_bus": 3, "favorite_route": 4, "catch_bus": 5}
df["weight"] = df["event_type"].map(weight_map).fillna(1)

inter = df[df["entity_type"] == "route"][["user_id", "entity_id", "weight"]].dropna()
if inter.empty:
    print("No route interactions found in training data.")
    raise SystemExit(1)

users = inter["user_id"].unique().tolist()
items = inter["entity_id"].unique().tolist()

# Try to import LightFM and train
try:
    from lightfm import LightFM
    from lightfm.data import Dataset

    dataset = Dataset()
    dataset.fit(users, items)
    interactions, weights = dataset.build_interactions([(u, i, int(w)) for u, i, w in inter.values])

    model = LightFM(loss="warp")
    print("Training LightFM (this may take a few moments)...")
    model.fit(interactions, sample_weight=weights, epochs=20, num_threads=4)

    joblib.dump({"model": model, "dataset": dataset}, os.path.join(MODELS_DIR, "lightfm_model.joblib"))

    # Save mappings for inference use (simple maps derived from lists used)
    mappings = {"user_map": {u: idx for idx, u in enumerate(users)}, "item_map": {i: idx for idx, i in enumerate(items)}}
    joblib.dump(mappings, os.path.join(MODELS_DIR, "mappings.joblib"))
    print("Saved LightFM model and mappings under", MODELS_DIR)
except Exception as e:
    print("LightFM train failed or not installed. Exception:", str(e))
    print("Install LightFM (ensure build tools present) or use the simple fallback recommender.")
    raise
#!/usr/bin/env python3
"""
Simple popularity-based recommender (fallback if LightFM can't be installed).
Creates models/pop_recs.json with top routes.
"""
import os
import json
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PARQUET = os.path.join(ROOT, "data", "train", "observations.parquet")
OUT = os.path.join(ROOT, "models", "pop_recs.json")
os.makedirs(os.path.dirname(OUT), exist_ok=True)

if not os.path.exists(PARQUET):
    print("No training parquet found.")
    raise SystemExit(1)

df = pd.read_parquet(PARQUET)
df_routes = df[df["entity_type"] == "route"]
top = df_routes["entity_id"].value_counts().head(20).index.tolist()
with open(OUT, "w", encoding="utf-8") as f:
    json.dump({"top_routes": top}, f, ensure_ascii=False, indent=2)
print("Saved popularity fallback recommendations to:", OUT)
import joblib, os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MODELS_DIR = os.path.join(ROOT, "models")

def load_lightfm_artifact():
    p = os.path.join(MODELS_DIR, "lightfm_model.joblib")
    if not os.path.exists(p):
        raise FileNotFoundError("lightfm model not found")
    return joblib.load(p)

def load_mappings():
    p = os.path.join(MODELS_DIR, "mappings.joblib")
    if not os.path.exists(p):
        raise FileNotFoundError("mappings.joblib not found")
    return joblib.load(p)
#!/usr/bin/env python3
"""
FastAPI offline inference server.
If LightFM model exists, uses it. Otherwise uses popularity fallback.
Endpoint:
POST /recommend_routes
Body: {"user_id":"user_1","k":5}
"""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import os, joblib, numpy as np, json

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MODELS_DIR = os.path.join(ROOT, "models")
POP_FALLBACK = os.path.join(MODELS_DIR, "pop_recs.json")
LIGHTFM_MODEL = os.path.join(MODELS_DIR, "lightfm_model.joblib")
MAPPINGS = os.path.join(MODELS_DIR, "mappings.joblib")

app = FastAPI(title="SmartYatri Offline Recommender")

class ReqUser(BaseModel):
    user_id: str
    k: int = 5

# load at startup
MODEL_AVAILABLE = os.path.exists(LIGHTFM_MODEL) and os.path.exists(MAPPINGS)
POP_AVAILABLE = os.path.exists(POP_FALLBACK)

if MODEL_AVAILABLE:
    artifact = joblib.load(LIGHTFM_MODEL)
    MODEL = artifact["model"]
    DATASET = artifact["dataset"]
    mappings = joblib.load(MAPPINGS)
    USER_MAP = mappings["user_map"]
    ITEM_MAP = mappings["item_map"]
    INV_ITEM_MAP = {v: k for k, v in ITEM_MAP.items()}
else:
    MODEL = None
    USER_MAP = {}
    ITEM_MAP = {}
    INV_ITEM_MAP = {}

if POP_AVAILABLE:
    with open(POP_FALLBACK, "r", encoding="utf-8") as f:
        pop_recs = json.load(f).get("top_routes", [])
else:
    pop_recs = []

@app.post("/recommend_routes")
def recommend(req: ReqUser):
    user = req.user_id
    k = int(req.k)
    if MODEL is not None and USER_MAP:
        if user not in USER_MAP:
            # cold start -> return top-k popularity or first k items
            if pop_recs:
                return {"user_id": user, "recommendations": [{"route_id": r, "score": None} for r in pop_recs[:k]]}
            items = list(ITEM_MAP.keys())[:k]
            return {"user_id": user, "recommendations": [{"route_id": it, "score": None} for it in items]}
        uid = USER_MAP[user]
        n_items = len(ITEM_MAP)
        scores = MODEL.predict(uid, np.arange(n_items))
        idxs = np.argsort(-scores)[:k]
        res = [{"route_id": INV_ITEM_MAP[int(i)], "score": float(scores[int(i)])} for i in idxs]
        return {"user_id": user, "recommendations": res}
    else:
        # no model -> use popularity fallback if available
        if pop_recs:
            return {"user_id": user, "recommendations": [{"route_id": r, "score": None} for r in pop_recs[:k]]}
        else:
            raise HTTPException(status_code=500, detail="No model or fallback available. Run training or generate fallback.")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
#!/usr/bin/env python3
"""
Small demo for offline ASR using VOSK.
Requires: pip install vosk sounddevice
Download a small model and place under models/vosk-en
"""
import os, sys, json, queue
import sounddevice as sd
from vosk import Model, KaldiRecognizer

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MODEL_PATH = os.path.join(ROOT, "models", "vosk-en")

if not os.path.exists(MODEL_PATH):
    print("VOSK model not found at:", MODEL_PATH)
    print("Download a model from https://alphacephei.com/vosk/models and extract to models/vosk-en")
    raise SystemExit(1)

q = queue.Queue()

def callback(indata, frames, time, status):
    if status:
        print(status, file=sys.stderr)
    q.put(bytes(indata))

def recognize(seconds=4):
    model = Model(MODEL_PATH)
    rec = KaldiRecognizer(model, 16000)
    with sd.RawInputStream(samplerate=16000, blocksize=8000, dtype="int16", channels=1, callback=callback):
        print("Recording for", seconds, "seconds...")
        recognized = ""
        for _ in range(int(seconds * 16000 / 8000)):
            data = q.get()
            if rec.AcceptWaveform(data):
                r = json.loads(rec.Result())
                recognized += " " + r.get("text", "")
        r = json.loads(rec.FinalResult())
        recognized += " " + r.get("text", "")
        print("Recognized:", recognized.strip())
        return recognized.strip()

if __name__ == "__main__":
    recognize(4)
#!/usr/bin/env python3
"""
Simple offline TTS using pyttsx3
"""
import pyttsx3

def speak(text):
    engine = pyttsx3.init()
    engine.say(text)
    engine.runAndWait()

if __name__ == "__main__":
    speak("Bus R012 will arrive in three minutes")
