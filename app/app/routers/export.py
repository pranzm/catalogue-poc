from fastapi import APIRouter, Request, HTTPException, Response
from typing import Optional, List, Dict, Any

from ..services.storage import get_doc_dir, load_template, save_template
from ..services.composer import compose_pdf
from ..services.db import get_dataset
from ..services.fields import build_template_for_rows
from ..services.storage import download_asset_from_url
from ..models.template import Template

router = APIRouter(prefix="/api", tags=["export"])

def _filter_pages(tpl: Template, selected: Optional[List[int]]) -> Template:
    if not selected:
        return tpl
    keep = set(int(i) for i in selected)
    pages = [p for p in tpl.pages if int(getattr(p, "pageIndex", -1)) in keep]
    if not pages:
        return tpl
    for i, p in enumerate(pages):
        p.pageIndex = i
    return Template(docId=tpl.docId, pages=pages)

def _sanitize_items_inplace(tpl: Template) -> None:
    # Drop invisible or zero-sized items (defensive, guarantees deleted items won’t export)
    for p in tpl.pages:
        cleaned = []
        for it in p.items:
            if getattr(it, "visible", True) is False:
                continue
            w = float(getattr(it, "w", 0.0) or 0.0)
            h = float(getattr(it, "h", 0.0) or 0.0)
            if w <= 0.01 or h <= 0.01:
                continue
            cleaned.append(it)
        p.items = cleaned

@router.post("/export/{doc_id}")
async def export_pdf(doc_id: str, request: Request):
    doc_dir = get_doc_dir(doc_id)

    payload: Dict[str, Any] = {}
    if request.headers.get("content-type", "").startswith("application/json"):
        try:
            payload = await request.json()
        except Exception:
            payload = {}

    selected = payload.get("selectedPages") or payload.get("pages") or None

    # Prefer client-sent template (fresh editor state). Otherwise load from disk.
    if "tpl" in payload and payload["tpl"]:
        try:
            tpl_base = Template.parse_obj(payload["tpl"])
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Invalid 'tpl': {e}")
        save_template(doc_id, tpl_base)
    else:
        tpl_base = load_template(doc_id)

    # If a datasetId is provided, generate per-row copies and append
    dataset_id = payload.get("datasetId")
    row_indexes = payload.get("rows") or payload.get("rowIndexes") or None
    if dataset_id:
        ds = get_dataset(int(dataset_id))
        if not ds:
            raise HTTPException(404, "dataset not found")
        rows = ds.get("rows", [])
        if row_indexes:
            try:
                idx = set(int(i) for i in row_indexes)
                rows = [r for i, r in enumerate(rows) if i in idx]
            except Exception:
                pass
        if not rows:
            raise HTTPException(400, "no rows selected for dataset export")
        tpl, _page_count = build_template_for_rows(
            tpl_base,
            rows,
            download_asset=lambda url: download_asset_from_url(doc_id, url),
        )
    else:
        tpl = tpl_base

    _sanitize_items_inplace(tpl)
    tpl = _filter_pages(tpl, selected)

    pdf_bytes = compose_pdf(tpl, doc_dir)
    headers = {
        "Content-Disposition": f'attachment; filename="{doc_id}.pdf"',
        "Content-Type": "application/pdf",
    }
    return Response(content=pdf_bytes, media_type="application/pdf", headers=headers)
