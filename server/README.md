# 🐍 DermAI Backend

This is the FastAPI backend for the Intelligent Skin Disease Classifier, handling AI inference and hospital discovery.

## 🚀 Quick Start

1. **Install dependencies:**
   ```bash
   uv sync
   # or: pip install -r requirements.txt
   ```

2. **Configure environment:**
   Create a `.env` file:
   ```env
   MONGODB_URI=mongodb://localhost:27017
   MONGODB_DB_NAME=skin_disease_db
   GOOGLE_CLIENT_ID=your-google-client-id
   SECRET_KEY=your-jwt-secret-key
   MODEL_PATH=models/skin_disease_model2.keras
   ```

3. **Run the server:**
   ```bash
   uvicorn main:app --reload --port 8000
   ```

## 📡 API Documentation
Once running, visit:
- **Swagger UI:** `http://localhost:8000/docs`
- **ReDoc:** `http://localhost:8000/redoc`

## 🛠️ Tech Stack
- **Framework:** FastAPI
- **AI/ML:** TensorFlow / Keras (MobileNetV2)
- **Database:** MongoDB (Motor)
- **Auth:** Google Auth + JWT

For full project documentation, see the [Root README](../README.md).
