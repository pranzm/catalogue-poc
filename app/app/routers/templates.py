# app/app/routers/templates.py
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                   TEMPLATES ROUTER (Template CRUD & Row Application)         ║
╠══════════════════════════════════════════════════════════════════════════════╣
║ Manages template lifecycle: listing, retrieving, and applying Excel data     ║
║ to templates.                                                                ║
║                                                                               ║
║ ENDPOINTS:                                                                    ║
║   GET  /api/templates              - List all templates (built-in + saved)   ║
║   GET  /api/templates/{doc_id}     - Get a specific template by docId        ║
║   POST /api/template/{doc_id}/apply-row  - Apply one dataset row             ║
║   POST /api/template/{doc_id}/apply-all  - Apply all dataset rows            ║
║                                                                               ║
║ BUILT-IN TEMPLATES:                                                          ║
║   - "starter": Simple product card layout with standard fields               ║
║   - "modern": Dark-themed layout with accent strip and larger image          ║
║   Both are defined in code (not on disk) and have item IDs that match        ║
║   common Excel column names for automatic field mapping.                     ║
║                                                                               ║
║ ROW APPLICATION:                                                              ║
║   When a user links an Excel dataset and clicks "Apply Single Row" or        ║
║   "Apply All", these endpoints:                                              ║
║   1. Load the base template (built-in or from disk)                          ║
║   2. Fetch the dataset rows from SQLite                                      ║
║   3. Replace text items whose IDs match column names with row values         ║
║   4. Swap image items with embedded/linked images from the row               ║
║   5. Return the filled template for the frontend to render                   ║
║                                                                               ║
║ OWNER: pranz.m(pranjalMedhi)                                                  ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

from typing import Optional, List

from fastapi import APIRouter, HTTPException, Body

# Database functions for template and dataset persistence
from app.services.db import list_templates, load_template_record, get_dataset
from app.services.db import save_template_record

# Storage functions for loading templates from disk and downloading assets
from app.services.storage import load_template, download_asset_from_url, import_local_asset

# Field utilities for merging dataset rows into templates
from app.services.fields import apply_row_to_template, build_template_for_rows

# Pydantic model for the template structure
from app.models.template import Template

# All routes in this file are prefixed with /api
router = APIRouter(prefix="/api", tags=["templates"])


# ═══════════════════════════════════════════════════════════════════════════════
# BUILT-IN TEMPLATES
# These are defined in code (not on disk) and serve as the default starting
# point for users. Their item IDs ("Category", "Product Type", "SAP CODE", etc.)
# match common Excel column names so that field mapping works automatically.
# ═══════════════════════════════════════════════════════════════════════════════

def _starter_template() -> Template:
    """
    Built-in starter template matching the frontend LOCAL_STARTER.

    Layout: Simple product card with left-aligned image and text fields.
    Item IDs match common Excel column names for automatic field mapping:
      - "Category", "Product Type", "Description"
      - "embedded_image" (linked to row's embedded Excel image)
      - "Range", "MRP ROI", "SAP CODE", "Final Code"
    """
    items = [
        {"id": "Category", "type": "text", "x": 60, "y": 15, "w": 680, "h": 30, "content": "CATEGORY", "fontFamily": "Helvetica-Bold", "fontSize": 12, "color": "#64748b"},
        {"id": "Product Type", "type": "text", "x": 60, "y": 50, "w": 500, "h": 60, "content": "Product Name", "fontFamily": "Helvetica-Bold", "fontSize": 32},
        {"id": "Description", "type": "text", "x": 60, "y": 110, "w": 480, "h": 40, "content": "Product description here", "fontSize": 18, "color": "#475569"},
        {"id": "embedded_image", "type": "image", "x": 60, "y": 170, "w": 260, "h": 260, "assetId": None},
        {"id": "Range", "type": "text", "x": 340, "y": 170, "w": 380, "h": 60, "content": "Range / Category", "fontSize": 14},
        {"id": "MRP ROI", "type": "text", "x": 340, "y": 250, "w": 200, "h": 40, "content": "₹0.00", "fontSize": 24, "fontFamily": "Helvetica-Bold"},
        {"id": "SAP CODE", "type": "text", "x": 340, "y": 310, "w": 200, "h": 36, "content": "SKU-CODE", "fontSize": 14, "color": "#2563eb"},
        {"id": "Final Code", "type": "text", "x": 340, "y": 350, "w": 200, "h": 36, "content": "Final Code", "fontSize": 12, "color": "#64748b"},
    ]
    return Template.model_validate({
        "docId": "starter",
        "pages": [{
            "pageIndex": 0,
            "width": 800,
            "height": 1100,
            "bg": None,
            "items": items,
        }]
    })


def _modern_template() -> Template:
    """
    Built-in modern template matching the frontend LOCAL_MODERN.

    Layout: Dark-themed with a full-width accent strip (#1e293b) behind
    the product name, larger centered image, and pricing at the bottom.
    Includes "MRP SOUTH" field for dual-region pricing.
    """
    items = [
        {"id": "Category", "type": "text", "x": 60, "y": 20, "w": 680, "h": 30, "content": "CATEGORY", "fontFamily": "Helvetica-Bold", "fontSize": 14, "color": "#94a3b8"},
        # This "bg_accent" item is a text item with no content and a dark background
        # color — it acts as a decorative strip behind the product name
        {"id": "bg_accent", "type": "text", "x": 0, "y": 50, "w": 800, "h": 350, "content": "", "bg": "#1e293b"},
        {"id": "Product Type", "type": "text", "x": 60, "y": 80, "w": 680, "h": 70, "content": "PRODUCT NAME", "fontFamily": "Helvetica-Bold", "fontSize": 48, "color": "#ffffff"},
        {"id": "Description", "type": "text", "x": 60, "y": 160, "w": 680, "h": 40, "content": "Product description here", "fontSize": 20, "color": "#94a3b8"},
        {"id": "embedded_image", "type": "image", "x": 100, "y": 240, "w": 600, "h": 400, "assetId": None},
        {"id": "Range", "type": "text", "x": 60, "y": 680, "w": 300, "h": 50, "content": "Category / Range", "fontSize": 16, "color": "#334155"},
        {"id": "SAP CODE", "type": "text", "x": 400, "y": 680, "w": 340, "h": 40, "content": "SKU: SAP-CODE", "fontSize": 14, "color": "#475569"},
        {"id": "Final Code", "type": "text", "x": 400, "y": 720, "w": 340, "h": 40, "content": "Code: FINAL-CODE", "fontSize": 14, "color": "#475569"},
        {"id": "MRP ROI", "type": "text", "x": 60, "y": 820, "w": 200, "h": 60, "content": "₹0.00", "fontSize": 36, "fontFamily": "Helvetica-Bold", "color": "#0f172a"},
        {"id": "MRP SOUTH", "type": "text", "x": 280, "y": 840, "w": 200, "h": 30, "content": "South: ₹0.00", "fontSize": 14, "color": "#64748b"},
    ]
    return Template.model_validate({
        "docId": "modern",
        "pages": [{
            "pageIndex": 0,
            "width": 800,
            "height": 1100,
            "bg": None,
            "items": items,
        }]
    })


# ═══════════════════════════════════════════════════════════════════════════════
# LIST & GET ENDPOINTS
# ═══════════════════════════════════════════════════════════════════════════════

@router.get("/templates")
async def list_all_templates():
    """
    List all available templates (built-in + user-saved).

    The built-in templates ("starter" and "modern") are always included
    at the top of the list. User-saved templates from [SQLite are appended.
    """
    # Start with the two built-in templates
    templates = [
        {"docId": "starter", "name": "Starter template", "updatedAt": 0.0},
        {"docId": "modern", "name": "Modern template", "updatedAt": 0.0},
    ] + list_templates()  # Append user-saved templates from SQLite
    return {"templates": templates}


@router.get("/templates/{doc_id}")
async def get_template_record(doc_id: str):
    """
    Retrieve a specific template by its document ID.

    Priority:
      1. If doc_id is "starter" or "modern", return the built-in template
      2. If the template exists in SQLite, return it from there
      3. Fallback: load from disk (template.json) and persist to SQLite
    """
    # Check built-in templates first
    if doc_id == "starter":
        tpl = _starter_template()
        return {"docId": "starter", "template": tpl.model_dump()}
    if doc_id == "modern":
        tpl = _modern_template()
        return {"docId": "modern", "template": tpl.model_dump()}

    # Try loading from SQLite database
    rec = load_template_record(doc_id)
    if rec:
        return rec

    # Fallback: load from disk and persist to SQLite for future access
    tpl = load_template(doc_id)
    save_template_record(doc_id, tpl)
    return {"docId": doc_id, "template": tpl.model_dump()}


# ═══════════════════════════════════════════════════════════════════════════════
# ROW APPLICATION ENDPOINTS
# These endpoints merge Excel data into templates for preview and export.
# ═══════════════════════════════════════════════════════════════════════════════

@router.post("/template/{doc_id}/apply-row")
async def apply_dataset_row(doc_id: str, datasetId: int = Body(...), rowIndex: int = Body(...), imageField: Optional[str] = Body(default=None)):
    """
    Apply a single dataset row to a template for preview.

    Called when the user enters a row number and clicks "Apply Single Row"
    in the sidebar. Replaces text items whose IDs match column names with
    the actual data from that row.

    Args:
        doc_id: Template to apply to ("starter", "modern", or a custom docId)
        datasetId: ID of the dataset in SQLite
        rowIndex: Which row (0-based) to apply
        imageField: Optional column name to use for image source
                    (e.g., "embedded_image" or a URL column name)
    """
    # Step 1: Load the base template (built-in or from disk)
    if doc_id == "starter":
        tpl = _starter_template()
    elif doc_id == "modern":
        tpl = _modern_template()
    else:
        tpl = load_template(doc_id)

    # Step 2: Fetch the dataset from SQLite
    ds = get_dataset(int(datasetId))
    if not ds:
        raise HTTPException(404, "dataset not found")
    rows = ds.get("rows") or []

    # Step 3: Validate the row index
    if rowIndex < 0 or rowIndex >= len(rows):
        raise HTTPException(400, "rowIndex out of range")

    # Helper: download remote images or copy local assets into the doc folder
    def _fetch(val: str) -> str:
        if val.startswith("http://") or val.startswith("https://"):
            return download_asset_from_url(doc_id, val)
        return import_local_asset(doc_id, val)

    # Step 4: Apply the row data to the template
    # - Text items with matching IDs/names get their content replaced
    # - Image items get their assetId updated based on the imageField column
    filled = apply_row_to_template(tpl, rows[rowIndex], doc_id, _fetch, imageField)
    return filled


@router.post("/template/{doc_id}/apply-all")
async def apply_all_rows(doc_id: str, datasetId: int = Body(...), rowIndexes: Optional[List[int]] = Body(default=None), imageField: Optional[str] = Body(default=None)):
    """
    Apply ALL dataset rows to a template, generating one page per row.

    Called when the user clicks "Apply All & Export". Creates a multi-page
    template where each page is a copy of the base template filled with
    data from a different row.

    For the "starter" template, multiple rows are packed onto a single
    page to avoid generating hundreds of pages.

    Args:
        doc_id: Template to duplicate and fill
        datasetId: ID of the dataset in SQLite
        rowIndexes: Optional list of specific rows to include (0-based)
        imageField: Optional column name to use for image source
    """
    print(f"[apply-all] doc={doc_id} dataset={datasetId} starting")

    # Step 1: Load the base template
    if doc_id == "starter":
        tpl = _starter_template()
    elif doc_id == "modern":
        tpl = _modern_template()
    else:
        tpl = load_template(doc_id)

    # Step 2: Fetch dataset from SQLite
    ds = get_dataset(int(datasetId))
    if not ds:
        raise HTTPException(404, "dataset not found")
    rows = ds.get("rows") or []

    # Step 3: If specific row indices were requested, filter to only those
    if rowIndexes:
        try:
            keep = set(int(i) for i in rowIndexes)
            rows = [r for i, r in enumerate(rows) if i in keep]
        except Exception:
            pass  # If parsing fails, use all rows

    # Step 4: Filter out rows with no meaningful data
    # This prevents generating blank pages for empty Excel rows
    def _row_has_data(r: dict) -> bool:
        """Check if a row has at least some product-related content."""
        # Normalize all keys for case-insensitive matching
        norm = { (k or "").strip().lower().replace(" ", "_"): (str(v).strip() if v is not None else "") for k, v in r.items() }

        # Check for common product/code/description fields
        product_keys = {"product_type", "product", "product_name", "name"}
        code_keys = {"sap_code", "final_code", "master_code", "code"}
        desc_keys = {"description", "desc"}
        if any(norm.get(k) for k in product_keys):
            return True
        if any(norm.get(k) for k in code_keys):
            return True
        if any(norm.get(k) for k in desc_keys):
            return True

        # Fallback: if at least 2 fields have non-empty values, keep the row
        non_empty = [v for v in norm.values() if v]
        return len(non_empty) >= 2

    rows = [r for r in rows if _row_has_data(r)]
    if not rows:
        raise HTTPException(400, "no rows with data to apply")

    print(f"[apply-all] doc={doc_id} dataset={datasetId} rows={len(rows)} applying...")

    # Helper: download remote images or copy local assets
    def _fetch(val: str) -> str:
        if val.startswith("http://") or val.startswith("https://"):
            return download_asset_from_url(doc_id, val)
        return import_local_asset(doc_id, val)

    # Step 5: Build the multi-page template with one page per row
    # (or packed pages for the "starter" template)
    filled, _count = build_template_for_rows(
        tpl,
        rows,
        download_asset=_fetch,
        image_field=imageField,
    )
    print(f"[apply-all] doc={doc_id} dataset={datasetId} completed with pages={len(filled.pages)}")
    return filled
