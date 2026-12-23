import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator
from backend.analysis import analyze_text

app = FastAPI(title="SENTRIX API", version="0.1.0")
origins = [origin.strip() for origin in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if origin.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["GET", "POST"], allow_headers=["Content-Type"])

class TextRequest(BaseModel):
    text: str = Field(min_length=1, max_length=50000)

    @field_validator("text")
    @classmethod
    def reject_blank_text(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Text must contain at least one non-whitespace character.")
        if len(value.strip()) < 3:
            raise ValueError("Text must contain at least 3 non-whitespace characters.")
        return value

@app.get("/api/health")
def health():
    return {"status": "ok", "analysis": "transparent baseline rules"}

@app.post("/api/analyze/text")
def analyze(request: TextRequest):
    return analyze_text(request.text)
