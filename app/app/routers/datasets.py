from io import BytesIO
from typing import List, Dict, Optional, Any

from fastapi import APIRouter, UploadFile, File, HTTPException, Query
from openpyxl import load_workbook

from app.services.db import save_dataset, list_datasets, get_dataset, save_template_record
from app.services.storage import load_template
from app.services.fields import extract_fields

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


def _read_excel(file_bytes: bytes) -> Dict[str, List[Dict[str, str]]]:
    try:
        wb = load_workbook(filename=BytesIO(file_bytes), read_only=True, data_only=True)
    except Exception as e:
        raise HTTPException(400, f"Failed to read Excel: {e}")
    sheet = wb.active
    rows = list(sheet.iter_rows(values_only=True))
    if not rows:
        return {"fields": [], "rows": []}

    # find first non-empty row to use as headers
    header_row = None
    header_idx = 0
    for i, r in enumerate(rows):
        cleaned = [_normalize_cell(c) for c in r]
        if any(cleaned):
            header_row = cleaned
            header_idx = i
            break
    if header_row is None:
        return {"fields": [], "rows": []}

    headers = [h if h else f"col_{i}" for i, h in enumerate(header_row)]

    data_rows: List[Dict[str, str]] = []
    for r in rows[header_idx + 1:]:
        cleaned = [_normalize_cell(c) for c in r]
        if not any(cleaned):
            continue
        row_dict = {}
        for idx, val in enumerate(cleaned):
            key = headers[idx] if idx < len(headers) else f"col_{idx}"
            row_dict[key] = val
        data_rows.append(row_dict)
    return {"fields": headers, "rows": data_rows}


@router.post("/dataset/{doc_id}")
async def upload_dataset(doc_id: str, file: UploadFile = File(...), name: str = Query(default="excel-import")):
    if not file.filename.lower().endswith(("xlsx", "xlsm", "xltx", "xltm")):
        raise HTTPException(400, "Only Excel .xlsx/.xlsm files are supported")
    parsed = _read_excel(await file.read())
    ds_id = save_dataset(doc_id, name, parsed["fields"], parsed["rows"])
    return {"datasetId": ds_id, "fields": parsed["fields"], "rows": len(parsed["rows"])}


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
