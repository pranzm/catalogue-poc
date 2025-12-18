import logging
from io import BytesIO
from typing import List, Dict, Optional, Any

from fastapi import APIRouter, UploadFile, File, HTTPException, Query
from openpyxl import load_workbook

from app.services.db import save_dataset, list_datasets, get_dataset, save_template_record
from app.services.storage import load_template
from app.services.fields import extract_fields
from app.services.storage import save_asset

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
    return "".join(ch.lower() if ch.isalnum() else "_" for ch in (k or "").strip())


def _has_product_data(row_dict: Dict[str, str]) -> bool:
    norm = { _normalize_key(k): (str(v).strip() if v is not None else "") for k, v in row_dict.items() }
    product_keys = {"product_type", "product", "product_name", "name"}
    code_keys = {"sap_code", "final_code", "master_code", "code"}
    desc_keys = {"description", "desc"}
    if any(norm.get(k) for k in product_keys):
        return True
    if any(norm.get(k) for k in code_keys):
        return True
    if any(norm.get(k) for k in desc_keys):
        return True
    # fallback: keep rows with 3+ non-empty cells
    non_empty = [v for v in norm.values() if v]
    return len(non_empty) >= 3


def _parse_workbook(doc_id: str, wb) -> Dict[str, List[Dict[str, str]]]:
    sheet = wb.active
    rows = list(sheet.iter_rows())
    if not rows:
        return {"fields": [], "rows": []}

    # find first non-empty row to use as headers
    header_row = None
    header_idx = 0
    for i, r in enumerate(rows):
        cleaned = [_normalize_cell(c.value) for c in r]
        if any(cleaned):
            header_row = cleaned
            header_idx = i
            break
    if header_row is None:
        return {"fields": [], "rows": []}

    headers = [h if h else f"col_{i}" for i, h in enumerate(header_row)]
    auto_headers = all(h.startswith("col_") for h in headers)

    # If headers look empty/placeholder, try next row as header
    if auto_headers and (header_idx + 1) < len(rows):
        candidate = [_normalize_cell(c.value) for c in rows[header_idx + 1]]
        if any(candidate):
            headers = [h if h else f"col_{i}" for i, h in enumerate(candidate)]
            header_idx += 1

    data_rows: List[Dict[str, str]] = []
    row_map: Dict[int, int] = {}
    for i, row_cells in enumerate(rows[header_idx + 1:], start=header_idx + 1):
        vals = [_normalize_cell(c.value) for c in row_cells]
        if not any(vals):
            continue
        row_dict: Dict[str, str] = {}
        for idx, cell in enumerate(row_cells):
            key = headers[idx] if idx < len(headers) else f"col_{idx}"
            val = _normalize_cell(cell.value)
            row_dict[key] = val
            nkey = _normalize_key(key)
            if nkey in {"image_in_catalogue", "image", "image_url", "catalogue_location"}:
                href = getattr(cell, "hyperlink", None)
                if href and href.target:
                    row_dict["image_url"] = href.target
        if not _has_product_data(row_dict):
            continue
        row_idx = len(data_rows)
        row_map[i] = row_idx
        data_rows.append(row_dict)

    # Extract embedded images and map to rows (by anchor row/col)
    try:
        for img in getattr(sheet, "_images", []):
            try:
                anchor = getattr(img, "anchor", None)
                if anchor is None or not hasattr(anchor, "_from"):
                    continue
                row_idx = anchor._from.row  # 0-based
                col_idx = anchor._from.col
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
        if data_rows and "embedded_image" not in headers:
            headers.append("embedded_image")
    except Exception:
        pass

    return {"fields": headers, "rows": data_rows}


@router.post("/dataset/{doc_id}")
async def upload_dataset(doc_id: str, file: UploadFile = File(...), name: str = Query(default="excel-import")):
    if not file.filename.lower().endswith(("xlsx", "xlsm", "xltx", "xltm")):
        raise HTTPException(400, "Only Excel .xlsx/.xlsm files are supported")
    try:
        wb = load_workbook(filename=BytesIO(await file.read()), read_only=True, data_only=True)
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
