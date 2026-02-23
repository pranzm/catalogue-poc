# app/app/routers/export.py
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                      EXPORT ROUTER (Template → PDF Download)                 ║
╠══════════════════════════════════════════════════════════════════════════════╣
║ Generates the final PDF from the current editor state (template).            ║
║                                                                               ║
║ ENDPOINT:                                                                     ║
║   POST /api/export/{doc_id}                                                   ║
║     - Accepts optional JSON body with:                                       ║
║       • tpl: the full template state from the editor                         ║
║       • selectedPages: array of page indices to export                       ║
║       • datasetId: if provided, rebuilds pages from dataset rows             ║
║       • rows/rowIndexes: specific row indices to include                     ║
║     - Returns a downloadable PDF file as binary response                     ║
║                                                                               ║
║ EXPORT MODES:                                                                 ║
║   1. Simple Export:   tpl → compose_pdf → PDF bytes                          ║
║   2. Dataset Export:  tpl + dataset rows → build_template_for_rows →         ║
║                       compose_pdf → PDF bytes                                ║
║                                                                               ║
║ OWNER: pranz.m(pranjalMedhi)                                                  ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

from fastapi import APIRouter, Request, HTTPException, Response
from typing import Optional, List, Dict, Any

# Storage helpers for document directory and template persistence
from ..services.storage import get_doc_dir, load_template, save_template

# compose_pdf: the core PDF rendering engine (reportlab-based)
from ..services.composer import compose_pdf

# Database access for fetching dataset rows
from ..services.db import get_dataset

# build_template_for_rows: duplicates a template for each data row,
# substituting text placeholders and images
from ..services.fields import build_template_for_rows

# download_asset_from_url: fetches remote images and saves them locally
from ..services.storage import download_asset_from_url

# Template: the Pydantic model representing the full document structure
from ..models.template import Template

# All routes in this file are prefixed with /api and tagged for OpenAPI docs
router = APIRouter(prefix="/api", tags=["export"])


def _filter_pages(tpl: Template, selected: Optional[List[int]]) -> Template:
    """
    Filter the template to include only the user-selected page indices.

    Used when the user clicks "Export Selected" instead of "Export All".
    If no selection is provided, returns the full template unchanged.

    Args:
        tpl: The full template with all pages
        selected: List of page indices the user wants to export (0-based)

    Returns:
        A new Template containing only the selected pages, re-indexed from 0
    """
    if not selected:
        return tpl

    # Convert selected indices to a set for O(1) lookup
    keep = set(int(i) for i in selected)

    # Keep only pages whose pageIndex is in the selection set
    pages = [p for p in tpl.pages if int(getattr(p, "pageIndex", -1)) in keep]
    if not pages:
        return tpl  # Safety: if nothing matched, export everything

    # Re-number the kept pages sequentially (0, 1, 2, ...)
    # so the PDF composer doesn't have gaps in page numbering
    for i, p in enumerate(pages):
        p.pageIndex = i

    return Template(docId=tpl.docId, pages=pages)


def _sanitize_items_inplace(tpl: Template) -> None:
    """
    Remove invisible or zero-sized items from all pages (in-place).

    This is a defensive guard to ensure that:
    - Items the user deleted (which might have width/height set to 0) don't
      appear in the exported PDF
    - Items marked as invisible are excluded

    Modifies the template in place for performance (avoids deep copying).
    """
    for p in tpl.pages:
        cleaned = []
        for it in p.items:
            # Skip items explicitly marked invisible
            if getattr(it, "visible", True) is False:
                continue

            # Skip items with negligible dimensions (effectively deleted)
            w = float(getattr(it, "w", 0.0) or 0.0)
            h = float(getattr(it, "h", 0.0) or 0.0)
            if w <= 0.01 or h <= 0.01:
                continue

            cleaned.append(it)
        p.items = cleaned


@router.post("/export/{doc_id}")
async def export_pdf(doc_id: str, request: Request):
    """
    Generate and download a PDF from the current editor state.

    Flow:
      1. Read JSON payload (template state, page selection, dataset info)
      2. Use client-sent template if available, otherwise load from disk
      3. If a dataset is linked, generate per-row pages from the template
      4. Remove invisible/zero-sized items
      5. Filter to only selected pages (if any)
      6. Call compose_pdf() to render the final PDF
      7. Return the PDF as a downloadable file
    """
    # Get the document directory path (where assets and backgrounds live)
    doc_dir = get_doc_dir(doc_id)

    # --- Step 1: Parse the JSON payload from the request body ---
    payload: Dict[str, Any] = {}
    if request.headers.get("content-type", "").startswith("application/json"):
        try:
            payload = await request.json()
        except Exception:
            payload = {}

    # Which pages should be included? (None = all pages)
    selected = payload.get("selectedPages") or payload.get("pages") or None

    # --- Step 2: Get the template to export ---
    # The frontend sends the live editor state as `tpl` (preferred, most up-to-date).
    # If not provided, fall back to the last saved version on disk.
    if "tpl" in payload and payload["tpl"]:
        try:
            tpl_base = Template.parse_obj(payload["tpl"])
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Invalid 'tpl': {e}")
        # Save the editor state to disk so it persists
        save_template(doc_id, tpl_base)
    else:
        tpl_base = load_template(doc_id)

    # --- Step 3: If a dataset is linked, merge data rows into the template ---
    # This creates N copies of the template pages (one per row), with
    # text placeholders replaced by actual data and images swapped out.
    dataset_id = payload.get("datasetId")
    row_indexes = payload.get("rows") or payload.get("rowIndexes") or None
    if dataset_id:
        # Fetch the dataset from SQLite
        ds = get_dataset(int(dataset_id))
        if not ds:
            raise HTTPException(404, "dataset not found")
        rows = ds.get("rows", [])

        # If specific row indices were requested, filter to only those
        if row_indexes:
            try:
                idx = set(int(i) for i in row_indexes)
                rows = [r for i, r in enumerate(rows) if i in idx]
            except Exception:
                pass  # If parsing fails, use all rows
        if not rows:
            raise HTTPException(400, "no rows selected for dataset export")

        # Build a new template with one set of pages per data row
        # download_asset: callback to fetch remote images and save locally
        tpl, _page_count = build_template_for_rows(
            tpl_base,
            rows,
            download_asset=lambda url: download_asset_from_url(doc_id, url),
        )
    else:
        tpl = tpl_base

    # --- Step 4 & 5: Clean up and filter pages ---
    _sanitize_items_inplace(tpl)    # Remove zero-sized / invisible items
    tpl = _filter_pages(tpl, selected)  # Keep only selected pages

    # --- Step 6 & 7: Render PDF and return as downloadable file ---
    pdf_bytes = compose_pdf(tpl, doc_dir)
    headers = {
        "Content-Disposition": f'attachment; filename="{doc_id}.pdf"',
        "Content-Type": "application/pdf",
    }
    return Response(content=pdf_bytes, media_type="application/pdf", headers=headers)
