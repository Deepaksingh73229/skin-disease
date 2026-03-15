from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from core.database import connect_db, close_db

# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------
from routes.google_auth_route import router as auth_router
from routes.hospital_route import router as hospital_router
from routes.predict_route import router as predict_router
from routes.feedback_route import router as feedback_router


# ---------------------------------------------------------------------------
# Lifespan
# ---------------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Starting up FastAPI server...")
    await connect_db()

    yield  # server handles requests here

    print("Shutting down FastAPI server...")
    await close_db()


# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------

app = FastAPI(
    lifespan=lifespan,
    title="Skin Disease Detection API",
    version="1.0.0",
    docs_url="/docs",       # Swagger UI  → http://localhost:8000/docs
    redoc_url="/redoc",     # ReDoc       → http://localhost:8000/redoc
)

# ---------------------------------------------------------------------------
# Middleware
# ---------------------------------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],   # tighten in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Register routers
# ---------------------------------------------------------------------------

app.include_router(auth_router)
app.include_router(predict_router)
app.include_router(hospital_router)
app.include_router(feedback_router)

# ---------------------------------------------------------------------------
# Health-check routes
# ---------------------------------------------------------------------------

@app.get("/", tags=["health"])
def check_health():
    return {"status": "Active", "message": "Backend is running smoothly!"}

@app.get("/test", tags=["health"])
def test_connection():
    return {"result": "Connection successful", "project": "Skin Disease Detection"}