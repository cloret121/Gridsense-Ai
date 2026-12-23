"""FastAPI entrypoint for GridSense AI backend."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.config import get_settings
from backend.routes import analytics, buildings, health, upload

settings = get_settings()

app = FastAPI(
    title="GridSense AI API",
    description=(
        "Smart Energy Digital Twin with Predictive Optimization: "
        "COLLECT → CLEAN → REPRESENT → PREDICT → DETECT → OPTIMIZE → VISUALIZE"
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router, prefix=settings.api_prefix)
app.include_router(buildings.router, prefix=settings.api_prefix)
app.include_router(upload.router, prefix=settings.api_prefix)
app.include_router(analytics.router, prefix=settings.api_prefix)


@app.get("/")
def root() -> dict:
    return {
        "service": "GridSense AI API",
        "docs": "/docs",
        "health": f"{settings.api_prefix}/health",
    }
