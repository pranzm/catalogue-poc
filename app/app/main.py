# app/app/main.py
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
# use absolute imports
from app.routers import upload, parse, export, assets
from app.services.storage import DATA_DIR

app = FastAPI(title="Catalogue POC")
app.include_router(upload.router)
app.include_router(parse.router)
app.include_router(assets.router)
app.include_router(export.router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_credentials=True,
    allow_methods=["*"], allow_headers=["*"],
)

# Serve per-doc static data to the frontend (images, etc.)
os.makedirs(DATA_DIR, exist_ok=True)
app.mount("/data", StaticFiles(directory=DATA_DIR), name="data")
