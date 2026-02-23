# app/app/routers/parse.py
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                         PARSE ROUTER (PDF → Template)                        ║
╠══════════════════════════════════════════════════════════════════════════════╣
║ Takes an uploaded PDF and extracts all text and images into an editable       ║
║ "template" — a JSON structure the frontend canvas can render and edit.        ║
║                                                                               ║
║ ENDPOINTS:                                                                    ║
║   POST /api/parse/{doc_id}                                                    ║
║     - Calls parser.py service to extract text items + image crops             ║
║     - Renders page backgrounds as PNGs                                       ║
║     - Saves template.json to disk + SQLite                                   ║
║     - Caches result in memory (TEMPLATES dict)                               ║
║     - Returns the complete Template object to the frontend                   ║
║                                                                               ║
║   GET /api/template/{doc_id}                                                  ║
║     - Returns the cached template (must call parse first)                    ║
║                                                                               ║
║ WHAT HAPPENS BEFORE:                                                          ║
║   POST /api/upload must be called first to upload the PDF.                   ║
║                                                                               ║
║ WHAT HAPPENS NEXT:                                                            ║
║   Frontend receives template JSON and displays it on the Konva canvas.       ║
║   User can then edit items and export via POST /api/export/{doc_id}.         ║
║                                                                               ║
║ OWNER: pranz.m(pranjalMedhi)                                                  ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

import os
from fastapi import APIRouter, HTTPException

# parse_to_template: the heavy lifter — opens the PDF, extracts text/images,
# builds page backgrounds, and returns a Template model
from app.services.parser import parse_to_template          # absolute

# pdf_path: returns filesystem path to the uploaded PDF
# ensure_doc_dir: creates the document directory if needed
from app.services.storage import pdf_path, ensure_doc_dir  # absolute

# save_template_record: persists the template to SQLite for later retrieval
from app.services.db import save_template_record

# All routes in this file are prefixed with /api
router = APIRouter(prefix="/api")

# In-memory cache of parsed templates.
# Key: doc_id (string), Value: template dict (JSON-serializable)
# WHY: Avoids re-parsing the PDF every time the frontend fetches the template.
# NOTE: This cache is NOT persistent — it's lost on server restart.
# For persistent access, templates are also saved to SQLite via save_template_record().
TEMPLATES = {}


@router.post("/parse/{doc_id}")
async def parse_doc(doc_id: str):
    """
    Parse an uploaded PDF into an editable template.

    Flow:
      1. Verify the PDF file exists on disk
      2. Call parse_to_template() which does the heavy lifting:
         - Opens the PDF with pdfplumber (text) + pypdfium2 (rendering)
         - Extracts text spans → ItemModel objects (with position, font, color)
         - Crops embedded images → saves as assets/*.png
         - Renders clean page backgrounds → saves as bg/page_N.png
         - Writes template.json to disk
      3. Cache the result in memory for fast GET access
      4. Also persist to SQLite database for long-term storage
      5. Return the full template to the frontend
    """
    # Check that the PDF was actually uploaded before trying to parse it
    if not os.path.exists(pdf_path(doc_id)):
        raise HTTPException(404, "doc not found")

    # Run the PDF parser service — this is the most CPU-intensive operation
    # in the entire application. It may take several seconds for large PDFs.
    tpl = parse_to_template(doc_id)

    # Cache the parsed template in memory (as a plain dict)
    # so GET /api/template/{doc_id} can return it instantly
    TEMPLATES[doc_id] = tpl.model_dump()

    # Also save to SQLite for persistence across server restarts
    save_template_record(doc_id, tpl)

    # Return the full template to the frontend
    return tpl


@router.get("/template/{doc_id}")
async def get_template(doc_id: str):
    """
    Retrieve a previously parsed template from the in-memory cache.

    NOTE: This only works if parse_doc() was called first during this
    server session. For persistent retrieval, use GET /api/templates/{doc_id}
    in the templates router instead.
    """
    tpl = TEMPLATES.get(doc_id)
    if not tpl:
        raise HTTPException(404, "template not found")
    return tpl
