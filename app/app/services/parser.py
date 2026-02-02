"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                          PDF PARSER SERVICE                                   ║
╠══════════════════════════════════════════════════════════════════════════════╣
║ Converts uploaded PDFs into editable Canvas templates.                        ║
║                                                                               ║
║ KEY ALGORITHM:                                                                ║
║   1. For each PDF page, create a "clean background" PNG:                     ║
║      - Copy page to scratch document                                         ║
║      - White-out all images (we'll re-draw them as movable layers)           ║
║      - White-out all text (we'll re-draw as editable text items)             ║
║      - Render to PNG at configured DPI                                       ║
║                                                                               ║
║   2. Extract overlay items:                                                   ║
║      - Images: Save each embedded image as assets/*.png                      ║
║      - Text spans: Extract position, font, size, color, content              ║
║                                                                               ║
║ OUTPUT:                                                                       ║
║   Template JSON with pages containing:                                        ║
║     - bg: path to background PNG                                             ║
║     - items: list of ItemModel (text/image) with position and properties     ║
║                                                                               ║
║ OWNER: pranz.m(pranjalMedhi)                                                  ║
║ DEPENDENCIES: PyMuPDF (fitz)                                                  ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

import os
from pathlib import Path
from typing import List

import fitz  # PyMuPDF - the core PDF processing library

from ..models.template import Template, PageModel, ItemModel
from .storage import get_doc_dir, pdf_path, save_template

# ──────────────────────────────────────────────────────────────────────────────
# CONFIGURATION
# ──────────────────────────────────────────────────────────────────────────────

# Background render DPI: Higher = better quality but larger files and slower parsing
# Default 150 DPI is a good balance for web display
# Override with environment variable CATALOGUE_BG_DPI
BG_DPI = int(os.environ.get("CATALOGUE_BG_DPI", "150"))


def _ensure_dir(p: Path) -> None:
    p.mkdir(parents=True, exist_ok=True)


def _make_clean_bg_for_page(src_doc: fitz.Document, page_index: int, out_path: Path,
                            remove_text: bool = True) -> None:
    """
    Render a background PNG for page_index that contains page graphics but with
    all raster images removed. If remove_text=True, text is also removed so we can
    re-draw all text as editable overlays without double-rendering.
    """
    tmp = fitz.open()  # scratch doc with single page copy
    tmp.insert_pdf(src_doc, from_page=page_index, to_page=page_index)
    p = tmp[0]

    # White-out all embedded images
    for xref, *_rest in p.get_images(full=True):
        for r in p.get_image_rects(xref):
            p.add_redact_annot(r, fill=(1, 1, 1))

    if remove_text:
        # White-out all text blocks as well
        for b in p.get_text("blocks"):
            r = fitz.Rect(b[:4])
            p.add_redact_annot(r, fill=(1, 1, 1))

    # Apply removals (also removes image XObjects)
    p.apply_redactions(images=fitz.PDF_REDACT_IMAGE_REMOVE)

    # Rasterize to PNG
    _ensure_dir(out_path.parent)
    pix = p.get_pixmap(dpi=BG_DPI, alpha=False)
    pix.save(str(out_path))
    tmp.close()


def _hex_from_rgbint(rgb_int: int) -> str:
    """PyMuPDF dict 'color' for spans is an int (0xRRGGBB). Convert to '#RRGGBB'."""
    try:
        r = (rgb_int >> 16) & 0xFF
        g = (rgb_int >> 8) & 0xFF
        b = (rgb_int >> 0) & 0xFF
        return f"#{r:02x}{g:02x}{b:02x}"
    except Exception:
        return "#111111"


def _extract_items_for_page(page: fitz.Page, doc_dir: Path, page_index: int) -> List[ItemModel]:
    """
    Convert PDF content to editable overlay items:
      - Each raster image instance on the page becomes an Image item (with its own PNG asset).
      - Each text span becomes a Text item with bbox, content, font, size, and color.
    """
    items: List[ItemModel] = []
    assets_dir = doc_dir / "assets"
    _ensure_dir(assets_dir)

    # --- Images ---
    # Use (xref, rect-idx) to uniquely name repeated placements of one image xref
    for xref, *_ in page.get_images(full=True):
        rects = page.get_image_rects(xref)
        if not rects:
            continue

        # Extract the raw image once (fast path)
        try:
            img = fitz.Pixmap(page.parent, xref)
        except Exception:
            # Some images are masks / CMYK etc.; convert to RGB
            try:
                base = fitz.Pixmap(fitz.csRGB, fitz.Pixmap(page.parent, xref))
                img = base
            except Exception:
                continue

        # Save a master asset for this xref
        master_name = f"img_{page_index}_{xref}.png"
        master_fp = assets_dir / master_name
        if not master_fp.exists():
            try:
                img.save(str(master_fp))
            except Exception:
                pass
        img = None  # release

        # Create an item per placement rect
        for ridx, r in enumerate(rects):
            items.append(ItemModel(
                id=f"img_{page_index}_{xref}_{ridx}",
                type="image",
                x=float(r.x0), y=float(r.y0),
                w=float(r.width), h=float(r.height),
                rotation=0.0,
                layer=0,
                assetId=str(master_fp.name),  # store filename; composer will prefix /assets
            ))

    # --- Text (spans) ---
    d = page.get_text("dict")
    for b in d.get("blocks", []):
        for l in b.get("lines", []):
            for s in l.get("spans", []):
                text = (s.get("text") or "").strip()
                if not text:
                    continue
                x0, y0, x1, y1 = s.get("bbox", [0, 0, 0, 0])
                items.append(ItemModel(
                    id=f"txt_{page_index}_{len(items)}",
                    type="text",
                    x=float(x0), y=float(y0),
                    w=float(x1 - x0), h=float(max(10.0, (y1 - y0))),
                    rotation=0.0,
                    layer=10,
                    content=text,
                    fontFamily=s.get("font") or "Helvetica",
                    fontSize=float(s.get("size") or 12.0),
                    color=_hex_from_rgbint(int(s.get("color", 0x111111))),
                ))

    return items


def parse_to_template(doc_id: str) -> Template:
    """
    Create a fully-editable Template from the uploaded PDF:
      * For each page, generate a 'clean' background PNG with images and text removed.
      * Extract images and text as overlay items.
    """
    doc_dir = Path(get_doc_dir(doc_id))
    src_pdf = fitz.open(str(pdf_path(doc_id)))

    pages: List[PageModel] = []
    for i in range(src_pdf.page_count):
        p = src_pdf[i]
        w, h = float(p.rect.width), float(p.rect.height)

        # Clean background
        bg_rel = f"bg/page_{i}.png"
        bg_abs = doc_dir / bg_rel
        _make_clean_bg_for_page(src_pdf, i, bg_abs, remove_text=True)

        # Overlays
        items = _extract_items_for_page(p, doc_dir, i)

        pages.append(PageModel(
            pageIndex=i,
            width=w, height=h,
            bg=bg_rel,
            items=items,
        ))

    src_pdf.close()

    tpl = Template(docId=doc_id, pages=pages)
    save_template(doc_id, tpl)
    return tpl
