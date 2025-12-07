import os
from fastapi import APIRouter, UploadFile, File, HTTPException
from ..services.storage import asset_save_path, ensure_doc_dir

router = APIRouter(prefix="/api")

@router.post("/asset/{doc_id}")
async def add_asset(doc_id: str, file: UploadFile = File(...)):
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in (".png",".jpg",".jpeg",".svg"):
        raise HTTPException(400, "Only png/jpg/svg")
    asset_id, disk = asset_save_path(doc_id, file.filename)
    with open(disk, "wb") as f:
        f.write(await file.read())
    return {"assetId": asset_id}
