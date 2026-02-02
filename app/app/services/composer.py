"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                         PDF COMPOSER SERVICE                                  ║
╠══════════════════════════════════════════════════════════════════════════════╣
║ Generates final PDF files from editable Template models.                      ║
║                                                                               ║
║ KEY ALGORITHM:                                                                ║
║   1. Create new blank PDF with PyMuPDF                                       ║
║   2. For each page in template:                                              ║
║      a) Insert background image (full page)                                  ║
║      b) Sort items by layer (images first, then text)                        ║
║      c) Draw images at their positions with rotation                         ║
║      d) Two-pass text rendering:                                             ║
║         - Pass A: Draw white "knockout" rectangles behind text               ║
║         - Pass B: Draw actual text using fonts                               ║
║   3. Return PDF as bytes                                                      ║
║                                                                               ║
║ FONT HANDLING:                                                                ║
║   - Maps font families to PDF core 14 fonts (Helvetica, Times, Courier)      ║
║   - Falls back to Unicode TTF font for non-Latin characters                  ║
║   - Uses WinAnsi encoding as final fallback                                   ║
║                                                                               ║
║ WHY TWO-PASS TEXT?                                                           ║
║   When using original PDF backgrounds (not clean PNGs), text from the        ║
║   original PDF may show through. The knockout pass draws white rectangles    ║
║   behind new text to ensure it's readable.                                   ║
║                                                                               ║
║ OWNER: pranz.m(pranjalMedhi)                                                  ║
║ DEPENDENCIES: PyMuPDF (fitz)                                                  ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

import io
import os
import math
from typing import Optional, Tuple

import fitz  # PyMuPDF - core PDF library
from ..models.template import Template


# ---------------- font + color utilities ----------------

def _map_font(name: Optional[str]) -> str:
    """Map arbitrary font names to PDF standard 14 core fonts."""
    if not name:
        return "helv"
    n = name.lower().strip()
    if "+" in n:
        n = n.split("+", 1)[1]
    n = n.replace(",", " ").replace("_", "-")

    if "courier" in n or "mono" in n or n.startswith("cour"):
        base = "cour"
    elif "times" in n or "times-roman" in n or "serif" in n or n.startswith("ti"):
        base = "ti"
    elif "symbol" in n:
        return "symb"
    elif "zapf" in n or "dingbat" in n:
        return "zapf"
    else:
        base = "helv"

    bold = ("bold" in n) or n.endswith("bd") or "-bd" in n
    italic = ("italic" in n) or ("oblique" in n) or n.endswith("it") or "-it" in n

    if base == "helv":
        if bold and italic: return "helvbi"
        if bold: return "helvb"
        if italic: return "helvi"
        return "helv"
    if base == "ti":
        if bold and italic: return "tibi"
        if bold: return "tib"
        if italic: return "tii"
        return "ti"
    if base == "cour":
        if bold and italic: return "courbi"
        if bold: return "courb"
        if italic: return "couri"
        return "cour"
    return "helv"


def _parse_hex_color(hex_str: Optional[str]) -> Tuple[float, float, float]:
    if not hex_str:
        return (0, 0, 0)
    s = hex_str.strip().lower()
    if s.startswith("#") and len(s) == 7:
        r = int(s[1:3], 16) / 255.0
        g = int(s[3:5], 16) / 255.0
        b = int(s[5:7], 16) / 255.0
        return (r, g, b)
    return (0, 0, 0)


def _finite_number(v: Optional[float], default: float = 0.0) -> float:
    try:
        f = float(v)
        return f if math.isfinite(f) else default
    except Exception:
        return default


def _safe_rect(x: float, y: float, w: float, h: float,
               page_w: float, page_h: float, min_size: float = 0.5):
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
    r = fitz.Rect(x, y, x + w, y + h)
    if r.width <= 0 or r.height <= 0:
        return None
    return r


# ---------------- Unicode detection / fallback font ----------------

_WINANSI_ALLOWED = set(range(32, 127)) | {
    128,129,130,131,132,133,134,135,136,137,138,139,140,142,145,146,147,148,149,150,151,152,153,154,155,156,158,159
}
_LIGATURES = {0xFB00, 0xFB01, 0xFB02, 0xFB03, 0xFB04, 0xFB05, 0xFB06}

def _needs_unicode_font(s: str) -> bool:
    for ch in s:
        o = ord(ch)
        if o in _LIGATURES:
            return True
        if o not in _WINANSI_ALLOWED and o not in (0x20AC, 0x2013, 0x2014, 0x2018, 0x2019, 0x201C, 0x201D, 0x2022, 0x2026):
            return True
    return False

def _fallback_font_path() -> Optional[str]:
    envp = os.environ.get("CATALOGUE_FALLBACK_FONT")
    if envp and os.path.exists(envp):
        return envp
    base_app = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ttf = os.path.join(base_app, "resources", "fonts", "NotoSans-Regular.ttf")
    return ttf if os.path.exists(ttf) else None

def _to_win_ansi(s: str) -> str:
    try:
        return s.encode("cp1252", errors="ignore").decode("cp1252")
    except Exception:
        return "".join(ch if ord(ch) < 128 else "?" for ch in s)


# ---------------- drawing helpers ----------------

def _draw_text(page: fitz.Page,
               rect: fitz.Rect,
               content: str,
               fontname: Optional[str],
               fontsize: float,
               color: Tuple[float, float, float],
               rotate: int,
               fallback_fontfile: Optional[str]):
    """
    Draw text robustly:
      - try core font in a textbox
      - if nothing drawn, expand the box vertically *and* horizontally
      - then try Unicode TTF if needed / requested
      - final fallback: draw point-text with Helvetica WinAnsi
    """
    # 1) try core font textbox
    try:
        n = page.insert_textbox(
            rect, content,
            fontsize=fontsize,
            fontname=fontname or "helv",
            color=color,
            rotate=rotate,
            align=0,  # left
        )
        if n > 0:
            return
    except Exception as ex:
        # Only ignore "need font file" here; other exceptions will be handled later
        if "need font file" not in str(ex).lower():
            pass

    # 2) expand the box in both directions and try again (core font)
    try:
        expanded = fitz.Rect(rect.x0, rect.y0, rect.x1 + fontsize * 40, rect.y0 + fontsize * 1.6)
        n = page.insert_textbox(
            expanded, content,
            fontsize=fontsize,
            fontname=fontname or "helv",
            color=color,
            rotate=rotate,
            align=0,
        )
        if n > 0:
            return
    except Exception:
        pass

    # 3) Try fallback TTF (Unicode) in a generous textbox
    if fallback_fontfile and os.path.exists(fallback_fontfile):
        try:
            generous = fitz.Rect(rect.x0, rect.y0, rect.x0 + max(rect.width, fontsize * 60), rect.y0 + fontsize * 1.8)
            n = page.insert_textbox(
                generous, content,
                fontsize=fontsize,
                fontfile=fallback_fontfile,
                color=color,
                rotate=rotate,
                align=0,
            )
            if n > 0:
                return
        except Exception:
            pass

    # 4) Final fallback: point text using WinAnsi-safe string
    safe = _to_win_ansi(content)
    baseline = fitz.Point(rect.x0, min(page.rect.br.y - 1, rect.y0 + fontsize * 0.85))
    try:
        if fallback_fontfile and os.path.exists(fallback_fontfile):
            page.insert_text(
                baseline, safe,
                fontsize=fontsize,
                fontfile=fallback_fontfile,
                color=color,
                rotate=rotate,
            )
        else:
            page.insert_text(
                baseline, safe,
                fontsize=fontsize,
                fontname="helv",
                color=color,
                rotate=rotate,
            )
    except Exception:
        return


def _measure_text(page: fitz.Page, text: str, fontsize: float,
                  fontname: Optional[str] = None, fontfile: Optional[str] = None) -> float:
    try:
        if fontfile:
            return float(page.get_text_length(text, fontsize=fontsize, fontfile=fontfile))
        return float(page.get_text_length(text, fontsize=fontsize, fontname=fontname or "helv"))
    except Exception:
        return max(1.0, len(text) * fontsize * 0.55)

def _knockout_text_strip(page: fitz.Page, rect: fitz.Rect, content: str,
                         fontsize: float, fontname: Optional[str],
                         fontfile: Optional[str], page_w: float, page_h: float):
    """Clear only a thin strip behind the text; skip if the box is too wide."""
    if rect.width > page_w * 0.6:
        return
    lh = min(rect.height, fontsize * 1.35)
    y = rect.y0
    for line in (content.splitlines() or [content]):
        w = _measure_text(page, line, fontsize, fontname=fontname, fontfile=fontfile)
        x1 = min(rect.x1, rect.x0 + w + fontsize * 0.25)
        r = fitz.Rect(rect.x0, y, x1, min(rect.y1, y + lh))
        try:
            page.draw_rect(r, fill=(1, 1, 1), color=None, width=0)
        except Exception:
            pass
        y += lh
        if y >= rect.y1 - 0.5:
            break


# ---------------- main composer ----------------

def compose_pdf(tpl: Template, doc_dir: str) -> bytes:
    """
    Compose a new PDF using the pre-rendered page backgrounds (tpl.pages[i].bg)
    and overlay items. Text rendering is robust and done in two passes
    (knockouts first, then draw) to avoid erasing text inadvertently.
    """
    # Keep around the original PDF only if a page has no bg (shouldn't happen now)
    src_pdf = None
    try:
        pdf_name = next((f for f in os.listdir(doc_dir) if f.lower().endswith(".pdf")), None)
        if pdf_name:
            src_pdf = fitz.open(os.path.join(doc_dir, pdf_name))
    except Exception:
        src_pdf = None

    unicode_ttf = _fallback_font_path()
    out = fitz.open()

    for p in tpl.pages:
        page = out.new_page(width=p.width, height=p.height)

        # 1) Background
        bg_rel = getattr(p, "bg", None)
        if bg_rel:
            bg_path = os.path.join(doc_dir, bg_rel)
            if os.path.exists(bg_path):
                page.insert_image(fitz.Rect(0, 0, p.width, p.height), filename=bg_path)
        elif src_pdf is not None:
            try:
                page.show_pdf_page(fitz.Rect(0, 0, p.width, p.height), src_pdf, p.pageIndex)
            except Exception:
                pass

        # 2) Items sorted by layer (images under text)
        items = sorted(p.items, key=lambda x: (x.layer, x.type != "image"))

        #   2a) draw images/icons
        for it in items:
            # skip invisible items
            if getattr(it, 'visible', True) is False:
                continue
            if it.type not in ("image", "icon"):
                continue
            rect = _safe_rect(getattr(it, "x", 0), getattr(it, "y", 0),
                              getattr(it, "w", 0), getattr(it, "h", 0),
                              p.width, p.height)
            if rect is None:
                continue
            asset_id = getattr(it, "assetId", None)
            if not asset_id:
                continue
            fn = os.path.join(doc_dir, "assets", os.path.basename(asset_id))
            if not os.path.exists(fn):
                continue
            rotate = int(getattr(it, "rotation", 0) or 0)
            try:
                page.insert_image(rect, filename=fn, rotate=rotate)
            except Exception:
                continue

                #   2b) collect texts for two-pass render
        texts = []
        for it in items:
            if getattr(it, "visible", True) is False:
                continue
            if it.type != "text":
                continue

            # raw geometry
            x = float(getattr(it, "x", 0) or 0.0)
            y = float(getattr(it, "y", 0) or 0.0)
            w = float(getattr(it, "w", 0) or 0.0)
            h = float(getattr(it, "h", 0) or 0.0)

            # basic safe rect first
            rect = _safe_rect(x, y, max(w, 1.0), max(h, 10.0), p.width, p.height)
            if rect is None:
                continue

            content = getattr(it, "content", "") or ""
            fontsize = float(getattr(it, "fontSize", 12) or 12)
            rotate = int(getattr(it, "rotation", 0) or 0)
            color = _parse_hex_color(getattr(it, "color", "#111111"))

            # font choice & width measurement
            need_uni = _needs_unicode_font(content)
            core_name = _map_font(getattr(it, "fontFamily", None))
            # measure with whichever path we'll likely use
            if need_uni and unicode_ttf:
                text_w = _measure_text(page, content, fontsize, fontfile=unicode_ttf)
            else:
                text_w = _measure_text(page, content, fontsize, fontname=core_name)

            # widen rect if it's narrower than the measured width
            desired_w = text_w + fontsize * 0.35
            if rect.width < desired_w:
                rect = _safe_rect(x, y, min(p.width - x, desired_w), max(h, fontsize * 1.35), p.width, p.height)
                if rect is None:
                    continue

            texts.append({
                "rect": rect,
                "content": content,
                "fontname": None if (need_uni and unicode_ttf) else core_name,
                "fontsize": fontsize,
                "color": color,
                "rotate": rotate,
            })


        #   2c) PASS A: knockouts for all texts first (only if we used original PDF background)
        do_knockout = (not bg_rel and src_pdf is not None
                       and os.environ.get("CATALOGUE_TEXT_KNOCKOUT", "on").lower() != "off")
        if do_knockout:
            for t in texts:
                if not t["content"]:
                    continue
                if _needs_unicode_font(t["content"]) and unicode_ttf:
                    _knockout_text_strip(page, t["rect"], t["content"], t["fontsize"],
                                         None, unicode_ttf, p.width, p.height)
                else:
                    _knockout_text_strip(page, t["rect"], t["content"], t["fontsize"],
                                         t["fontname"], None, p.width, p.height)

        #   2d) PASS B: draw all texts
        for t in texts:
            content = t["content"]
            fontname = None if (_needs_unicode_font(content) and unicode_ttf) else t["fontname"]
            _draw_text(page, t["rect"], content, fontname, t["fontsize"], t["color"], t["rotate"], unicode_ttf)

    buf = io.BytesIO()
    out.save(buf)
    out.close()
    if src_pdf is not None:
        src_pdf.close()
    return buf.getvalue()
