# app/app/routers/assets.py
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                       ASSETS ROUTER (Image Upload)                           ║
╠══════════════════════════════════════════════════════════════════════════════╣
║ Allows the user to upload replacement images for the canvas editor.          ║
║                                                                               ║
║ ENDPOINT:                                                                     ║
║   POST /api/asset/{doc_id}                                                    ║
║     - Accepts a single image file (png/jpg/jpeg/svg)                         ║
║     - Saves it to data/{doc_id}/assets/{sanitized_filename}                  ║
║     - Returns { "assetId": "<filename>" }                                    ║
║                                                                               ║
║ USE CASE:                                                                     ║
║   When the user clicks "Replace Image" in the Inspector panel, the           ║
║   frontend calls this endpoint, then updates the canvas item's assetId       ║
║   with the returned filename so the new image displays on the canvas.        ║
║                                                                               ║
║ OWNER: pranz.m(pranjalMedhi)                                                  ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

import os
from fastapi import APIRouter, UploadFile, File, HTTPException

# asset_save_path: generates a unique, sanitized file path in the assets directory
# ensure_doc_dir: creates the document directory structure if it doesn't exist
from ..services.storage import asset_save_path, ensure_doc_dir

# All routes in this file are prefixed with /api
router = APIRouter(prefix="/api")


@router.post("/asset/{doc_id}")
async def add_asset(doc_id: str, file: UploadFile = File(...)):
    """
    Upload a new image asset for a document.

    Called from the Inspector panel when a user wants to replace
    an image item on the canvas with a new picture.

    Flow:
      1. Extract file extension and validate it's an allowed image type
      2. Generate a unique, collision-safe filename in the assets folder
      3. Save the uploaded bytes to disk
      4. Return the asset ID (filename) — the frontend sets this as
         the item's assetId property so the canvas renders the new image
    """
    # Step 1: Validate file type — only common image formats allowed
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in (".png", ".jpg", ".jpeg", ".svg"):
        raise HTTPException(400, "Only png/jpg/svg")

    # Step 2: Generate a safe filesystem path for the asset
    # asset_save_path() sanitizes the filename and handles collisions
    # (if same name exists, it appends _1, _2, etc.)
    # Returns: (asset_id, full_disk_path)
    asset_id, disk = asset_save_path(doc_id, file.filename)

    # Step 3: Write the uploaded image bytes to disk
    with open(disk, "wb") as f:
        f.write(await file.read())

    # Step 4: Return the asset ID (just the filename, not the full path)
    # The frontend uses this to set item.assetId, and the canvas
    # loads the image from /data/{doc_id}/assets/{assetId}
    return {"assetId": asset_id}
