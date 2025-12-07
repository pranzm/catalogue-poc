from fastapi import APIRouter, UploadFile, File, HTTPException
from ..services.storage import new_doc_id, ensure_doc_dir, pdf_path

router = APIRouter(prefix="/api")

@router.post("/upload")
async def upload(pdf: UploadFile = File(...)):
    if not pdf.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "Only PDF accepted")
    doc_id = new_doc_id()
    ensure_doc_dir(doc_id)
    with open(pdf_path(doc_id), "wb") as f:
        f.write(await pdf.read())
    return {"docId": doc_id}
