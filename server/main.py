from fastapi import FastAPI

app = FastAPI()

@app.get("/")
def check_health():
    return {"status": "Active", "message": "Backend is running smoothly!"}

@app.get("/test")
def test_connection():
    return {"result": "Connection successful", "project": "Skin Disease Detection"}