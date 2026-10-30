# 🚌 SmartYatri – Intelligent Bus Route Recommendation System

SmartYatri is an experimental, offline-friendly public transport intelligence system that processes bus data, learns user preferences, and provides smart route recommendations.

## 🚀 Key Features

- **Bus Data Processing:** Generate and process synthetic bus events.
- **Data Extraction:** Extract bus-related JSON data using Playwright.
- **ETL Pipeline:** Transform and normalize data into SQLite and Parquet formats.
- **Route Recommendation:** Recommend routes using user interaction patterns.
- **Machine Learning:** LightFM collaborative filtering with popularity-based fallback.
- **Offline API:** FastAPI-based inference service.
- **Voice Interface:** Offline speech recognition using Vosk and speech synthesis using pyttsx3.

## 🛠️ Tech Stack

- **Language:** Python
- **Machine Learning:** LightFM, Collaborative Filtering
- **Data Processing:** Pandas, JSON, Parquet
- **Database:** SQLite
- **API:** FastAPI
- **Automation:** Playwright
- **Voice:** Vosk, pyttsx3

## ⚙️ Project Workflow

1. Generate or extract bus-related event data.
2. Process and normalize raw JSON records.
3. Store structured bus information in SQLite.
4. Prepare Parquet datasets for model training.
5. Learn user preferences from route interactions.
6. Generate personalized route recommendations.
7. Serve recommendations through an offline API.

## 📂 Repository Structure

```text
smart-yatri-project/
│
├── main.py       # Data generation, extraction and ETL scripts
├── app.py        # Application entry point
├── README.md     # Project documentation
└── .idea/        # IDE configuration
```

## 💻 Getting Started

### Clone Repository

```bash
git clone https://github.com/Abhay650/smart-yatri-project.git
```

### Navigate to Project

```bash
cd smart-yatri-project
```

### Install Dependencies

Install the Python packages required by the project according to the application modules.

### Run the Project

```bash
python main.py
```

Refer to the individual scripts for their specific execution requirements.

## 📚 Key Learning Outcomes

- Building end-to-end data processing pipelines.
- Understanding collaborative filtering and recommendation systems.
- Working with structured and unstructured data.
- Database management using SQLite.
- Preparing datasets for machine learning.
- Developing offline AI and voice-based applications.
- Integrating Python APIs with application workflows.

## 🔗 Project Links

- **GitHub:** https://github.com/Abhay650/smart-yatri-project


## 👨‍💻 Author

**Abhay Gupta**  
