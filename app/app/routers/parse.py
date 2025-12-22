import os
from fastapi import APIRouter, HTTPException
from app.services.parser import parse_to_template          # absolute
from app.services.storage import pdf_path, ensure_doc_dir  # absolute
from app.services.db import save_template_record

router = APIRouter(prefix="/api")
TEMPLATES = {}

@router.post("/parse/{doc_id}")
async def parse_doc(doc_id: str):
    if not os.path.exists(pdf_path(doc_id)):
        raise HTTPException(404, "doc not found")
    tpl = parse_to_template(doc_id)
    TEMPLATES[doc_id] = tpl.model_dump()
    save_template_record(doc_id, tpl)
    return tpl

@router.get("/template/{doc_id}")
async def get_template(doc_id: str):
    tpl = TEMPLATES.get(doc_id)
    if not tpl:
        raise HTTPException(404, "template not found")
    return tpl
