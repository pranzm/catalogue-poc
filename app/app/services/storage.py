# app/app/services/storage.py
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                          STORAGE SERVICE (File System)                        ║
╠══════════════════════════════════════════════════════════════════════════════╣
║ Manages document directories, assets, and template serialization.             ║
║                                                                               ║
║ FILE SYSTEM LAYOUT:                                                           ║
║   app/data/                                                                   ║
║   └── {doc_id}/                                                               ║
│       ├── {doc_id}.pdf        (Original uploaded PDF)                         ║
│       ├── template.json       (JSON representation of the canvas)             ║
│       ├── bg/                 (Pre-rendered page backgrounds)                 ║
│       │   └── page_0.png                                                      ║
│       └── assets/             (Extracted image assets for overlays)           ║
│           └── img_123.png                                                     ║
║                                                                               ║
║ MIGRATION: Handles moving data from legacy paths (app/app/data)               ║
║ DUAL VERSION: Supports Pydantic v1 (FastAPI default) and v2 model methods.    ║
║                                                                               ║
║ OWNER: pranz.m(pranjalMedhi)                                                  ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import json
import shutil
import urllib.request
from urllib.parse import urlparse
from pathlib import Path
from typing import Any
from uuid import uuid4

from ..models.template import Template

# ---------------- base paths ----------------
# BACKEND_ROOT defaults to the "app" folder in the repo root
BACKEND_ROOT = Path(__file__).resolve().parents[2]        # .../catalogue-poc/app
DATA_DIR = BACKEND_ROOT / "data"                          # new canonical location
LEGACY_DATA_DIR = BACKEND_ROOT / "app" / "data"           # older versions used this
DATA_DIR.mkdir(parents=True, exist_ok=True)


def _resolve_doc_dir(doc_id: str, create: bool = True) -> Path:
    """
    Locates the directory for a specific document.
    1. If new path exists, return it.
    2. If legacy path exists, physically move it to the new path and return it.
    3. If neither exists and create=True, create the new path structure.
    """
    new_dir = DATA_DIR / doc_id
    legacy_dir = LEGACY_DATA_DIR / doc_id

    if new_dir.exists():
        return new_dir

    if legacy_dir.exists():
        try:
            new_dir.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(legacy_dir), str(new_dir))
        except Exception:
            # Fall back to using legacy in place if move fails.
            return legacy_dir
        return new_dir

    if create:
        (new_dir / "assets").mkdir(parents=True, exist_ok=True)
        (new_dir / "bg").mkdir(parents=True, exist_ok=True)
    return new_dir


# ---------------- ids & directories API ----------------
def new_doc_id() -> str:
    return str(uuid4())


def get_doc_dir(doc_id: str) -> str:
    d = _resolve_doc_dir(doc_id, create=True)
    (d / "assets").mkdir(parents=True, exist_ok=True)
    (d / "bg").mkdir(parents=True, exist_ok=True)
    return str(d)


def ensure_doc_dir(doc_id: str) -> str:  # backward-compat
    return get_doc_dir(doc_id)


def asset_dir(doc_id: str) -> str:
    return str(_resolve_doc_dir(doc_id) / "assets")


def bg_dir(doc_id: str) -> str:
    return str(_resolve_doc_dir(doc_id) / "bg")


def pdf_path(doc_id: str) -> str:
    return str(_resolve_doc_dir(doc_id) / f"{doc_id}.pdf")


# ---------------- template I/O (Pydantic v1/v2 safe) ----------------
def template_path(doc_id: str) -> Path:
    return _resolve_doc_dir(doc_id) / "template.json"


def _model_to_json(model: Any) -> str:
    """
    Pydantic v2: use model_dump(); v1: use dict().
    Serialize with json.dumps to control ensure_ascii/indent.
    """
    if hasattr(model, "model_dump"):      # v2
        data = model.model_dump()
    elif hasattr(model, "dict"):          # v1
        data = model.dict()
    else:
        # Last resort: try as-is (shouldn't happen)
        data = model
    return json.dumps(data, ensure_ascii=False, indent=2)


def save_template(doc_id: str, tpl: Template) -> None:
    p = template_path(doc_id)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(_model_to_json(tpl), encoding="utf-8")


def load_template(doc_id: str) -> Template:
    """
    Load template.json, checking canonical path first.
    Uses Pydantic v2's model_validate_json when available,
    otherwise falls back to v1 parse_raw / parse_obj.
    """
    p = template_path(doc_id)
    if not p.exists():
        # fallback: legacy location without migrating
        legacy_p = LEGACY_DATA_DIR / doc_id / "template.json"
        if not legacy_p.exists():
            raise FileNotFoundError(f"template.json not found for doc {doc_id}: {p}")
        raw = legacy_p.read_text(encoding="utf-8")
    else:
        raw = p.read_text(encoding="utf-8")

    # v2 first
    if hasattr(Template, "model_validate_json"):
        return Template.model_validate_json(raw)  # type: ignore[attr-defined]

    # v1 fallback
    if hasattr(Template, "parse_raw"):
        return Template.parse_raw(raw)  # type: ignore[attr-defined]

    # ultra fallback: load to dict then validate
    data = json.loads(raw)
    if hasattr(Template, "model_validate"):
        return Template.model_validate(data)  # type: ignore[attr-defined]
    return Template.parse_obj(data)  # type: ignore[attr-defined]


# ---------------- files & assets ----------------
def _sanitize_name(name: str) -> str:
    name = (name or "").strip()
    if not name:
        return "asset.bin"
    safe = []
    for ch in name:
        if ch.isalnum() or ch in "-_.":
            safe.append(ch)
        else:
            safe.append("_")
    s = "".join(safe).lstrip(".")
    return s or "asset.bin"


def save_uploaded_pdf(doc_id: str, filename: str, file_bytes: bytes) -> str:
    p = Path(pdf_path(doc_id))
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(file_bytes)
    return str(p)


def asset_save_path(doc_id: str, original_name: str) -> str:
    adir = Path(asset_dir(doc_id))
    adir.mkdir(parents=True, exist_ok=True)

    name = _sanitize_name(Path(original_name).name or "asset.bin")
    out = adir / name
    if out.exists():
        stem, suf = out.stem, out.suffix
        i = 1
        while (adir / f"{stem}_{i}{suf}").exists():
            i += 1
        out = adir / f"{stem}_{i}{suf}"
    return str(out)


def save_asset(doc_id: str, original_name: str, file_bytes: bytes) -> str:
    out = Path(asset_save_path(doc_id, original_name))
    out.write_bytes(file_bytes)
    return f"assets/{out.name}"


def download_asset_from_url(doc_id: str, url: str) -> str:
    """
    Download an image from a URL into the doc's assets folder and return the relative assetId.
    """
    try:
        parsed = urlparse(url)
        name = Path(parsed.path).name or "asset.bin"
        with urllib.request.urlopen(url, timeout=10) as resp:
            data = resp.read()
        return save_asset(doc_id, name, data)
    except Exception:
        return ""


def import_local_asset(doc_id: str, path: str) -> str:
    """
    Copy a local file into the doc's assets dir. Returns relative assetId or '' if missing.
    """
    try:
        p = Path(path)
        if not p.exists():
            return ""
        return save_asset(doc_id, p.name, p.read_bytes())
    except Exception:
        return ""
