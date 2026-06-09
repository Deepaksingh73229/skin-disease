Let me explore the codebase to understand the project thoroughly before writing the README.  

Read [](file:///s%3A/Programming%20Materials/projects/skin-disease/server/main.py)

Read [](file:///s%3A/Programming%20Materials/projects/skin-disease/frontend/package.json)

Read [](file:///s%3A/Programming%20Materials/projects/skin-disease/server/routes/predict_route.py#1-1), lines 1 to 80

Read [](file:///s%3A/Programming%20Materials/projects/skin-disease/server/services/inference.py#1-1), lines 1 to 80

Read [](file:///s%3A/Programming%20Materials/projects/skin-disease/server/pyproject.toml)

Read [](file:///s%3A/Programming%20Materials/projects/skin-disease/server/routes/google_auth_route.py#1-1), lines 1 to 80

Read [](file:///s%3A/Programming%20Materials/projects/skin-disease/server/routes/hospital_route.py#1-1), lines 1 to 80

Read [](file:///s%3A/Programming%20Materials/projects/skin-disease/server/routes/feedback_route.py#1-1), lines 1 to 60

Read [](file:///s%3A/Programming%20Materials/projects/skin-disease/server/core/database.py)

Read [](file:///s%3A/Programming%20Materials/projects/skin-disease/server/newTrain.py#1-1), lines 1 to 60

Read [](file:///s%3A/Programming%20Materials/projects/skin-disease/server/newTrain.py#60-60), lines 60 to 100

Read [](file:///s%3A/Programming%20Materials/projects/skin-disease/frontend/app/page.tsx#1-1), lines 1 to 60

Read [](file:///s%3A/Programming%20Materials/projects/skin-disease/frontend/app/page.tsx#60-60), lines 60 to 151

Read [](file:///s%3A/Programming%20Materials/projects/skin-disease/server/services/hospital.py#1-1), lines 1 to 80

Now I have a thorough understanding of the project. Here's the README:

```markdown
<div align="center">

<img src="frontend/public/hero-image.svg" alt="DermAI Logo" width="120" height="120" />

# 🔬 Intelligent Skin Disease Classifier

An AI-powered diagnostic web application that classifies skin conditions from uploaded images using deep learning, and connects users with nearby healthcare professionals.

[![Next.js](https://img.shields.io/badge/Next.js-16-black?style=flat-square&logo=next.js)](https://nextjs.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.129-009688?style=flat-square&logo=fastapi)](https://fastapi.tiangolo.com/)
[![TensorFlow](https://img.shields.io/badge/TensorFlow-2.20-FF6F00?style=flat-square&logo=tensorflow)](https://tensorflow.org/)
[![MongoDB](https://img.shields.io/badge/MongoDB-Motor-47A248?style=flat-square&logo=mongodb)](https://www.mongodb.com/)
[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python)](https://python.org/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5-3178C6?style=flat-square&logo=typescript)](https://www.typescriptlang.org/)

</div>

---

## ✨ Features

| Feature | Description |
|---|---|
| 🧠 **AI Classification** | Classifies skin images into 22 disease categories using MobileNetV2 |
| 📊 **Confidence Scoring** | Returns top-3 predictions with percentage confidence per class |
| 🗺️ **Hospital Finder** | Recommends nearby dermatology clinics via OpenStreetMap (no API key needed) |
| 🔐 **Google OAuth** | Secure sign-in with Google via NextAuth.js |
| 💬 **Feedback System** | Users rate prediction accuracy; supports anonymous & authenticated feedback |
| 🌗 **Dark / Light Mode** | Full theme support with `next-themes` |
| 📱 **Responsive Design** | Mobile-first UI built with Tailwind CSS & shadcn/ui |

---

## 🖼️ Application Preview

> Upload a skin image → Get an AI prediction → Find nearby specialists

```
┌─────────────────────────────────────────────────┐
│  Upload Image   →   AI Inference   →  Results   │
│                                                  │
│  [Drag & Drop]     MobileNetV2      • Diagnosis  │
│  [Camera Snap]     Top-3 classes    • Confidence │
│  [File Browse]     Confidence %     • Hospitals  │
└─────────────────────────────────────────────────┘
```

---

## 🗂️ Project Structure

```
skin-disease/
├── frontend/               # Next.js 16 application
│   ├── app/
│   │   ├── page.tsx        # Landing page
│   │   ├── analyze/        # Image upload & prediction page
│   │   └── api/auth/       # NextAuth.js route handler
│   ├── components/
│   │   ├── Scan.jsx        # Image upload component
│   │   ├── Result.jsx      # Prediction results display
│   │   ├── Navbar.jsx
│   │   └── result/         # Sub-components (confidence bars, badges, etc.)
│   ├── lib/
│   │   ├── store/          # Redux Toolkit store
│   │   └── hooks/          # Custom hooks & providers
│   └── services/           # API connector & route definitions
│
└── server/                 # FastAPI Python backend
    ├── main.py             # App entry point, CORS, lifespan
    ├── routes/             # API route handlers
    ├── services/
    │   ├── inference.py    # TensorFlow model loading & prediction
    │   └── hospital.py     # OpenStreetMap / Overpass API integration
    ├── models/             # Pydantic schemas
    ├── core/
    │   ├── database.py     # MongoDB (Motor) connection
    │   └── security.py     # JWT creation & verification
    └── datasets/           # Training & test image data
```

---

## 🤖 Supported Disease Classes (22)

<table>
<tr>
<td>

- Acne
- Actinic Keratosis
- Benign Tumors
- Bullous Disease
- Candidiasis
- Drug Eruption
- Eczema
- Infestations & Bites
- Lichen
- Lupus
- Moles

</td>
<td>

- Psoriasis
- Rosacea
- Seborrheic Keratoses
- Skin Cancer
- Sun / Sunlight Damage
- Tinea
- Unknown / Normal
- Vascular Tumors
- Vasculitis
- Vitiligo
- Warts

</td>
</tr>
</table>

---

## 🏗️ Architecture

```
                    ┌──────────────────────────────────────┐
                    │           Next.js Frontend            │
                    │  React 19 · Redux · Tailwind · shadcn │
                    └──────────────┬───────────────────────┘
                                   │ HTTP (Axios)
                    ┌──────────────▼───────────────────────┐
                    │          FastAPI Backend               │
                    │  Python 3.11 · Uvicorn · Pydantic     │
                    └──┬───────────┬──────────┬────────────┘
                       │           │          │
          ┌────────────▼──┐  ┌─────▼────┐  ┌─▼──────────────────┐
          │  TensorFlow   │  │ MongoDB  │  │  OpenStreetMap      │
          │  MobileNetV2  │  │ (Motor)  │  │  Overpass API       │
          │  22 classes   │  │  Users   │  │  Hospital Finder    │
          └───────────────┘  │ Feedback │  └────────────────────┘
                             └──────────┘
```

### Model Architecture

| Layer | Details |
|---|---|
| **Base Model** | MobileNetV2 (pretrained on ImageNet, frozen initially) |
| **Input Size** | 224 × 224 × 3 |
| **Augmentation** | Random flip, rotation (0.1), zoom (0.1) |
| **Head** | GlobalAveragePooling2D → Dense(128, ReLU) → Dropout(0.5) → Dense(22, Softmax) |
| **Optimizer** | Adam |
| **Training** | Phase 1: feature extraction · Phase 2: fine-tuning |

---

## 🚀 Getting Started

### Prerequisites

- Node.js ≥ 18 & [pnpm](https://pnpm.io/)
- Python ≥ 3.11 & [uv](https://docs.astral.sh/uv/) (or pip)
- MongoDB instance (local or [MongoDB Atlas](https://www.mongodb.com/atlas))
- Google OAuth credentials ([Google Cloud Console](https://console.cloud.google.com/))

---

### 1. Clone the repository

```bash
git clone https://github.com/your-username/skin-disease.git
cd skin-disease
```

---

### 2. Backend Setup

```bash
cd server

# Install dependencies (with uv)
uv sync

# Or with pip
pip install -r requirements.txt
```

Create a `.env` file in the server directory:

```env
MONGODB_URI=mongodb://localhost:27017
MONGODB_DB_NAME=skin_disease_db

GOOGLE_CLIENT_ID=your-google-client-id

SECRET_KEY=your-jwt-secret-key
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60

MODEL_PATH=models/skin_disease_model2.keras
```

Start the server:

```bash
uvicorn main:app --reload --port 8000
```

Swagger UI available at: `http://localhost:8000/docs`

---

### 3. Frontend Setup

```bash
cd frontend

# Install dependencies
pnpm install
```

Create a `.env.local` file in the frontend directory:

```env
NEXTAUTH_URL=http://localhost:3000
NEXTAUTH_SECRET=your-nextauth-secret

GOOGLE_CLIENT_ID=your-google-client-id
GOOGLE_CLIENT_SECRET=your-google-client-secret

NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
```

Start the development server:

```bash
pnpm dev
```

App available at: `http://localhost:3000`

---

### 4. (Optional) Train the Model

```bash
cd server

# Start training (MobileNetV2 transfer learning)
python newTrain.py
```

The trained model will be saved to `models/`. Update `MODEL_PATH` in your `.env` accordingly.

---

## 📡 API Reference

### Predict

```http
POST /api/v1/predict
Content-Type: multipart/form-data
```

| Field | Type | Description |
|---|---|---|
| `file` | `File` | Skin image (JPEG / PNG / WEBP, max 20 MB) |

**Response:**
```json
{
  "top_prediction": { "condition": "Acne", "confidence": 87.3 },
  "alternatives": [
    { "condition": "Rosacea", "confidence": 7.1 },
    { "condition": "Eczema", "confidence": 3.2 }
  ],
  "raw_scores": { "Acne": 87.3, "Rosacea": 7.1, ... },
  "message": "High confidence detection. Please consult a dermatologist to confirm."
}
```

---

### Find Nearby Hospitals

```http
GET /api/v1/hospitals?disease=Acne&lat=28.6139&lon=77.2090&radius_m=5000&limit=5
```

| Parameter | Type | Description |
|---|---|---|
| `disease` | `string` | Predicted disease label |
| `lat` | `float` | Client latitude |
| `lon` | `float` | Client longitude |
| `radius_m` | `int` | Search radius in meters (default: 5000) |
| `limit` | `int` | Max results (default: 5, max: 20) |

---

### Authentication

```http
POST /api/v1/auth/google
```

Exchanges a Google ID token for a signed JWT access token.

---

### Feedback

```http
POST /api/v1/feedback          # Submit feedback (anonymous or authenticated)
GET  /api/v1/feedback/me       # Get your feedback history (requires Bearer token)
```

---

## 🛠️ Tech Stack

### Frontend
| Technology | Purpose |
|---|---|
| Next.js 16 | React framework with App Router |
| React 19 | UI library |
| TypeScript 5 | Type safety |
| Tailwind CSS 4 | Utility-first styling |
| shadcn/ui | Accessible component library |
| Redux Toolkit | Global state management |
| NextAuth.js | Google OAuth authentication |
| Axios | HTTP client |
| Lucide React | Icon library |

### Backend
| Technology | Purpose |
|---|---|
| FastAPI | Async Python web framework |
| TensorFlow / Keras | Deep learning inference |
| MobileNetV2 | CNN base model (ImageNet pretrained) |
| MongoDB + Motor | Async NoSQL database |
| Google Auth | Token verification |
| python-jose | JWT creation & decoding |
| Pillow | Image pre-processing |
| OpenStreetMap Overpass | Free hospital geolocation API |

---

## ⚠️ Disclaimer

> This application is intended for **educational and research purposes only**. It is **not a substitute for professional medical advice, diagnosis, or treatment**. Always consult a qualified dermatologist or healthcare provider for any medical concerns.

---

## 📄 License

This project is licensed under the MIT License.

---

<div align="center">
Built with ❤️ using Next.js, FastAPI, and TensorFlow
</div>
```

This README covers:
- **Badges** for quick tech-stack identification
- **Feature table** with emoji icons
- **ASCII architecture diagram** showing data flow
- **Model architecture table** describing the CNN
- **Full setup guide** for both frontend and backend
- **API reference** with request/response examples
- **Tech stack tables** for both layers
- **22 supported disease classes** in a clean two-column layout
- **Medical disclaimer**This README covers:
- **Badges** for quick tech-stack identification
- **Feature table** with emoji icons
- **ASCII architecture diagram** showing data flow
- **Model architecture table** describing the CNN
- **Full setup guide** for both frontend and backend
- **API reference** with request/response examples
- **Tech stack tables** for both layers
- **22 supported disease classes** in a clean two-column layout
- **Medical disclaimer**