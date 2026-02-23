# app/app/routers/upload.py
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                         UPLOAD ROUTER (PDF Ingestion)                        ║
╠══════════════════════════════════════════════════════════════════════════════╣
║ Handles the very first step in the PDF pipeline: accepting a PDF upload      ║
║ from the frontend and saving it to disk.                                     ║
║                                                                               ║
║ ENDPOINT:                                                                     ║
║   POST /api/upload                                                            ║
║     - Accepts a single file upload (multipart/form-data, field name "pdf")   ║
║     - Validates file extension (.pdf only)                                    ║
║     - Generates a unique document ID (UUID)                                  ║
║     - Creates document directory structure: data/{docId}/                     ║
║     - Saves PDF to: data/{docId}/{docId}.pdf                                 ║
║     - Returns: { "docId": "<uuid>" }                                         ║
║                                                                               ║
║ WHAT HAPPENS NEXT:                                                            ║
║   Frontend calls POST /api/parse/{docId} to extract text & images.           ║
║                                                                               ║
║ OWNER: pranz.m(pranjalMedhi)                                                  ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

from fastapi import APIRouter, UploadFile, File, HTTPException

# Import storage helpers that manage the document directory structure
# - new_doc_id(): generates a UUID string for uniquely identifying this document
# - ensure_doc_dir(): creates /data/{docId}/ with assets/ and bg/ sub-folders
# - pdf_path(): returns the full filesystem path: /data/{docId}/{docId}.pdf
from ..services.storage import new_doc_id, ensure_doc_dir, pdf_path

# All routes in this file are prefixed with /api
# So @router.post("/upload") becomes POST /api/upload
router = APIRouter(prefix="/api")


@router.post("/upload")
async def upload(pdf: UploadFile = File(...)):
    """
    Accept a PDF file upload from the frontend.

    Flow:
      1. Validate that the uploaded file has a .pdf extension
      2. Generate a unique document ID (UUID) — this ID is used everywhere
         to reference this document (in URLs, file paths, database records)
      3. Create directory structure on disk for this document
      4. Save the uploaded PDF bytes to disk
      5. Return the docId to the frontend so it can call /api/parse/{docId}
    """
    # Step 1: Only accept PDF files (basic extension check)
    if not pdf.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "Only PDF accepted")

    # Step 2: Generate a unique identifier for this document
    # This UUID will be used as the folder name and file prefix
    doc_id = new_doc_id()

    # Step 3: Create the directory structure:
    #   data/{doc_id}/
    #   data/{doc_id}/assets/   (for extracted images later)
    #   data/{doc_id}/bg/       (for page background PNGs later)
    ensure_doc_dir(doc_id)

    # Step 4: Read the uploaded file content and write it to disk
    # The file is saved as: data/{doc_id}/{doc_id}.pdf
    with open(pdf_path(doc_id), "wb") as f:
        f.write(await pdf.read())

    # Step 5: Return the document ID — the frontend needs this
    # to call the next endpoint: POST /api/parse/{doc_id}
    return {"docId": doc_id}
