# app/app/services/fields.py
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    FIELD EXTRACTION & ROW APPLICATION SERVICE                 ║
╠══════════════════════════════════════════════════════════════════════════════╣
║ Bridges Excel data and templates. Provides utilities to:                      ║
║                                                                               ║
║   1. extract_fields(): List all editable fields from a template              ║
║   2. apply_row_to_template(): Replace text/image items with row values       ║
║   3. build_template_for_rows(): Duplicate template for every data row        ║
║                                                                               ║
║ KEY CONCEPT: "Field Mapping"                                                  ║
║   Template items have IDs like "SAP CODE", "Product Type", "MRP ROI".        ║
║   Excel columns have headers like "SAP Code", "Product Name", "MRP Roi".    ║
║   This service normalizes both (lowercase, underscored) and matches them.    ║
║   Example: item.id="SAP CODE" matches column "sap_code" → item gets the    ║
║   cell value from that column as its content.                                ║
║                                                                               ║
║ STARTER TEMPLATE OPTIMIZATION:                                                ║
║   build_template_for_rows() packs multiple product rows onto a single page  ║
║   for the "starter" template (stacking them vertically) to avoid generating  ║
║   hundreds of single-product pages for large datasets.                       ║
║                                                                               ║
║ OWNER: pranz.m(pranjalMedhi)                                                  ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

import re
from copy import deepcopy
from typing import Any, Dict, Iterable, List, Tuple, Optional
import math

from app.models.template import Template


def _normalize(name: str) -> str:
    s = (name or "").strip().lower()
    s = re.sub(r"[^a-z0-9]+", "_", s)
    return s.strip("_")


def extract_fields(tpl: Template) -> List[Dict[str, str]]:
    """
    Build a reusable list of field descriptors from text items in the template.
    A field key is derived from the text content; duplicates are collapsed.
    """
    seen = set()
    fields: List[Dict[str, str]] = []
    for p in tpl.pages:
        for it in p.items:
            if getattr(it, "type", None) != "text":
                continue
            key = _normalize(getattr(it, "content", "") or getattr(it, "id", ""))
            if not key or key in seen:
                continue
            seen.add(key)
            fields.append({"key": key, "label": getattr(it, "content", "") or key})
    return fields


def _apply_row_to_text_items(items: Iterable[Dict], row: Dict[str, str]) -> Tuple[List[Dict], int]:
    out = []
    replaced = 0
    for it in items:
        if it.get("type") != "text":
            out.append(it)
            continue
        replacement = None
        id_key = _normalize(str(it.get("id", "")))
        content_key = _normalize(str(it.get("content", "")))
        for col, val in row.items():
            col_key = _normalize(col)
            # Prefer stable item IDs for mapping (important for built-in starter/modern templates).
            if (id_key and id_key == col_key) or (content_key and content_key == col_key):
                replacement = "" if val is None else str(val)
                break
        if replacement is not None:
            updated = dict(it)
            updated["content"] = replacement
            out.append(updated)
            replaced += 1
        else:
            out.append(it)
    return out, replaced


def _pick(row_norm: Dict[str, str], *keys: str) -> Optional[str]:
    for k in keys:
        nk = _normalize(k)
        if nk in row_norm:
            v = row_norm.get(nk)
            return "" if v is None else str(v)
    return None


def _apply_image_mappings(
    items: Iterable[Dict],
    row: Dict[str, str],
    row_norm: Dict[str, str],
    download_asset: Optional[callable] = None,
    image_field: Optional[str] = None,
) -> List[Dict]:
    """
    Fill image items from common image columns (or a user-selected image column).
    This is applied regardless of whether text fields matched.
    """
    out: List[Dict] = []
    for it in items:
        if it.get("type") != "image":
            out.append(it)
            continue

        updated = dict(it)
        val = None

        # 0) Explicit user choice wins
        if image_field:
            val = row.get(image_field)
            if not val:
                val = row_norm.get(_normalize(image_field))

        # 1) Item-id keyed match (e.g. embedded_image, photo, image, etc.)
        if not val:
            key = _normalize(str(it.get("id", "")))
            if key:
                val = _pick(row_norm, key)

        # 2) Common embedded image field produced by Excel parser
        if not val:
            val = row.get("embedded_image") or row_norm.get("embedded_image")

        # 3) Common URL/image columns in customer sheets
        #    Ordered by likelihood of containing actual image paths/URLs.
        if not val:
            for candidate_key in (
                "final_image_high_res_link",
                "image_in_catalogue",
                "image in catalogue",
                "image",
                "image_url",
                "image url",
                "photo",
                "product_image",
                "picture",
                "catalogue_location",
            ):
                cval = _pick(row_norm, candidate_key)
                if cval:
                    cstr = str(cval).strip()
                    # Accept if it looks like a file path, asset ref, or URL
                    if (cstr.startswith("assets/")
                        or cstr.startswith("http://")
                        or cstr.startswith("https://")
                        or ("." in cstr and "/" not in cstr)):
                        val = cstr
                        break

        if val:
            sval = str(val)
            if sval.startswith("assets/") or ("/" not in sval and "." in sval):
                updated["assetId"] = sval
            elif download_asset and (sval.startswith("http://") or sval.startswith("https://")):
                asset_rel = download_asset(sval)
                if asset_rel:
                    updated["assetId"] = asset_rel

        out.append(updated)

    return out


def apply_row_to_template(
    tpl: Template,
    row: Dict[str, str],
    doc_id: Optional[str] = None,
    download_asset: Optional[callable] = None,
    image_field: Optional[str] = None,
) -> Template:
    """
    Return a new Template with text fields replaced by values from the row.
    Matching is case-insensitive and normalized (alnum/underscore) on item IDs/content vs column names.
    If no explicit matches are found, fall back to filling text items in order using row column order.

    Template item IDs are designed to match common Excel column names directly
    (e.g. "Product Type" matches column "Product Type", "MRP ROI" matches "MRP ROI").
    """
    doc_id = doc_id or getattr(tpl, "docId", None) or getattr(tpl, "doc_id", None)
    data = tpl.model_dump() if hasattr(tpl, "model_dump") else tpl.dict()
    pages = []
    ordered_cols = list(row.items())
    row_norm = { _normalize(k): v for k, v in row.items() }

    for p in data.get("pages", []):
        items_raw = p.get("items", [])

        # Match text items to row columns by normalized ID or content
        items, replaced = _apply_row_to_text_items(items_raw, row)

        # Fallback: sequentially fill text items if nothing matched by key
        if replaced == 0 and ordered_cols:
            items_filled = []
            col_iter = iter(ordered_cols)
            for it in items:
                if it.get("type") == "text":
                    try:
                        col_name, col_val = next(col_iter)
                        updated = dict(it)
                        updated["content"] = "" if col_val is None else str(col_val)
                        items_filled.append(updated)
                        continue
                    except StopIteration:
                        pass
                items_filled.append(it)
            items = items_filled

        # Always apply generic image mapping for all templates
        items = _apply_image_mappings(items, row, row_norm, download_asset=download_asset, image_field=image_field)

        pages.append({**p, "items": items})
    data["pages"] = pages
    return Template.model_validate(data)


def build_template_for_rows(
    tpl: Template,
    rows: List[Dict[str, str]],
    download_asset: Optional[callable] = None,
    image_field: Optional[str] = None,
) -> Tuple[Template, int]:
    """
    Duplicate the template for each row.
    Special handling for starter template: pack up to 10 rows per page (2 columns x 5 rows),
    offsetting items into a grid so pages don't explode to 1000+.
    Returns (combined_template, page_count).
    """
    doc_id = getattr(tpl, "docId", None)

    # Starter template: pack 10 per page
    if doc_id == "starter" and tpl.pages:
        base_page = tpl.pages[0]
        base_items = base_page.items

        # bounding box of base items to estimate tile size
        minx = min((it.x for it in base_items), default=0.0)
        miny = min((it.y for it in base_items), default=0.0)
        maxx = max((it.x + it.w for it in base_items), default=400.0)
        maxy = max((it.y + it.h for it in base_items), default=400.0)
        tile_w = max(200.0, maxx - minx)
        tile_h = max(200.0, maxy - miny)
        gutter = 40.0
        cols = 2
        rows_per_page = 5

        combined_pages: List[Dict[str, Any]] = []
        page_idx = 0

        for chunk_start in range(0, len(rows), cols * rows_per_page):
            chunk = rows[chunk_start: chunk_start + cols * rows_per_page]
            page_items: List[Dict[str, Any]] = []

            for idx, row in enumerate(chunk):
                filled = apply_row_to_template(tpl, row, doc_id, download_asset, image_field)
                if not filled.pages:
                    continue
                # take first page items
                items = filled.pages[0].items
                slot_row = idx // cols
                slot_col = idx % cols
                dx = gutter + slot_col * (tile_w + gutter) - minx
                dy = gutter + slot_row * (tile_h + gutter) - miny
                for it in items:
                    d = it.model_dump()
                    d["id"] = f"{d.get('id')}_{chunk_start + idx}"
                    d["x"] = float(d.get("x", 0.0)) + dx
                    d["y"] = float(d.get("y", 0.0)) + dy
                    page_items.append(d)

            page_width = max(base_page.width, cols * (tile_w + gutter) + gutter)
            page_height = max(base_page.height, rows_per_page * (tile_h + gutter) + gutter)
            combined_pages.append({
                "pageIndex": page_idx,
                "width": page_width,
                "height": page_height,
                "bg": None,
                "items": page_items,
            })
            page_idx += 1

        combined = Template.model_validate({"docId": tpl.docId, "pages": combined_pages})
        return combined, len(combined.pages)

    # Default: one page per row
    combined_pages = []
    offset = 0
    for row in rows:
        filled = apply_row_to_template(tpl, row, doc_id, download_asset, image_field)
        for p in filled.pages:
            p_dict = p.model_dump()
            p_dict["pageIndex"] = offset + p.pageIndex
            combined_pages.append(p_dict)
        offset += len(filled.pages)
    combined = Template.model_validate({"docId": tpl.docId, "pages": combined_pages})
    return combined, offset
