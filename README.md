
✨ What is SmartYatri?

SmartYatri is an experimental, offline-friendly system that simulates and processes bus data, learns user preferences, and serves smart route recommendations — all without relying on the cloud.

Built to explore:

🚏 Public transport intelligence

🤖 Lightweight recommender systems

🗣️ Offline voice interfaces

🧪 End-to-end ML pipelines

🧠 Core Features
📊 Data & ETL

Synthetic event generation for testing

Optional live JSON extraction from a SPA

Normalization into SQLite + Parquet

Designed for repeatable, local experiments

🤖 Route Recommendation

LightFM collaborative filtering (when available)

Weighted implicit feedback (views → favorites → catches)

Automatic fallback to popularity-based recommendations

Cold-start friendly

🚀 Offline Inference API

FastAPI server

Zero internet dependency

Clean JSON interface for apps or kiosks

🗣️ Voice (Offline)

ASR: VOSK speech recognition

TTS: pyttsx3 speech synthesis

Fully local, edge-deployable
