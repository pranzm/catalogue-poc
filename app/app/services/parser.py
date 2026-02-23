# app/app/services/parser.py
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    PDF PARSER SERVICE (PDF → Editable Template)               ║
╠══════════════════════════════════════════════════════════════════════════════╣
║ Converts an uploaded PDF into an editable Template model.                     ║
║                                                                               ║
║ PIPELINE:                                                                     ║
║   1. Render each PDF page to a PIL image via pypdfium2 (at BG_DPI)          ║
║   2. Extract text words + image bounding boxes via pdfplumber                ║
║   3. Build a clean background image by whitening extracted text/image        ║
║      regions (so the canvas can overlay editable elements on a clean bg)     ║
║   4. Crop and save extracted images as individual assets                     ║
║   5. Create ItemModel objects for each text span and image                   ║
║   6. Return a Template model with all pages ready for the canvas editor     ║
║                                                                               ║
║ LIBRARIES USED:                                                               ║
║   - pypdfium2: Renders PDF pages to high-resolution images (permissive)     ║
║   - pdfplumber: Extracts text words with position, font, size, color        ║
║   - Pillow (PIL): Image manipulation for backgrounds and crops              ║
║                                                                               ║
║ ENV VARS:                                                                     ║
║   CATALOGUE_BG_DPI: Resolution for background rendering (default: 150)      ║
║                                                                               ║
║ OWNER: pranz.m(pranjalMedhi)                                                  ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

import os
from pathlib import Path
from typing import List, Tuple

import pdfplumber
import pypdfium2 as pdfium
from PIL import Image, ImageDraw

from ..models.template import ItemModel, PageModel, Template
from .storage import get_doc_dir, pdf_path, save_template

# Background render DPI (PDF points are 72 DPI)
BG_DPI = int(os.environ.get("CATALOGUE_BG_DPI", "150"))


def _ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def _finite(value: float, default: float = 0.0) -> float:
    try:
        return float(value)
    except Exception:
        return default


def _hex_from_color(color_value) -> str:
    """Convert pdfplumber color values to #RRGGBB."""
    if color_value is None:
        return "#111111"
    try:
        if isinstance(color_value, (list, tuple)) and len(color_value) >= 3:
            r, g, b = color_value[0], color_value[1], color_value[2]
            if max(r, g, b) <= 1.0:
                r, g, b = int(r * 255), int(g * 255), int(b * 255)
            else:
                r, g, b = int(r), int(g), int(b)
            r = max(0, min(255, r))
            g = max(0, min(255, g))
            b = max(0, min(255, b))
            return f"#{r:02x}{g:02x}{b:02x}"
    except Exception:
        pass
    return "#111111"


def _pdf_box_to_pixel_box(
    x0: float,
    top: float,
    x1: float,
    bottom: float,
    scale: float,
    img_w: int,
    img_h: int,
) -> Tuple[int, int, int, int]:
    left = int(max(0, min(img_w - 1, x0 * scale)))
    upper = int(max(0, min(img_h - 1, top * scale)))
    right = int(max(left + 1, min(img_w, x1 * scale)))
    lower = int(max(upper + 1, min(img_h, bottom * scale)))
    return (left, upper, right, lower)


def _render_page(pdf_doc: pdfium.PdfDocument, page_index: int, dpi: int) -> Image.Image:
    page = pdf_doc[page_index]
    try:
        scale = float(dpi) / 72.0
        bitmap = page.render(scale=scale, rotation=0)
        pil = bitmap.to_pil()
        if pil.mode not in ("RGB", "RGBA"):
            pil = pil.convert("RGB")
        return pil
    finally:
        if hasattr(page, "close"):
            page.close()


def _extract_text_items(page, page_index: int) -> List[ItemModel]:
    items: List[ItemModel] = []
    try:
        words = page.extract_words(
            x_tolerance=1,
            y_tolerance=1,
            keep_blank_chars=False,
            use_text_flow=True,
            extra_attrs=["fontname", "size", "non_stroking_color"],
        )
    except Exception:
        words = page.extract_words(
            x_tolerance=1,
            y_tolerance=1,
            keep_blank_chars=False,
            use_text_flow=True,
            extra_attrs=["fontname", "size"],
        )

    for idx, w in enumerate(words):
        text = (w.get("text") or "").strip()
        if not text:
            continue

        x0 = _finite(w.get("x0"))
        x1 = _finite(w.get("x1"))
        top = _finite(w.get("top"))
        bottom = _finite(w.get("bottom"))
        width = max(0.0, x1 - x0)
        height = max(0.0, bottom - top)
        if width < 0.5 or height < 0.5:
            continue

        items.append(
            ItemModel(
                id=f"txt_{page_index}_{idx}",
                type="text",
                x=x0,
                y=top,
                w=width,
                h=max(10.0, height),
                rotation=0.0,
                layer=10,
                content=text,
                fontFamily=(w.get("fontname") or "Helvetica"),
                fontSize=float(w.get("size") or 12.0),
                color=_hex_from_color(w.get("non_stroking_color")),
            )
        )

    return items


def _extract_image_items(
    page,
    page_index: int,
    rendered: Image.Image,
    assets_dir: Path,
    scale: float,
) -> List[ItemModel]:
    items: List[ItemModel] = []
    images = getattr(page, "images", []) or []

    for idx, img in enumerate(images):
        x0 = _finite(img.get("x0"))
        x1 = _finite(img.get("x1"))
        top = _finite(img.get("top"))
        bottom = _finite(img.get("bottom"))

        if x1 < x0:
            x0, x1 = x1, x0
        if bottom < top:
            top, bottom = bottom, top

        width = x1 - x0
        height = bottom - top
        if width < 1.0 or height < 1.0:
            continue

        crop_box = _pdf_box_to_pixel_box(x0, top, x1, bottom, scale, rendered.width, rendered.height)
        crop = rendered.crop(crop_box)
        if crop.width < 2 or crop.height < 2:
            continue

        asset_name = f"img_{page_index}_{idx}.png"
        asset_path = assets_dir / asset_name
        suffix = 1
        while asset_path.exists():
            asset_name = f"img_{page_index}_{idx}_{suffix}.png"
            asset_path = assets_dir / asset_name
            suffix += 1

        if crop.mode not in ("RGB", "RGBA"):
            crop = crop.convert("RGB")
        crop.save(str(asset_path), format="PNG")

        items.append(
            ItemModel(
                id=f"img_{page_index}_{idx}",
                type="image",
                x=float(x0),
                y=float(top),
                w=float(width),
                h=float(height),
                rotation=0.0,
                layer=0,
                assetId=asset_name,
            )
        )

    return items


def _build_clean_background(rendered: Image.Image, items: List[ItemModel], scale: float) -> Image.Image:
    bg = rendered.copy()
    draw = ImageDraw.Draw(bg)
    margin_px = max(1, int(scale * 0.6))

    for it in items:
        x0 = _finite(getattr(it, "x", 0.0))
        y0 = _finite(getattr(it, "y", 0.0))
        w = _finite(getattr(it, "w", 0.0))
        h = _finite(getattr(it, "h", 0.0))
        if w <= 0.0 or h <= 0.0:
            continue
        box = _pdf_box_to_pixel_box(x0, y0, x0 + w, y0 + h, scale, bg.width, bg.height)
        l = max(0, box[0] - margin_px)
        u = max(0, box[1] - margin_px)
        r = min(bg.width, box[2] + margin_px)
        d = min(bg.height, box[3] + margin_px)
        draw.rectangle((l, u, r, d), fill=(255, 255, 255))

    return bg


def parse_to_template(doc_id: str) -> Template:
    """Create a fully editable template from an uploaded PDF."""
    doc_dir = Path(get_doc_dir(doc_id))
    assets_dir = doc_dir / "assets"
    bg_dir = doc_dir / "bg"
    _ensure_dir(assets_dir)
    _ensure_dir(bg_dir)

    src_pdf_path = Path(pdf_path(doc_id))

    pages: List[PageModel] = []
    with pdfplumber.open(str(src_pdf_path)) as plumber_pdf:
        pdfium_doc = pdfium.PdfDocument(str(src_pdf_path))
        try:
            page_count = len(plumber_pdf.pages)
            scale = float(BG_DPI) / 72.0

            for i in range(page_count):
                pl_page = plumber_pdf.pages[i]
                page_w = float(pl_page.width)
                page_h = float(pl_page.height)

                rendered = _render_page(pdfium_doc, i, BG_DPI)
                image_items = _extract_image_items(pl_page, i, rendered, assets_dir, scale)
                text_items = _extract_text_items(pl_page, i)
                items = image_items + text_items

                bg_img = _build_clean_background(rendered, items, scale)
                bg_rel = f"bg/page_{i}.png"
                bg_img.save(str(doc_dir / bg_rel), format="PNG")

                pages.append(
                    PageModel(
                        pageIndex=i,
                        width=page_w,
                        height=page_h,
                        bg=bg_rel,
                        items=items,
                    )
                )
        finally:
            pdfium_doc.close()

    tpl = Template(docId=doc_id, pages=pages)
    save_template(doc_id, tpl)
    return tpl
