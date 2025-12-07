# app/app/services/fields.py
import re
from copy import deepcopy
from typing import Dict, Iterable, List, Tuple, Optional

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
        key = _normalize(str(it.get("content", "")) or str(it.get("id", "")))
        replacement = None
        for col, val in row.items():
            if key and key == _normalize(col):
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


def apply_row_to_template(
    tpl: Template,
    row: Dict[str, str],
    doc_id: Optional[str] = None,
    download_asset: Optional[callable] = None,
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
        image_url = _pick(row_norm, "final image high res link", "image in catalogue", "image", "image url", "catalogue location")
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
                elif it.get("type") == "image" and it.get("id") == "image" and starter_content.get("image_url"):
                    updated = dict(it)
                    if download_asset:
                        asset_rel = download_asset(starter_content["image_url"])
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

        pages.append({**p, "items": items})
    data["pages"] = pages
    return Template.model_validate(data)


def build_template_for_rows(
    tpl: Template,
    rows: List[Dict[str, str]],
    download_asset: Optional[callable] = None,
) -> Tuple[Template, int]:
    """
    Duplicate the template for each row and append the pages, updating pageIndex so
    they remain unique/ordered. Returns (combined_template, page_count).
    """
    combined_pages = []
    offset = 0
    for row in rows:
        filled = apply_row_to_template(tpl, row, getattr(tpl, "docId", None), download_asset)
        for p in filled.pages:
            p_dict = p.model_dump()
            p_dict["pageIndex"] = offset + p.pageIndex
            combined_pages.append(p_dict)
        offset += len(filled.pages)
    combined = Template.model_validate({"docId": tpl.docId, "pages": combined_pages})
    return combined, offset
