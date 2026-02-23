# app/app/main.py
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                     CATALOGUE STUDIO - FASTAPI BACKEND                        ║
╠══════════════════════════════════════════════════════════════════════════════╣
║ This is the main entry point for the FastAPI application.                     ║
║                                                                               ║
║ RESPONSIBILITIES:                                                             ║
║   1. Initialize the FastAPI app instance                                      ║
║   2. Register all API routers (upload, parse, export, etc.)                  ║
║   3. Configure CORS middleware for cross-origin requests                      ║
║   4. Mount static file directory for serving assets (images, PDFs)           ║
║   5. Initialize SQLite database on startup                                    ║
║                                                                               ║
║ STARTUP FLOW:                                                                 ║
║   uvicorn app.main:app → FastAPI() → init_db() → routers → middleware       ║
║                                                                               ║
║ API BASE URL: http://localhost:8000/api                                       ║
║ STATIC FILES: http://localhost:8000/data/{docId}/...                         ║
║ OWNER: pranz.m(pranjalMedhi)                                                  ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

import os
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

# Import routers - each handles a specific domain of the API
# These are registered as API routes under /api prefix
from app.routers import upload, parse, export, assets, datasets, templates

# Import storage utilities for data directory path
from app.services.storage import DATA_DIR

# Import database initializer to create tables on startup
from app.services.db import init_db

# ──────────────────────────────────────────────────────────────────────────────
# APPLICATION INITIALIZATION
# ──────────────────────────────────────────────────────────────────────────────

# Create FastAPI application instance with metadata
app = FastAPI(title="Catalogue POC")

# Initialize SQLite database tables on startup
# This creates the 'templates', 'datasets', 'dataset_rows' tables if they don't exist
init_db()

# ──────────────────────────────────────────────────────────────────────────────
# ROUTER REGISTRATION
# Each router adds endpoints under /api prefix
# Order matters for overlapping routes (more specific routes first)
# ──────────────────────────────────────────────────────────────────────────────

app.include_router(upload.router)      # POST /api/upload - PDF file upload
app.include_router(parse.router)       # POST /api/parse/{docId} - PDF parsing
app.include_router(assets.router)      # POST /api/asset/{docId} - Image upload
app.include_router(export.router)      # POST /api/export/{docId} - PDF generation
app.include_router(datasets.router)    # /api/dataset/*, /api/catalogue/* - Excel handling
app.include_router(templates.router)   # GET /api/templates - Template CRUD

# ──────────────────────────────────────────────────────────────────────────────
# CORS MIDDLEWARE
# Allow all origins for development - tighten for production!
# This enables the React frontend (localhost:5173) to call the API (localhost:8000)
# ──────────────────────────────────────────────────────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],           # In production, specify exact origins
    allow_credentials=True,        # Allow cookies/auth headers
    allow_methods=["*"],           # Allow all HTTP methods (GET, POST, etc.)
    allow_headers=["*"],           # Allow all headers
)

# ──────────────────────────────────────────────────────────────────────────────
# STATIC FILE SERVING
# Mount the data directory to serve document assets (backgrounds, images, PDFs)
# Example: GET /data/abc123/bg/page_0.png → serves app/data/abc123/bg/page_0.png
# ──────────────────────────────────────────────────────────────────────────────

os.makedirs(DATA_DIR, exist_ok=True)  # Ensure data directory exists
app.mount("/data", StaticFiles(directory=DATA_DIR), name="data")


# ──────────────────────────────────────────────────────────────────────────────
# HEALTH CHECK
# Simple probe endpoint for cloud platforms (Render, etc.)
# ──────────────────────────────────────────────────────────────────────────────

@app.get("/healthz", include_in_schema=False)
def healthz():
    return {"ok": True}


# ──────────────────────────────────────────────────────────────────────────────
# OPTIONAL FRONTEND STATIC SERVING (for single-service demo deploys)
# If a built React app exists, serve it from the same origin as the API.
# ──────────────────────────────────────────────────────────────────────────────

_env_dist = os.environ.get("CATALOGUE_WEB_DIST")
_frontend_dist = Path(_env_dist) if _env_dist else (Path(__file__).resolve().parents[2] / "web" / "dist")
if _frontend_dist.exists():
    app.mount("/", StaticFiles(directory=str(_frontend_dist), html=True), name="frontend")
