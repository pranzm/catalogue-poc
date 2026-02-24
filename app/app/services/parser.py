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
from typing import List, Tuple, Dict, Any

import pdfplumber
import pypdfium2 as pdfium
from PIL import Image, ImageDraw

from ..models.template import ItemModel, PageModel, Template
from .storage import get_doc_dir, pdf_path, save_template

# Background render DPI (PDF points are 72 DPI)
BG_DPI = int(os.environ.get("CATALOGUE_BG_DPI", "150"))
MAX_EDITABLE_IMAGE_PAGE_AREA_RATIO = float(os.environ.get("CATALOGUE_MAX_EDITABLE_IMAGE_PAGE_AREA_RATIO", "0.55"))
MAX_IMAGE_OVERFLOW_RATIO = float(os.environ.get("CATALOGUE_MAX_IMAGE_OVERFLOW_RATIO", "0.35"))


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
    candidate_cfgs = [
        # Better default for real catalogue PDFs: preserve spatial grouping and avoid
        # the per-character fragmentation seen with `use_text_flow=True`.
        {"x_tolerance": 3, "y_tolerance": 3, "use_text_flow": False},
        # Slightly more permissive fallback for tightly kerned fonts.
        {"x_tolerance": 4, "y_tolerance": 3, "use_text_flow": False},
        # Last resort if a PDF relies heavily on text-flow ordering.
        {"x_tolerance": 2, "y_tolerance": 2, "use_text_flow": True},
    ]

    def _run_extract(cfg: Dict[str, Any]) -> List[Dict[str, Any]]:
        base_kwargs = dict(
            x_tolerance=cfg["x_tolerance"],
            y_tolerance=cfg["y_tolerance"],
            keep_blank_chars=False,
            use_text_flow=cfg["use_text_flow"],
        )
        try:
            return page.extract_words(
                **base_kwargs,
                extra_attrs=["fontname", "size", "non_stroking_color"],
            )
        except Exception:
            return page.extract_words(
                **base_kwargs,
                extra_attrs=["fontname", "size"],
            )

    def _fragment_score(words_list: List[Dict[str, Any]]) -> float:
        texts = [str(w.get("text") or "").strip() for w in words_list]
        texts = [t for t in texts if t]
        if not texts:
            return 9999.0
        single = sum(1 for t in texts if len(t) == 1)
        very_short = sum(1 for t in texts if len(t) <= 2)
        cid_like = sum(1 for t in texts if "(cid:" in t)
        # Lower is better. Prioritize reducing single-character fragmentation.
        return (
            (single / len(texts)) * 5.0
            + (very_short / len(texts)) * 1.5
            + (cid_like / len(texts)) * 0.5
        )

    word_candidates: List[List[Dict[str, Any]]] = []
    for cfg in candidate_cfgs:
        try:
            word_candidates.append(_run_extract(cfg))
        except Exception:
            continue

    words = min(word_candidates, key=_fragment_score) if word_candidates else []

    def _same_style(a: Dict[str, Any], b: Dict[str, Any]) -> bool:
        a_font = str(a.get("fontname") or "")
        b_font = str(b.get("fontname") or "")
        a_size = float(a.get("size") or 0.0)
        b_size = float(b.get("size") or 0.0)
        a_col = a.get("non_stroking_color")
        b_col = b.get("non_stroking_color")
        return a_font == b_font and abs(a_size - b_size) <= 0.6 and a_col == b_col

    def _merge_words_into_lines(words_list: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        merged: List[Dict[str, Any]] = []
        for w in words_list:
            txt = str(w.get("text") or "").strip()
            if not txt:
                continue
            if not merged:
                merged.append(dict(w))
                continue

            prev = merged[-1]
            try:
                prev_top = _finite(prev.get("top"))
                prev_bottom = _finite(prev.get("bottom"))
                prev_x1 = _finite(prev.get("x1"))
                top = _finite(w.get("top"))
                bottom = _finite(w.get("bottom"))
                x0 = _finite(w.get("x0"))
                x1 = _finite(w.get("x1"))
                prev_h = max(1.0, prev_bottom - prev_top)
                h = max(1.0, bottom - top)
                y_tol = max(2.0, min(prev_h, h) * 0.45)
                gap = x0 - prev_x1
                gap_max = max(8.0, float(w.get("size") or 12.0) * 0.9)

                should_merge = (
                    _same_style(prev, w)
                    and abs(top - prev_top) <= y_tol
                    and abs(bottom - prev_bottom) <= y_tol
                    and gap >= -1.5
                    and gap <= gap_max
                )
                if not should_merge:
                    merged.append(dict(w))
                    continue

                prev_text = str(prev.get("text") or "")
                needs_space = (
                    gap > 1.2
                    and prev_text
                    and txt
                    and prev_text[-1].isalnum()
                    and txt[0].isalnum()
                )
                prev["text"] = f"{prev_text}{' ' if needs_space else ''}{txt}"
                prev["x1"] = max(prev_x1, x1)
                prev["bottom"] = max(prev_bottom, bottom)
                prev["top"] = min(prev_top, top)
            except Exception:
                merged.append(dict(w))
        return merged

    words = _merge_words_into_lines(words)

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
    page_w = float(getattr(page, "width", 0.0) or 0.0)
    page_h = float(getattr(page, "height", 0.0) or 0.0)
    page_area = max(1.0, page_w * page_h)

    for idx, img in enumerate(images):
        x0 = _finite(img.get("x0"))
        x1 = _finite(img.get("x1"))
        top = _finite(img.get("top"))
        bottom = _finite(img.get("bottom"))

        if x1 < x0:
            x0, x1 = x1, x0
        if bottom < top:
            top, bottom = bottom, top

        orig_width = x1 - x0
        orig_height = bottom - top
        if orig_width < 1.0 or orig_height < 1.0:
            continue

        # Clamp to the visible page region. Some PDFs report transformed image
        # XObject bounds far outside the page, which makes the editor unusable
        # (giant off-page image overlays and huge whiteouts in the background).
        cx0 = max(0.0, min(page_w, x0))
        cx1 = max(0.0, min(page_w, x1))
        ctop = max(0.0, min(page_h, top))
        cbottom = max(0.0, min(page_h, bottom))
        width = cx1 - cx0
        height = cbottom - ctop
        if width < 2.0 or height < 2.0:
            continue

        orig_area = max(1.0, orig_width * orig_height)
        clipped_area = width * height
        overflow_ratio = max(0.0, 1.0 - (clipped_area / orig_area))
        page_area_ratio = clipped_area / page_area

        # Skip decorative/background-like images that are better left baked into
        # the rendered page background than exposed as editable overlays.
        if page_area_ratio > MAX_EDITABLE_IMAGE_PAGE_AREA_RATIO:
            continue
        if overflow_ratio > MAX_IMAGE_OVERFLOW_RATIO:
            continue

        crop_box = _pdf_box_to_pixel_box(cx0, ctop, cx1, cbottom, scale, rendered.width, rendered.height)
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
                x=float(cx0),
                y=float(ctop),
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
