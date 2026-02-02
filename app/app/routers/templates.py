from typing import Optional, List

from fastapi import APIRouter, HTTPException, Body

from app.services.db import list_templates, load_template_record, get_dataset
from app.services.storage import load_template, download_asset_from_url, import_local_asset
from app.services.db import save_template_record
from app.services.fields import apply_row_to_template, build_template_for_rows
from app.models.template import Template

router = APIRouter(prefix="/api", tags=["templates"])


def _starter_template() -> Template:
  """
  Simple built-in starter template (one page, common placeholders).
  """
  items = [
    {"id": "title", "type": "text", "x": 60, "y": 60, "w": 500, "h": 60, "content": "Product Title", "fontFamily": "Helvetica-Bold", "fontSize": 32},
    {"id": "subtitle", "type": "text", "x": 60, "y": 120, "w": 480, "h": 40, "content": "Tagline or subtitle", "fontSize": 18, "color": "#475569"},
    {"id": "image", "type": "image", "x": 60, "y": 180, "w": 260, "h": 260, "assetId": None},
    {"id": "desc", "type": "text", "x": 340, "y": 180, "w": 380, "h": 200, "content": "Description goes here. Add details, materials, or highlights.", "fontSize": 14},
    {"id": "price", "type": "text", "x": 340, "y": 400, "w": 200, "h": 40, "content": "$99.00", "fontSize": 24, "fontFamily": "Helvetica-Bold"},
    {"id": "cta", "type": "text", "x": 60, "y": 470, "w": 200, "h": 36, "content": "SKU / CTA", "fontSize": 14, "color": "#2563eb"},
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


@router.get("/templates")
async def list_all_templates():
    templates = [{"docId": "starter", "name": "Starter template", "updatedAt": 0.0}] + list_templates()
    return {"templates": templates}


@router.get("/templates/{doc_id}")
async def get_template_record(doc_id: str):
    if doc_id == "starter":
        tpl = _starter_template()
        return {"docId": "starter", "template": tpl.model_dump()}
    rec = load_template_record(doc_id)
    if rec:
        return rec
    # fallback to disk if not persisted yet
    tpl = load_template(doc_id)
    save_template_record(doc_id, tpl)
    return {"docId": doc_id, "template": tpl.model_dump()}


@router.post("/template/{doc_id}/apply-row")
async def apply_dataset_row(doc_id: str, datasetId: int = Body(...), rowIndex: int = Body(...), imageField: Optional[str] = Body(default=None)):
    """
    Return a template with text content replaced from a dataset row, preserving geometry for editing/preview.
    """
    if doc_id == "starter":
        tpl = _starter_template()
    else:
        tpl = load_template(doc_id)
    ds = get_dataset(int(datasetId))
    if not ds:
        raise HTTPException(404, "dataset not found")
    rows = ds.get("rows") or []
    if rowIndex < 0 or rowIndex >= len(rows):
        raise HTTPException(400, "rowIndex out of range")
    def _fetch(val: str) -> str:
        if val.startswith("http://") or val.startswith("https://"):
            return download_asset_from_url(doc_id, val)
        return import_local_asset(doc_id, val)
    filled = apply_row_to_template(tpl, rows[rowIndex], doc_id, _fetch, imageField)
    return filled


@router.post("/template/{doc_id}/apply-all")
async def apply_all_rows(doc_id: str, datasetId: int = Body(...), rowIndexes: Optional[List[int]] = Body(default=None), imageField: Optional[str] = Body(default=None)):
    """
    Return a template with pages duplicated for every dataset row (or selected rows),
    applying text/image replacements for each.
    """
    print(f"[apply-all] doc={doc_id} dataset={datasetId} starting")
    if doc_id == "starter":
        tpl = _starter_template()
    else:
        tpl = load_template(doc_id)
    ds = get_dataset(int(datasetId))
    if not ds:
        raise HTTPException(404, "dataset not found")
    rows = ds.get("rows") or []
    if rowIndexes:
        try:
            keep = set(int(i) for i in rowIndexes)
            rows = [r for i, r in enumerate(rows) if i in keep]
        except Exception:
            pass
    # Filter out rows with no meaningful data
    def _row_has_data(r: dict) -> bool:
        norm = { (k or "").strip().lower().replace(" ", "_"): (str(v).strip() if v is not None else "") for k, v in r.items() }
        product_keys = {"product_type", "product", "product_name", "name"}
        code_keys = {"sap_code", "final_code", "master_code", "code"}
        desc_keys = {"description", "desc"}
        if any(norm.get(k) for k in product_keys):
            return True
        if any(norm.get(k) for k in code_keys):
            return True
        if any(norm.get(k) for k in desc_keys):
            return True
        non_empty = [v for v in norm.values() if v]
        return len(non_empty) >= 2

    rows = [r for r in rows if _row_has_data(r)]
    if not rows:
        raise HTTPException(400, "no rows with data to apply")
    print(f"[apply-all] doc={doc_id} dataset={datasetId} rows={len(rows)} applying...")
    def _fetch(val: str) -> str:
        if val.startswith("http://") or val.startswith("https://"):
            return download_asset_from_url(doc_id, val)
        return import_local_asset(doc_id, val)
    filled, _count = build_template_for_rows(
        tpl,
        rows,
        download_asset=_fetch,
        image_field=imageField,
    )
    print(f"[apply-all] doc={doc_id} dataset={datasetId} completed with pages={len(filled.pages)}")
    return filled
