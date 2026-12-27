from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

from analyzer import analyze_request, get_llm_config

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(
    title="BriefReady",
    description="Convert vague client requests into structured, ambiguity-checked project briefs.",
    version="1.1.0",
)


class AnalyzeRequest(BaseModel):
    request_text: str = Field(..., min_length=1, max_length=50000, description="Raw client chat or email request.")
    project_type: str = Field(default="website", description="Project template: website, mobile_app, or graphic_ui.")
    use_ai: bool = Field(default=False, description="Whether to attempt Live Adaption AI mode when configured.")


@app.get("/api/health")
def health_check() -> dict[str, Any]:
    config = get_llm_config()
    return {
        "status": "ok",
        "ai_configured": bool(config),
        "ai_model": config["display_model"] if config else None,
    }


@app.post("/api/analyze")
def analyze_endpoint(payload: AnalyzeRequest) -> dict[str, Any]:
    text = payload.request_text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="request_text must not be empty.")
    return analyze_request(
        payload.request_text,
        project_type=payload.project_type,
        use_ai=payload.use_ai,
    )


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
def serve_index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")
