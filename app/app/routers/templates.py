from typing import Optional

from fastapi import APIRouter, HTTPException, Body

from app.services.db import list_templates, load_template_record, get_dataset
from app.services.storage import load_template, download_asset_from_url
from app.services.db import save_template_record
from app.services.fields import apply_row_to_template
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
async def apply_dataset_row(doc_id: str, datasetId: int = Body(...), rowIndex: int = Body(...)):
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
    filled = apply_row_to_template(tpl, rows[rowIndex], doc_id, lambda url: download_asset_from_url(doc_id, url))
    return filled
