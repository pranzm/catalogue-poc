# app/app/services/composer.py
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    PDF COMPOSER SERVICE (Template → PDF Bytes)                ║
╠══════════════════════════════════════════════════════════════════════════════╣
║ Renders a Template model into a finished PDF using reportlab.                ║
║                                                                               ║
║ RENDERING PIPELINE (per page):                                                ║
║   1. Draw the background image (full page, loaded from bg/page_N.png)       ║
║   2. Sort items by layer (images first at layer 0, text at layer 1)         ║
║   3. Draw image items at their positions, with optional rotation             ║
║   4. Two-pass text rendering:                                                ║
║      Pass A: Draw knockout rectangles (white/bg-color behind text)          ║
║      Pass B: Draw the actual text using mapped fonts                        ║
║   5. Handle Unicode via fallback TTF font if core fonts don't support it    ║
║                                                                               ║
║ FONT MAPPING:                                                                 ║
║   PDF font names (from pdfplumber) → reportlab standard fonts               ║
║   Example: "ArialMT" → "Helvetica", "Arial-BoldMT" → "Helvetica-Bold"      ║
║   Unknown characters fall back to a configurable TTF (env: CATALOGUE_       ║
║   FALLBACK_FONT).                                                            ║
║                                                                               ║
║ COORDINATE SYSTEM:                                                            ║
║   Template uses top-left origin (y increases downward).                      ║
║   reportlab uses bottom-left origin (y increases upward).                    ║
║   This service converts: rl_y = page_height - template_y - item_height       ║
║                                                                               ║
║ OWNER: pranz.m(pranjalMedhi)                                                  ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

import io
import math
import os
import re
from typing import Optional, Tuple

import pypdfium2 as pdfium
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

from ..models.template import Template


# ---------------- font + color utilities ----------------


def _map_font(name: Optional[str]) -> str:
    """Map arbitrary font names to reportlab standard fonts."""
    if not name:
        return "Helvetica"
    n = name.lower().strip()
    if "+" in n:
        n = n.split("+", 1)[1]
    n = n.replace(",", " ").replace("_", "-")

    if "courier" in n or "mono" in n or n.startswith("cour"):
        base = "cour"
    elif "times" in n or "times-roman" in n or "serif" in n or n.startswith("ti"):
        base = "times"
    elif "symbol" in n:
        return "Symbol"
    elif "zapf" in n or "dingbat" in n:
        return "ZapfDingbats"
    else:
        base = "helv"

    bold = ("bold" in n) or n.endswith("bd") or "-bd" in n
    italic = ("italic" in n) or ("oblique" in n) or n.endswith("it") or "-it" in n

    if base == "helv":
        if bold and italic:
            return "Helvetica-BoldOblique"
        if bold:
            return "Helvetica-Bold"
        if italic:
            return "Helvetica-Oblique"
        return "Helvetica"
    if base == "times":
        if bold and italic:
            return "Times-BoldItalic"
        if bold:
            return "Times-Bold"
        if italic:
            return "Times-Italic"
        return "Times-Roman"
    if base == "cour":
        if bold and italic:
            return "Courier-BoldOblique"
        if bold:
            return "Courier-Bold"
        if italic:
            return "Courier-Oblique"
        return "Courier"
    return "Helvetica"


def _parse_hex_color(hex_str: Optional[str]) -> Tuple[float, float, float]:
    if not hex_str:
        return (0.0, 0.0, 0.0)
    s = hex_str.strip().lower()
    if s.startswith("#") and len(s) == 7:
        try:
            r = int(s[1:3], 16) / 255.0
            g = int(s[3:5], 16) / 255.0
            b = int(s[5:7], 16) / 255.0
            return (r, g, b)
        except Exception:
            return (0.0, 0.0, 0.0)
    return (0.0, 0.0, 0.0)


def _finite_number(v: Optional[float], default: float = 0.0) -> float:
    try:
        f = float(v)
        return f if math.isfinite(f) else default
    except Exception:
        return default


def _safe_rect(
    x: float,
    y: float,
    w: float,
    h: float,
    page_w: float,
    page_h: float,
    min_size: float = 0.5,
):
    x = _finite_number(x, 0.0)
    y = _finite_number(y, 0.0)
    w = _finite_number(w, 0.0)
    h = _finite_number(h, 0.0)
    if w < min_size or h < min_size:
        return None
    x = max(0.0, min(x, max(0.0, page_w - min_size)))
    y = max(0.0, min(y, max(0.0, page_h - min_size)))
    w = min(w, page_w - x)
    h = min(h, page_h - y)
    if w < min_size or h < min_size:
        return None
    return (x, y, w, h)


# ---------------- unicode fallback ----------------

_WINANSI_ALLOWED = set(range(32, 127)) | {
    128,
    129,
    130,
    131,
    132,
    133,
    134,
    135,
    136,
    137,
    138,
    139,
    140,
    142,
    145,
    146,
    147,
    148,
    149,
    150,
    151,
    152,
    153,
    154,
    155,
    156,
    158,
    159,
}
_LIGATURES = {0xFB00, 0xFB01, 0xFB02, 0xFB03, 0xFB04, 0xFB05, 0xFB06}
_FALLBACK_FONT_NAME = "CatalogueFallback"


def _needs_unicode_font(s: str) -> bool:
    for ch in s:
        o = ord(ch)
        if o in _LIGATURES:
            return True
        if o not in _WINANSI_ALLOWED and o not in (
            0x20AC,
            0x2013,
            0x2014,
            0x2018,
            0x2019,
            0x201C,
            0x201D,
            0x2022,
            0x2026,
        ):
            return True
    return False


def _fallback_font_path() -> Optional[str]:
    envp = os.environ.get("CATALOGUE_FALLBACK_FONT")
    if envp and os.path.exists(envp):
        return envp
    base_app = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ttf = os.path.join(base_app, "resources", "fonts", "NotoSans-Regular.ttf")
    return ttf if os.path.exists(ttf) else None


def _register_fallback_font() -> Optional[str]:
    path = _fallback_font_path()
    if not path:
        return None
    try:
        if _FALLBACK_FONT_NAME not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(_FALLBACK_FONT_NAME, path))
        return _FALLBACK_FONT_NAME
    except Exception:
        return None


def _to_win_ansi(s: str) -> str:
    try:
        return s.encode("cp1252", errors="ignore").decode("cp1252")
    except Exception:
        return "".join(ch if ord(ch) < 128 else "?" for ch in s)


# ---------------- drawing helpers ----------------


def _draw_background(c: canvas.Canvas, page_w: float, page_h: float, bg_path: str) -> None:
    try:
        c.drawImage(ImageReader(bg_path), 0, 0, width=page_w, height=page_h, mask="auto")
    except Exception:
        pass


def _draw_image_item(
    c: canvas.Canvas,
    page_h: float,
    image_path: str,
    x: float,
    y: float,
    w: float,
    h: float,
    rotation: float,
) -> None:
    # Template coordinates are top-left origin; reportlab is bottom-left.
    y_bl = page_h - y - h
    try:
        if abs(rotation) < 0.01:
            c.drawImage(ImageReader(image_path), x, y_bl, width=w, height=h, mask="auto")
            return

        cx = x + (w / 2.0)
        cy = y_bl + (h / 2.0)
        c.saveState()
        c.translate(cx, cy)
        c.rotate(-rotation)  # negate to align better with canvas-like clockwise rotation
        c.drawImage(ImageReader(image_path), -(w / 2.0), -(h / 2.0), width=w, height=h, mask="auto")
        c.restoreState()
    except Exception:
        return


def _draw_text_item(
    c: canvas.Canvas,
    page_h: float,
    x: float,
    y: float,
    w: float,
    h: float,
    content: str,
    font_name: str,
    font_size: float,
    color: Tuple[float, float, float],
    rotation: float,
) -> None:
    def _string_width(txt: str, name: str, size: float) -> float:
        try:
            return float(pdfmetrics.stringWidth(txt, name, size))
        except Exception:
            try:
                return float(pdfmetrics.stringWidth(txt, "Helvetica", size))
            except Exception:
                # Last resort heuristic keeps export resilient even if font metrics fail.
                return float(len(txt)) * max(size * 0.55, 1.0)

    def _split_long_token(token: str, max_width: float, name: str, size: float) -> list[str]:
        if not token:
            return [""]
        if max_width <= 1:
            return [token]
        parts: list[str] = []
        cur = ""
        for ch in token:
            cand = cur + ch
            if cur and _string_width(cand, name, size) > max_width:
                parts.append(cur)
                cur = ch
            else:
                cur = cand
        if cur:
            parts.append(cur)
        return parts or [token]

    def _wrap_text(text: str, max_width: float, name: str, size: float) -> list[str]:
        wrapped: list[str] = []
        raw_lines = text.splitlines() or [text]
        for raw in raw_lines:
            line = raw.strip()
            if not line:
                wrapped.append("")
                continue
            words = re.split(r"\s+", line)
            cur = ""
            for word in words:
                if not word:
                    continue
                if _string_width(word, name, size) > max_width:
                    # Flush current line before chunking overlong word.
                    if cur:
                        wrapped.append(cur)
                        cur = ""
                    wrapped.extend(_split_long_token(word, max_width, name, size))
                    continue

                cand = word if not cur else f"{cur} {word}"
                if not cur or _string_width(cand, name, size) <= max_width:
                    cur = cand
                else:
                    wrapped.append(cur)
                    cur = word
            if cur or not words:
                wrapped.append(cur)
        return wrapped or [text]

    c.setFillColorRGB(color[0], color[1], color[2])

    try:
        c.setFont(font_name, font_size)
        effective_font = font_name
    except Exception:
        c.setFont("Helvetica", font_size)
        effective_font = "Helvetica"

    line_height = max(font_size * 1.2, 1.0)
    max_width = max(w, 1.0)
    lines = _wrap_text(content, max_width, effective_font, font_size)
    start_baseline = page_h - y - min(h, font_size * 0.9)
    y_bl = page_h - y - h

    if abs(rotation) < 0.01:
        # Match editor behavior more closely: constrain drawing to the text box.
        path = c.beginPath()
        path.rect(x, y_bl, max(w, 0.5), max(h, 0.5))
        c.saveState()
        c.clipPath(path, stroke=0, fill=0)
        for i, line in enumerate(lines):
            yy = start_baseline - (i * line_height)
            if yy < (y_bl - line_height):
                break
            c.drawString(x, yy, line)
        c.restoreState()
        return

    c.saveState()
    c.translate(x, start_baseline)
    c.rotate(-rotation)
    for i, line in enumerate(lines):
        yy = -(i * line_height)
        c.drawString(0, yy, line)
    c.restoreState()


def _render_fallback_bg(
    source_pdf_path: str,
    page_index: int,
    out_png_path: str,
    dpi: int,
) -> Optional[str]:
    if not os.path.exists(source_pdf_path):
        return None
    try:
        pdf = pdfium.PdfDocument(source_pdf_path)
        try:
            page = pdf[page_index]
            try:
                bitmap = page.render(scale=float(dpi) / 72.0, rotation=0)
                pil = bitmap.to_pil()
                pil.save(out_png_path, format="PNG")
                return out_png_path
            finally:
                if hasattr(page, "close"):
                    page.close()
        finally:
            pdf.close()
    except Exception:
        return None


# ---------------- main composer ----------------


def compose_pdf(tpl: Template, doc_dir: str) -> bytes:
    """Compose a PDF bytes payload from template pages and assets."""
    unicode_font_name = _register_fallback_font()

    source_pdf_path = None
    try:
        pdf_name = next((f for f in os.listdir(doc_dir) if f.lower().endswith(".pdf")), None)
        if pdf_name:
            source_pdf_path = os.path.join(doc_dir, pdf_name)
    except Exception:
        source_pdf_path = None

    fallback_cache_dir = os.path.join(doc_dir, "_bg_cache")
    os.makedirs(fallback_cache_dir, exist_ok=True)

    buf = io.BytesIO()
    c = canvas.Canvas(buf)

    for p in tpl.pages:
        page_w = _finite_number(getattr(p, "width", 0.0), 0.0)
        page_h = _finite_number(getattr(p, "height", 0.0), 0.0)
        if page_w <= 1.0 or page_h <= 1.0:
            continue

        c.setPageSize((page_w, page_h))

        # 1) Background
        bg_rel = getattr(p, "bg", None)
        # Support bg as hex color (e.g. "#f8fafc") or image path
        bg_is_color = bg_rel and bg_rel.startswith("#") and len(bg_rel) in (4, 7, 9)
        if bg_is_color:
            bg_color = _parse_hex_color(bg_rel)
            c.setFillColorRGB(bg_color[0], bg_color[1], bg_color[2])
            c.rect(0, 0, page_w, page_h, stroke=0, fill=1)
        bg_path = os.path.join(doc_dir, bg_rel) if (bg_rel and not bg_is_color) else None
        if bg_path and os.path.exists(bg_path):
            _draw_background(c, page_w, page_h, bg_path)
        elif source_pdf_path is not None and not bg_is_color:
            fallback_bg = os.path.join(fallback_cache_dir, f"page_{int(getattr(p, 'pageIndex', 0))}.png")
            rendered = _render_fallback_bg(source_pdf_path, int(getattr(p, "pageIndex", 0)), fallback_bg, 150)
            if rendered and os.path.exists(rendered):
                _draw_background(c, page_w, page_h, rendered)

        # 2) Items sorted by layer (images under text)
        items = sorted(getattr(p, "items", []) or [], key=lambda x: (getattr(x, "layer", 0), getattr(x, "type", "text") != "image"))

        # 2a-pre) Draw item background colors (bg field)
        for it in items:
            if getattr(it, "visible", True) is False:
                continue
            item_bg = getattr(it, "bg", None)
            if not item_bg:
                continue
            rect = _safe_rect(
                getattr(it, "x", 0),
                getattr(it, "y", 0),
                getattr(it, "w", 0),
                getattr(it, "h", 0),
                page_w,
                page_h,
            )
            if rect is None:
                continue
            bg_color = _parse_hex_color(item_bg)
            c.setFillColorRGB(bg_color[0], bg_color[1], bg_color[2])
            y_bl = page_h - rect[1] - rect[3]
            c.rect(rect[0], y_bl, rect[2], rect[3], stroke=0, fill=1)

        # 2a) Images/icons
        for it in items:
            if getattr(it, "visible", True) is False:
                continue
            if getattr(it, "type", "") not in ("image", "icon"):
                continue

            rect = _safe_rect(
                getattr(it, "x", 0),
                getattr(it, "y", 0),
                getattr(it, "w", 0),
                getattr(it, "h", 0),
                page_w,
                page_h,
            )
            if rect is None:
                continue

            asset_id = getattr(it, "assetId", None)
            if not asset_id:
                continue

            asset_path = os.path.join(doc_dir, "assets", os.path.basename(asset_id))
            if not os.path.exists(asset_path):
                continue

            rotation = _finite_number(getattr(it, "rotation", 0.0), 0.0)
            _draw_image_item(c, page_h, asset_path, rect[0], rect[1], rect[2], rect[3], rotation)

        # 2b) Texts
        for it in items:
            if getattr(it, "visible", True) is False:
                continue
            if getattr(it, "type", "") != "text":
                continue

            rect = _safe_rect(
                getattr(it, "x", 0),
                getattr(it, "y", 0),
                max(getattr(it, "w", 0), 1.0),
                max(getattr(it, "h", 0), 10.0),
                page_w,
                page_h,
            )
            if rect is None:
                continue

            content = getattr(it, "content", "") or ""
            if not content.strip():
                continue

            font_size = max(1.0, _finite_number(getattr(it, "fontSize", 12.0), 12.0))
            color = _parse_hex_color(getattr(it, "color", "#111111"))
            rotation = _finite_number(getattr(it, "rotation", 0.0), 0.0)

            needs_unicode = _needs_unicode_font(content)
            if needs_unicode and unicode_font_name:
                font_name = unicode_font_name
                text_value = content
            else:
                font_name = _map_font(getattr(it, "fontFamily", None))
                text_value = content if not needs_unicode else _to_win_ansi(content)

            _draw_text_item(
                c,
                page_h,
                rect[0],
                rect[1],
                rect[2],
                rect[3],
                text_value,
                font_name,
                font_size,
                color,
                rotation,
            )

        c.showPage()

    c.save()
    return buf.getvalue()
