# app/app/services/fields.py
import re
from copy import deepcopy
from typing import Dict, Iterable, List, Tuple, Optional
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
        if not val:
            val = _pick(
                row_norm,
                "image in catalogue",
                "image_in_catalogue",
                "catalogue_location",
                "final_image_high_res_link",
                "image",
                "image url",
                "image_url",
                "photo",
                "product_image",
                "picture",
            )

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
    Matching is case-insensitive and normalized (alnum/underscore) on the text content vs column names.
    If no explicit matches are found, fall back to filling text items in order using row column order.
    """
    doc_id = doc_id or getattr(tpl, "docId", None) or getattr(tpl, "doc_id", None)
    data = tpl.model_dump() if hasattr(tpl, "model_dump") else tpl.dict()
    pages = []
    ordered_cols = list(row.items())
    row_norm = { _normalize(k): v for k, v in row.items() }

    # Special mapping for starter template IDs
    starter_content: Dict[str, str] = {}
    image_url = None
    if doc_id == "starter":
        title = _pick(row_norm, "product_type", "product", "product title", "title") or ""
        subtitle = _pick(row_norm, "category", "sub category", "range") or ""
        desc = _pick(row_norm, "description", "desc", "details") or ""
        price = _pick(row_norm, "mrp_roi", "mrp south", "mrp", "price") or ""
        cta = _pick(row_norm, "sap code", "code", "final code", "master code") or ""
        # User requested to ignore "final image high res link" to avoid slow downloads
        image_url = _pick(row_norm, "image in catalogue", "image", "image url", "catalogue_location")
        # If a specific image field is requested, take its value (assetId or filename)
        if image_field:
            val = row.get(image_field) or row_norm.get(_normalize(image_field))
            if val:
                image_url = str(val)
        starter_content = {
            "title": title,
            "subtitle": subtitle,
            "desc": desc,
            "price": price,
            "cta": cta,
            "image_url": image_url or "",
        }

    for p in data.get("pages", []):
        items_raw = p.get("items", [])

        # If starter: map known IDs directly
        replaced = 0
        if starter_content:
            mapped: List[Dict] = []
            for it in items_raw:
                if it.get("type") == "text" and it.get("id") in starter_content and starter_content.get(it.get("id")):
                    updated = dict(it)
                    updated["content"] = starter_content[it["id"]]
                    mapped.append(updated)
                    replaced += 1
                elif it.get("type") == "image" and it.get("id") in ("image", "embedded_image"):
                    updated = dict(it)
                    # embedded image already present
                    emb = row.get("embedded_image")
                    if emb:
                        updated["assetId"] = emb
                    elif starter_content.get("image_url"):
                        img_val = starter_content["image_url"]
                        # If already an asset or filename, set directly
                        if img_val.startswith("assets/") or ("/" not in img_val and "." in img_val):
                            updated["assetId"] = img_val
                        elif download_asset:
                            asset_rel = download_asset(img_val)
                            if asset_rel:
                                updated["assetId"] = asset_rel
                    mapped.append(updated)
                else:
                    mapped.append(it)
            items_raw = mapped

        items, matched = _apply_row_to_text_items(items_raw, row)
        replaced += matched

        # fallback: sequentially fill text items if nothing matched by key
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

        # Always apply generic image mapping (modern flow was skipping images when text fields matched).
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
