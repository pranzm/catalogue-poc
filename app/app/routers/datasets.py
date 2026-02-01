from typing import Any, Dict, List, Optional
import logging
from io import BytesIO
import re
import uuid
import os
import time
from pathlib import Path
from pydantic import BaseModel

from fastapi import APIRouter, File, UploadFile, HTTPException, Query, Body
from fastapi.responses import Response
from openpyxl import load_workbook

from app.services.db import save_dataset, list_datasets, get_dataset, save_template_record, update_dataset_rows
from app.services.fields import extract_fields
from app.services.storage import save_asset, load_template, new_doc_id, ensure_doc_dir, asset_dir, save_template
from app.services.category_parser import parse_excel_hierarchy, get_hierarchy_summary
from app.services.page_templates import generate_catalogue_template
from app.services.composer import compose_pdf

router = APIRouter(prefix="/api", tags=["datasets"])


def _normalize_cell(v: Any) -> str:
    if v is None:
        return ""
    if isinstance(v, (int, float)):
        # keep integers clean
        if float(v).is_integer():
            return str(int(v))
        return str(v)
    return str(v).strip()


def _normalize_key(k: str) -> str:
    # Collapse multiple non-alphanumeric chars into single underscore
    # e.g. "Product  Name" -> "product_name"
    return re.sub(r'[^a-z0-9]+', '_', (k or "").strip().lower()).strip('_')


def _has_product_data(row_dict: Dict[str, str], strict: bool = True) -> bool:
    """Check if a row has valid product data. In strict mode, requires a price field."""
    norm = { _normalize_key(k): v for k, v in row_dict.items() if v }
    
    product_keys = {"product_type", "product", "product_name", "name", "item_name", "item", "description_1"}
    code_keys = {"sap_code", "final_code", "master_code", "code", "model_no", "model", "sku"}
    price_keys = {"mrp", "price", "mrp_roi", "mrp_south", "cost"}
    
    # Check for direct key matches
    pk_present = any(k in norm for k in product_keys)
    ck_present = any(k in norm for k in code_keys)
    price_present = any(k in norm for k in price_keys)
    
    if strict:
        # STRICT MODE: Require BOTH (product name OR code) AND price
        has_identity = pk_present or ck_present
        return has_identity and price_present
    else:
        # Loose mode: just check for enough data (3+ non-empty cells)
        non_empty = [v for v in norm.values() if v]
        return len(non_empty) >= 3



def _parse_workbook(doc_id: str, wb, selected_indices: Optional[List[int]] = None, skip_hyperlinks: bool = False) -> Dict[str, List[Dict[str, str]]]:
    """
    Parse workbook to extract rows.
    - skip_hyperlinks=True: Fast mode for preview (skip slow hyperlink extraction)
    - skip_hyperlinks=False: Full mode for finalize (extract hyperlinks for image URLs)
    """
    t0 = time.time()
    print(f"[TIMING] _parse_workbook started for doc {doc_id} (skip_hyperlinks={skip_hyperlinks})", flush=True)
    sheet = wb.active
    
    # Use values_only=True for much faster iteration when we don't need cell metadata
    # Limit to first 50 columns to avoid picking up lookup tables in far-right columns
    MAX_COLS = 50
    print(f"[TIMING] Starting iter_rows(max_col={MAX_COLS})...", flush=True)
    if skip_hyperlinks:
        # FAST: Just get values, no cell objects
        rows = list(sheet.iter_rows(values_only=True, max_col=MAX_COLS))
    else:
        # SLOW: Need full cell objects for hyperlinks
        rows = list(sheet.iter_rows(max_col=MAX_COLS))
    t1 = time.time()
    print(f"[TIMING] iter_rows() took {t1-t0:.2f}s, found {len(rows)} rows", flush=True)

    if not rows:
        return {"fields": [], "rows": []}

    # 1. Identify Header Row
    header_idx = 0
    header_row = []
    
    # Look for the header row: needs 10+ non-empty strings OR common header keywords
    # This avoids metadata rows that might have 3-4 strings
    common_header_keywords = {"category", "product", "description", "code", "price", "mrp", "sku", "name", "type"}
    
    for i, r in enumerate(rows[:30]):  # Search first 30 rows
        if skip_hyperlinks:
            vals = [_normalize_cell(v) for v in r]
        else:
            vals = [_normalize_cell(c.value) for c in r]
        non_empty_str = [x for x in vals if x and len(x) > 1]
        
        # Check if this looks like a header row
        # Option 1: Has 10+ non-empty strings (likely a real data/header row)
        # Option 2: Contains common header keywords
        lower_vals = {v.lower() for v in non_empty_str}
        has_header_keywords = len(lower_vals & common_header_keywords) >= 2
        
        if len(non_empty_str) >= 10 or (len(non_empty_str) >= 5 and has_header_keywords):
            header_idx = i
            header_row = vals
            print(f"[DEBUG] Using row {i} as header (has {len(non_empty_str)} strings, keywords={has_header_keywords})", flush=True)
            break
            
    if not header_row and rows:
        if skip_hyperlinks:
            header_row = [_normalize_cell(v) for v in rows[0]]
        else:
            header_row = [_normalize_cell(c.value) for c in rows[0]]

    headers = [h if h else f"col_{i}" for i, h in enumerate(header_row)]
    
    # Log headers for debugging
    print(f"[DEBUG] Headers found: {headers[:10]}{'...' if len(headers) > 10 else ''}", flush=True)
    
    # Map row index to data index to attach images later
    row_map = {} 
    
    # First pass: collect potentially valid rows
    raw_rows = []
    print(f"[TIMING] Starting first pass (raw row collection)...", flush=True)
    t2 = time.time()
    
    # Identify image columns once (for hyperlink extraction)
    image_col_indices = set()
    if not skip_hyperlinks:
        for col_idx, h in enumerate(headers):
            nkey = _normalize_key(h)
            if nkey in {"image_in_catalogue", "image", "image_url", "catalogue_location", "photo"}:
                image_col_indices.add(col_idx)
    
    for i, row in enumerate(rows[header_idx + 1:], start=header_idx + 1):
        vals = {}
        has_val = False
        
        if skip_hyperlinks:
            # FAST PATH: values_only mode
            for col_idx, val in enumerate(row):
                cell_val = _normalize_cell(val)
                if col_idx < len(headers):
                    vals[headers[col_idx]] = cell_val
                else:
                    vals[f"col_{col_idx}"] = cell_val
                if cell_val:
                    has_val = True
        else:
            # SLOW PATH: need cell objects for hyperlinks
            for col_idx, cell in enumerate(row):
                val = _normalize_cell(cell.value)
                if col_idx < len(headers):
                    vals[headers[col_idx]] = val
                else:
                    vals[f"col_{col_idx}"] = val
                if val:
                    has_val = True
                
                # OPTIMIZED: Only check hyperlinks for image columns
                if col_idx in image_col_indices:
                    href = getattr(cell, "hyperlink", None)
                    if href and href.target:
                        vals["image_url"] = href.target
        
        if has_val:
            raw_rows.append((i, vals))

    print(f"[TIMING] First pass done. Collected {len(raw_rows)} raw rows. Took {time.time()-t2:.2f}s", flush=True)
    
    # Second pass: Apply Strict Filter
    print(f"[TIMING] Starting strict filter...", flush=True)
    t3 = time.time()
    valid_rows = []
    # If selected_indices is provided, we ONLY use those indices from raw_rows
    # Note: selected_indices refers to the index in the PREVIEW list, which corresponds to raw_rows if we return unfiltered raw_rows in preview.
    # Actually, preview should likely return the filtered list?
    # Let's assume preview returns the filtered list. So selected_indices are indices into the results of this filtering logic.
    
    # Wait, if we filter first, the indices change. 
    # Strategy: 
    # 1. Preview returns the "Valid Rows" (Strict or Loose).
    # 2. User selects from "Valid Rows".
    # 3. Finalize expects indices of "Valid Rows".
    
    temp_valid_rows = []
    for (ridx, rdata) in raw_rows:
        if _has_product_data(rdata, strict=True):
            temp_valid_rows.append((ridx, rdata))
            
    # Fallback: If strict filtered to 0, use Loose Filter
    if not temp_valid_rows and raw_rows:
        logging.warning("Strict filter returned 0 rows. Falling back to loose filter.")
        for (ridx, rdata) in raw_rows:
            if _has_product_data(rdata, strict=False):
                temp_valid_rows.append((ridx, rdata))
    
    # Now finalize valid_rows based on selection
    final_data_rows = []
    
    if selected_indices is not None:
        # Filter based on selection
        selected_set = set(selected_indices)
        for idx, (ridx, rdata) in enumerate(temp_valid_rows):
            if idx in selected_set:
                row_map[ridx] = len(final_data_rows)
                final_data_rows.append(rdata)
    else:
        # Use all
        for (ridx, rdata) in temp_valid_rows:
            row_map[ridx] = len(final_data_rows)
            final_data_rows.append(rdata)
            
    data_rows = final_data_rows
    print(f"[TIMING] Filtering done. Final rows: {len(data_rows)}. Filtering took {time.time()-t3:.2f}s", flush=True)

    # Extract embedded images and map to rows (by anchor row/col)
    # Only do this if we have rows and the workbook supports images (read_only=False)
    # Check if 'sheet' has '_images' (it won't in read_only=True usually, or will be empty)
    if hasattr(sheet, "_images") and data_rows:
        try:
            images = getattr(sheet, "_images", [])
            total_imgs = len(images)
            if total_imgs > 0:
                logging.info(f"[TIMING] Found {total_imgs} images. Starting extraction...")
                t_img_start = time.time()
                
                for i, img in enumerate(images):
                    if i % 10 == 0:
                        logging.info(f"[TIMING] Processing image {i+1}/{total_imgs}... (Elapsed: {time.time()-t_img_start:.2f}s)")
                    try:
                        anchor = getattr(img, "anchor", None)
                        if anchor is None or not hasattr(anchor, "_from"):
                            continue
                        row_idx = anchor._from.row  # 0-based
                        col_idx = anchor._from.col
                        
                        # CRITICAL OPTIMIZATION:
                        # Only extract if this row is in our target dataset
                        data_idx = row_map.get(row_idx)
                        if data_idx is None:
                            continue
                        
                        fmt = "png"
                        if hasattr(img, "format") and img.format:
                            fmt = img.format.lower()
                        name = getattr(img, "path", None) or f"embedded.{fmt}"
                        img_bytes = img._data()
                        asset_rel = save_asset(doc_id, name, img_bytes)
                        # set by column header if available
                        if col_idx < len(headers):
                            col_name = headers[col_idx]
                            data_rows[data_idx][col_name] = asset_rel
                        # also set a generic field
                        data_rows[data_idx]["embedded_image"] = asset_rel
                    except Exception as e:
                        logging.warning(f"Failed to extract image: {e}")
                        continue
                logging.info(f"Extracted {len(images)} images")
                if "embedded_image" not in headers:
                    headers.append("embedded_image")
        except Exception:
            pass
    
    return {"fields": headers, "rows": data_rows}


# --- Selective Import Extensions ---
# IMPORTANT: These routes MUST be defined BEFORE /dataset/{doc_id} because FastAPI matches routes in order!

class FinalizeRequest(BaseModel):
    tempId: str
    docId: str
    name: str = "excel-import"
    selectedIndices: Optional[List[int]] = None

TEMP_DIR = Path("data/temp")
TEMP_DIR.mkdir(parents=True, exist_ok=True)

@router.post("/dataset/preview")
async def preview_dataset(doc_id: str, file: UploadFile = File(...)):
    print(f"[TIMING] >>>>>>> PREVIEW ENDPOINT CALLED for {file.filename} <<<<<<", flush=True)
    if not file.filename.lower().endswith(("xlsx", "xlsm", "xltx", "xltm")):
        raise HTTPException(400, "Only Excel .xlsx/.xlsm files are supported")
    
    temp_id = str(uuid.uuid4())
    temp_path = TEMP_DIR / f"{temp_id}.xlsx"
    
    content = await file.read()
    with open(temp_path, "wb") as f:
        f.write(content)
        
    try:
        # FAST LOAD: read_only=True, keep_links=False
        print(f"[TIMING] preview_dataset: load_workbook STARTING (read_only=True)...", flush=True)
        t0 = time.time()
        wb = load_workbook(filename=BytesIO(content), read_only=True, data_only=True, keep_links=False, keep_vba=False)
        print(f"[TIMING] preview_dataset: load_workbook took {time.time()-t0:.2f}s", flush=True)
        # Parse with skip_hyperlinks=True for maximum speed (no cell metadata needed)
        parsed = _parse_workbook(doc_id, wb, selected_indices=None, skip_hyperlinks=True)
        
        # We must close the workbook if read_only=True
        wb.close()
        
        return {
            "tempId": temp_id,
            "fields": parsed["fields"],
            "rows": parsed["rows"], # These are light rows (no images yet)
            "totalRows": len(parsed["rows"])
        }
    except Exception as e:
        if temp_path.exists():
            os.remove(temp_path)
        raise HTTPException(400, f"Failed to preview Excel: {e}")

@router.post("/dataset/finalize")
async def finalize_dataset(req: FinalizeRequest):
    temp_path = TEMP_DIR / f"{req.tempId}.xlsx"
    if not temp_path.exists():
        raise HTTPException(404, "Temporary file not found or expired. Please upload again.")
        
    try:
        # FULL LOAD: read_only=False for images
        with open(temp_path, "rb") as f:
            content = f.read()
            
        print(f"[TIMING] finalize_dataset: load_workbook STARTING...", flush=True)
        t0 = time.time()
        wb = load_workbook(filename=BytesIO(content), read_only=False, data_only=True, keep_links=False, keep_vba=False)
        print(f"[TIMING] finalize_dataset: load_workbook took {time.time()-t0:.2f}s", flush=True)
        
        # Parse WITH indices and skip_hyperlinks=False (need hyperlinks for image URLs)
        parsed = _parse_workbook(req.docId, wb, selected_indices=req.selectedIndices, skip_hyperlinks=False)
        
        ds_id = save_dataset(req.docId, req.name, parsed["fields"], parsed["rows"])
        
        return {"datasetId": ds_id, "fields": parsed["fields"], "rows": len(parsed["rows"])}
        
    except Exception as e:
        raise HTTPException(400, f"Failed to finalize dataset: {e}")
    finally:
        # Cleanup
        if temp_path.exists():
            os.remove(temp_path)


# --- Legacy Full Upload Endpoint (slow for large files) ---
@router.post("/dataset/{doc_id}")
async def upload_dataset(doc_id: str, file: UploadFile = File(...), name: str = Query(default="excel-import")):
    print(f"[TIMING] >>>>>>> OLD UPLOAD ENDPOINT CALLED for {file.filename} <<<<<<", flush=True)
    if not file.filename.lower().endswith(("xlsx", "xlsm", "xltx", "xltm")):
        raise HTTPException(400, "Only Excel .xlsx/.xlsm files are supported")
    try:
        # read_only=False is required to extract images/drawings
        # Optimization: keep_links=False, keep_vba=False to speed up initial load
        t0 = time.time()
        print(f"[TIMING] upload_dataset: load_workbook STARTING...", flush=True)
        wb = load_workbook(filename=BytesIO(await file.read()), read_only=False, data_only=True, keep_links=False, keep_vba=False)
        print(f"[TIMING] upload_dataset: load_workbook took {time.time()-t0:.2f}s", flush=True)
    except Exception as e:
        raise HTTPException(400, f"Failed to read Excel: {e}")
    try:
        parsed = _parse_workbook(doc_id, wb)
        ds_id = save_dataset(doc_id, name, parsed["fields"], parsed["rows"])
        return {"datasetId": ds_id, "fields": parsed["fields"], "rows": len(parsed["rows"])}
    except KeyError as e:
        raise HTTPException(400, f"Failed to parse Excel file - likely a malformed header or data row. Details: {e}")



@router.get("/dataset")
async def list_all_datasets(doc_id: Optional[str] = None):
    return {"datasets": list_datasets(doc_id)}


@router.get("/dataset/{dataset_id}")
async def get_dataset_details(dataset_id: int):
    ds = get_dataset(dataset_id)
    if not ds:
        raise HTTPException(404, "dataset not found")
    return ds


@router.get("/fields/{doc_id}")
async def list_template_fields(doc_id: str):
    tpl = load_template(doc_id)
    fields = extract_fields(tpl)
    save_template_record(doc_id, tpl)  # ensure persisted
    return {"docId": doc_id, "fields": fields}


@router.delete("/dataset/{dataset_id}/row/{row_index}")
async def delete_dataset_row(dataset_id: int, row_index: int):
    ds = get_dataset(dataset_id)
    if not ds:
        raise HTTPException(404, "Dataset not found")
    
    rows = ds.get("rows", [])
    if row_index < 0 or row_index >= len(rows):
        raise HTTPException(400, "Invalid row index")
        
    rows.pop(row_index)
    update_dataset_rows(dataset_id, rows)
    return {"status": "ok", "rows": len(rows)}


# ============================================================================
# Catalogue Generation Endpoints
# ============================================================================

class CatalogueGenerateRequest(BaseModel):
    """Request body for catalogue generation."""
    include_landing: bool = True
    include_listing: bool = True
    include_details: bool = True
    products_per_listing_page: int = 6
    sheet_name: str = "Master"


@router.post("/catalogue/hierarchy")
async def get_catalogue_hierarchy(file: UploadFile = File(...), sheet_name: str = Query(default="Master")):
    """
    Parse Excel file and return the category hierarchy for preview.
    Does not save anything - just shows what would be generated.
    """
    if not file.filename.lower().endswith((".xlsx", ".xlsm")):
        raise HTTPException(400, "Only Excel .xlsx/.xlsm files are supported")
    
    temp_id = str(uuid.uuid4())
    temp_path = TEMP_DIR / f"{temp_id}_hierarchy.xlsx"
    
    try:
        content = await file.read()
        with open(temp_path, "wb") as f:
            f.write(content)
        
        hierarchy = parse_excel_hierarchy(str(temp_path), sheet_name=sheet_name)
        summary = get_hierarchy_summary(hierarchy)
        
        return {
            "tempId": temp_id,
            "hierarchy": summary,
            "message": f"Found {summary['total_categories']} categories, {summary['total_products']} products"
        }
    except Exception as e:
        if temp_path.exists():
            os.remove(temp_path)
        raise HTTPException(400, f"Failed to parse Excel hierarchy: {e}")


@router.post("/catalogue/generate")
async def generate_catalogue(
    file: UploadFile = File(...),
    include_landing: bool = Query(default=True),
    include_listing: bool = Query(default=True),
    include_details: bool = Query(default=True),
    products_per_page: int = Query(default=6),
    sheet_name: str = Query(default="Master"),
):
    """
    Generate a full PDF catalogue from Excel file.
    
    Creates:
    - Landing page with category overview (if include_landing)
    - Listing pages per subcategory (if include_listing)
    - Detail pages per product (if include_details)
    
    Returns the composed PDF.
    """
    if not file.filename.lower().endswith((".xlsx", ".xlsm")):
        raise HTTPException(400, "Only Excel .xlsx/.xlsm files are supported")
    
    temp_path = None
    try:
        # Save temp file
        temp_id = str(uuid.uuid4())
        temp_path = TEMP_DIR / f"{temp_id}_catalogue.xlsx"
        content = await file.read()
        with open(temp_path, "wb") as f:
            f.write(content)
        
        # Create a temp doc directory for the composer (and assets)
        doc_dir = TEMP_DIR / f"{temp_id}_doc"
        doc_dir.mkdir(parents=True, exist_ok=True)
        assets_dir = doc_dir / "assets"
        assets_dir.mkdir(exist_ok=True)
        
        # Parse hierarchy (with image extraction)
        hierarchy = parse_excel_hierarchy(
            str(temp_path), 
            sheet_name=sheet_name, 
            asset_dir=str(assets_dir)
        )
        
        if not hierarchy.categories:
            raise HTTPException(400, "No categories found in Excel file")
        
        # Generate template
        template = generate_catalogue_template(
            hierarchy=hierarchy,
            include_landing=include_landing,
            include_listing=include_listing,
            include_details=include_details,
            products_per_listing_page=products_per_page,
        )
        
        # Compose PDF
        pdf_bytes = compose_pdf(template, str(doc_dir))
        
        # Cleanup
        import shutil
        shutil.rmtree(doc_dir, ignore_errors=True)
        
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="catalogue_{hierarchy.source_file or "generated"}.pdf"'
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logging.exception("Catalogue generation failed")
        raise HTTPException(500, f"Failed to generate catalogue: {e}")
    finally:
        if temp_path and temp_path.exists():
            os.remove(temp_path)


@router.post("/catalogue/template")
async def create_catalogue_template(
    file: UploadFile = File(...),
    include_landing: bool = Query(default=True),
    include_listing: bool = Query(default=True),
    include_details: bool = Query(default=True),
    products_per_page: int = Query(default=6),
    sheet_name: str = Query(default="Master"),
):
    """
    Generate an editable catalogue template (JSON) instead of a PDF.
    - Saves extracted images to a new permanent doc folder.
    - Returns the full template structure for the frontend editor.
    """
    if not file.filename.lower().endswith((".xlsx", ".xlsm")):
        raise HTTPException(400, "Only Excel .xlsx/.xlsm files are supported")
    
    temp_path = None
    try:
        # 1. Create a new persistent Document ID (for images/template)
        doc_id = new_doc_id()
        ensure_doc_dir(doc_id)
        assets_path = asset_dir(doc_id) # /data/docId/assets
        
        # 2. Save uploaded Excel to temp (needed for openpyxl)
        temp_id = str(uuid.uuid4())
        temp_path = TEMP_DIR / f"{temp_id}_catalogue.xlsx"
        content = await file.read()
        with open(temp_path, "wb") as f:
            f.write(content)
            
        # 3. Parse hierarchy (extracting images to PERMANENT assets dir)
        hierarchy = parse_excel_hierarchy(
            str(temp_path), 
            sheet_name=sheet_name, 
            asset_dir=assets_path
        )
        
        if not hierarchy.categories:
            raise HTTPException(400, "No categories found in Excel file")
            
        # 4. Generate Template Model
        template = generate_catalogue_template(
            hierarchy=hierarchy,
            include_landing=include_landing,
            include_listing=include_listing,
            include_details=include_details,
            products_per_listing_page=products_per_page,
        )
        
        # 5. Assign the real Doc ID and Save
        template.docId = doc_id
        save_template(doc_id, template)
        
        return template
        
    except HTTPException:
        raise
    except Exception as e:
        logging.exception("Template generation failed")
        raise HTTPException(500, f"Failed to generate template: {e}")
    finally:
        if temp_path and temp_path.exists():
            os.remove(temp_path)


@router.get("/catalogue/template-preview/{temp_id}")
async def preview_catalogue_template(
    temp_id: str,
    include_landing: bool = Query(default=True),
    include_listing: bool = Query(default=True),
    include_details: bool = Query(default=True),
    products_per_page: int = Query(default=6),
    sheet_name: str = Query(default="Master"),
):
    """
    Preview the template structure that would be generated.
    Returns template JSON without generating PDF.
    """
    temp_path = TEMP_DIR / f"{temp_id}_hierarchy.xlsx"
    if not temp_path.exists():
        raise HTTPException(404, "Temporary file not found or expired. Please upload again.")
    
    try:
        hierarchy = parse_excel_hierarchy(str(temp_path), sheet_name=sheet_name)
        template = generate_catalogue_template(
            hierarchy=hierarchy,
            include_landing=include_landing,
            include_listing=include_listing,
            include_details=include_details,
            products_per_listing_page=products_per_page,
        )
        
        # Return template preview (limited info)
        pages_preview = []
        for p in template.pages:
            pages_preview.append({
                "pageIndex": p.pageIndex,
                "width": p.width,
                "height": p.height,
                "itemCount": len(p.items),
                "itemTypes": list(set(it.type for it in p.items))
            })
        
        return {
            "docId": template.docId,
            "totalPages": len(template.pages),
            "pages": pages_preview
        }
    except Exception as e:
        raise HTTPException(400, f"Failed to generate template preview: {e}")
