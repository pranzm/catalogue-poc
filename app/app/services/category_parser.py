# app/app/services/category_parser.py
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                      EXCEL CATEGORY PARSER SERVICE                            ║
╠══════════════════════════════════════════════════════════════════════════════╣
║ Parses Excel "Master Files" to extract product hierarchy for catalogues.     ║
║                                                                               ║
║ INPUT:  Excel (.xlsx) with columns like:                                     ║
║         Category | Sub Category | SAP CODE | Product Type | MRP | Image     ║
║                                                                               ║
║ OUTPUT: CatalogueHierarchy data model:                                       ║
║         └── Category (e.g., "Sanitaryware")                                  ║
║             └── SubCategory (e.g., "Wall Hung WC")                          ║
║                 └── ProductData (SAP code, price, features, image)          ║
║                                                                               ║
║ KEY ALGORITHM:                                                                ║
║   1. _find_header_row():                                                     ║
║      - Scan first 20 rows for "Category" + "Sub Category" columns           ║
║      - Build column index map for all fields                                 ║
║                                                                               ║
║   2. _extract_images():                                                      ║
║      - Access worksheet._images (embedded images in cells)                   ║
║      - Map each image to its anchor row                                      ║
║      - Save to assets/ directory                                             ║
║                                                                               ║
║   3. Iterate data rows:                                                      ║
║      - Extract Category, SubCategory, Product data                          ║
║      - Link embedded images by row index                                     ║
║      - Build nested hierarchy structure                                      ║
║                                                                               ║
║ OWNER: pranz.m(pranjalMedhi)                                                  ║
║ DEPENDENCIES: openpyxl                                                        ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path
from pydantic import BaseModel, Field
from concurrent.futures import ThreadPoolExecutor, as_completed
import openpyxl
from openpyxl.drawing.image import Image
import uuid
import urllib.request
from urllib.parse import urlparse
import os


class ProductData(BaseModel):
    """Individual product extracted from Excel."""
    sap_code: str
    product_type: str
    description: str
    range_name: Optional[str] = None
    mrp_roi: Optional[float] = None
    mrp_south: Optional[float] = None
    dimensions: Optional[str] = None
    length: Optional[float] = None
    width: Optional[float] = None
    height: Optional[float] = None
    image_link: Optional[str] = None
    technical_drawing: Optional[str] = None
    features: List[str] = Field(default_factory=list)
    raw_data: Dict[str, Any] = Field(default_factory=dict)


class SubCategory(BaseModel):
    """Subcategory grouping products."""
    name: str
    products: List[ProductData] = Field(default_factory=list)
    
    @property
    def product_count(self) -> int:
        return len(self.products)


class Category(BaseModel):
    """Top-level category containing subcategories."""
    name: str
    subcategories: List[SubCategory] = Field(default_factory=list)
    
    @property
    def subcategory_count(self) -> int:
        return len(self.subcategories)
    
    @property
    def total_products(self) -> int:
        return sum(sc.product_count for sc in self.subcategories)


class CatalogueHierarchy(BaseModel):
    """Complete catalogue hierarchy parsed from Excel."""
    categories: List[Category] = Field(default_factory=list)
    source_file: Optional[str] = None
    total_products: int = 0
    
    @property
    def category_count(self) -> int:
        return len(self.categories)


# Known feature columns (columns that represent product features/icons)
FEATURE_COLUMNS = [
    "Anti- Microbial", "Inbuilt Jet", "Green UIPC", "JetLet Flushing",
    "Compact Design", "Silent Flushing", "Vortex", "Rimless",
    "Siphonic", "Blind Installation", "UF", "ISI",
    "Dual Flush 4.5/3", "Dual Flush 4./2", "Dual Flush 6/3",
    "Designer Basin", "Ceramic Waste Coupling", "Compact Basin",
    "Water Saving", "High Moisture Resistant", "80mm Slim Tank",
    "Noiseless Operation", "Soft Close", "Slim Seat Cover",
    "Leak Proof", "Easy Maintenance", "Easy Installaon", "Easy Service",
    "High-Grade Brass Body", "High-Grade Stainless-Steel Body",
    "Premium Glass Body", "Cascade Shower", "Rain Shower",
]


def _normalize_header(h: str) -> str:
    """Normalize header for matching."""
    return (h or "").strip().lower().replace(" ", "_").replace("-", "_")


def _first_col(col_map: Dict[str, int], *keys: str) -> Optional[int]:
    for k in keys:
        nk = _normalize_header(k)
        if nk in col_map:
            return col_map[nk]
    return None


def _find_header_row(ws, max_rows: int = 20) -> Tuple[int, Dict]:
    """
    Find the header row containing Category, Sub Category, SAP CODE.
    Returns (row_index, {normalized_name: column_index}).
    """
    for row_idx in range(1, max_rows + 1):
        row = [cell.value for cell in ws[row_idx]]
        normalized = [_normalize_header(str(v)) if v else "" for v in row]
        
        has_category = "category" in normalized
        has_subcategory = any(k in normalized for k in ("sub_category", "subcategory", "sub_categories", "sub_category_name"))
        # Check for required columns (more permissive for real-world sheets)
        if has_category and has_subcategory:
            col_map = {}
            for col_idx, header in enumerate(row):
                if header:
                    col_map[_normalize_header(str(header))] = col_idx
            return row_idx, col_map
    
    return -1, {}


def _parse_float(val: Any) -> Optional[float]:
    """Parse float from cell value."""
    if val is None:
        return None
    if isinstance(val, (int, float)):
        return float(val)
    try:
        # Remove currency symbols, commas
        cleaned = str(val).replace(",", "").replace("₹", "").strip()
        return float(cleaned)
    except (ValueError, TypeError):
        return None


def _extract_features(row_data: Dict[str, Any]) -> List[str]:
    """Extract active features from row data."""
    features = []
    for feat in FEATURE_COLUMNS:
        key = _normalize_header(feat)
        val = row_data.get(key)
        if val and str(val).strip().upper() in ("YES", "Y", "TRUE", "1"):
            features.append(feat)
    return features


def _extract_images(ws, asset_dir: Path) -> Dict[int, str]:
    """
    Extract images from worksheet and map to row index (0-based).
    Returns dict: {row_index: relative_asset_path}
    """
    image_map = {}
    if not hasattr(ws, "_images"):
        return image_map
        
    for img in ws._images:
        try:
            # Get anchor row
            anchor = getattr(img, "anchor", None)
            if anchor is None:
                continue
                
            # Handle both OneCellAnchor and TwoCellAnchor
            if hasattr(anchor, "_from"):
                row_idx = anchor._from.row
            elif hasattr(anchor, "row"): # Some anchor types might differ
                row_idx = anchor.row
            else:
                continue

            # Generate unique filename
            ext = "png"
            if hasattr(img, "format") and img.format:
                ext = img.format.lower()
            
            filename = f"img_{uuid.uuid4().hex[:8]}.{ext}"
            filepath = asset_dir / filename
            
            # Save image
            with open(filepath, "wb") as f:
                f.write(img._data())
            
            # Map to row (using relative path compatible with PDF composer)
            image_map[row_idx] = f"assets/{filename}"
            
        except Exception as e:
            # Log but continue if single image fails
            print(f"Warning: Failed to extract image: {e}")
            continue
            
    return image_map


def _download_image_to_assets(url: str, asset_dir: Path) -> Optional[str]:
    """
    Download a remote image to the assets directory and return `assets/<file>`.
    """
    if not url:
        return None
    u = str(url).strip()
    if not (u.startswith("http://") or u.startswith("https://")):
        return None
    try:
        parsed = urlparse(u)
        suffix = Path(parsed.path).suffix or ".png"
        out_name = f"img_{uuid.uuid4().hex[:8]}{suffix}"
        out_path = asset_dir / out_name
        timeout_s = float(os.environ.get("CATALOGUE_REMOTE_IMAGE_TIMEOUT_SEC", "4"))
        with urllib.request.urlopen(u, timeout=timeout_s) as resp:
            out_path.write_bytes(resp.read())
        return f"assets/{out_name}"
    except Exception:
        return None


def parse_excel_hierarchy(
    file_path: str,
    sheet_name: str = "Master",
    use_data_only: bool = True,
    asset_dir: Optional[str] = None,
    download_remote_images: bool = True,
) -> CatalogueHierarchy:
    """
    Parse Excel file and extract catalogue hierarchy.
    
    Args:
        file_path: Path to Excel file (.xlsx)
        sheet_name: Sheet name to parse (default: "Master")
        use_data_only: If True, read calculated values instead of formulas
    
    Returns:
        CatalogueHierarchy with categories, subcategories, and products
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Excel file not found: {file_path}")
    
    # Load workbook
    # Must use read_only=False to access images
    read_only_mode = True if asset_dir is None else False
    wb = openpyxl.load_workbook(str(path), read_only=read_only_mode, data_only=use_data_only)
    
    # Try requested sheet, fall back to first sheet
    if sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
    elif "Sample" in wb.sheetnames:
        ws = wb["Sample"]
    else:
        ws = wb.active
    
    # Find header row
    header_row_idx, col_map = _find_header_row(ws)
    if header_row_idx < 0:
        raise ValueError("Could not find header row with Category and Sub Category columns")
    
    # Extract headers for raw data
    headers = []
    for cell in ws[header_row_idx]:
        headers.append(str(cell.value) if cell.value else f"col_{len(headers)}")
    
    # Build hierarchy
    categories: Dict[str, Category] = {}
    subcategory_index: Dict[str, Dict[str, SubCategory]] = {}
    cat_idx = _first_col(col_map, "category")
    subcat_idx = _first_col(col_map, "sub_category", "subcategory", "sub_categories", "sub_category_name")
    if cat_idx is None or subcat_idx is None:
        wb.close()
        raise ValueError("Could not locate Category/Sub Category columns in header row")

    # Extract images if asset_dir is provided
    row_images = {}
    assets_path: Optional[Path] = None
    if asset_dir:
        assets_path = Path(asset_dir)
        assets_path.mkdir(parents=True, exist_ok=True)
        row_images = _extract_images(ws, assets_path)
    image_url_cache: Dict[str, Optional[str]] = {}
    pending_remote_images: List[Tuple[ProductData, str]] = []

    total_products = 0
    
    # Iterate data rows
    # Note: openpyxl rows are 1-based, but image anchors are 0-based
    # We start iterating from the row AFTER header
    current_row_idx = header_row_idx  # 0-based index of the first data row (header_row_idx is 1-based)
    
    for row in ws.iter_rows(min_row=header_row_idx + 1, values_only=True):
        # Calc 0-based index for this row
        row_0_based = current_row_idx
        current_row_idx += 1
        
        # Get category and subcategory
        cat_name = str(row[cat_idx]).strip() if row[cat_idx] else None
        subcat_name = str(row[subcat_idx]).strip() if row[subcat_idx] else None
        
        if not cat_name or not subcat_name:
            continue
        
        # Build row data dict
        row_data = {}
        for i, val in enumerate(row):
            if i < len(headers):
                key = _normalize_header(headers[i])
                row_data[key] = val
        
        # Get product code (SAP preferred) - skip if missing
        sap_code = (
            row_data.get("sap_code")
            or row_data.get("final_code")
            or row_data.get("master_code")
            or row_data.get("code")
        )
        if not sap_code:
            continue

        # Resolve image source (embedded first, then URL/file columns)
        raw_image_val = (
            row_data.get("final_image_high_res_link")
            or row_data.get("image_in_catalogue")
            or row_data.get("catalogue_location")
            or row_data.get("image")
        )
        image_link = row_images.get(row_0_based)
        if not image_link and raw_image_val:
            raw_image_str = str(raw_image_val).strip()
            if raw_image_str:
                if assets_path and (raw_image_str.startswith("http://") or raw_image_str.startswith("https://")):
                    if download_remote_images:
                        if raw_image_str in image_url_cache:
                            image_link = image_url_cache[raw_image_str] or raw_image_str
                        else:
                            image_link = None
                    else:
                        image_link = raw_image_str
                else:
                    image_link = raw_image_str
        
        # Extract product data
        product = ProductData(
            sap_code=str(sap_code),
            product_type=(
                str(row_data.get("product_type", ""))
                or str(row_data.get("product", ""))
                or str(row_data.get("name", ""))
            ),
            description=str(row_data.get("description", "")) or "",
            range_name=str(row_data.get("range", "")) if row_data.get("range") else None,
            mrp_roi=_parse_float(row_data.get("mrp_roi")),
            mrp_south=_parse_float(row_data.get("mrp_south")),
            dimensions=str(row_data.get("dimensions", "")) if row_data.get("dimensions") else None,
            length=_parse_float(row_data.get("length")),
            width=_parse_float(row_data.get("width")),
            height=_parse_float(row_data.get("height")),
            image_link=image_link,
            technical_drawing=str(row_data.get("technical_drawing_link", "")) if row_data.get("technical_drawing_link") else None,
            features=_extract_features(row_data),
            raw_data=row_data,
        )
        
        # Add to hierarchy
        if cat_name not in categories:
            categories[cat_name] = Category(name=cat_name)
            subcategory_index[cat_name] = {}
        
        cat = categories[cat_name]
        
        # Find or create subcategory (indexed for speed on large sheets)
        subcat = subcategory_index.get(cat_name, {}).get(subcat_name)
        if subcat is None:
            subcat = SubCategory(name=subcat_name)
            cat.subcategories.append(subcat)
            subcategory_index.setdefault(cat_name, {})[subcat_name] = subcat
        
        subcat.products.append(product)
        if (
            assets_path
            and download_remote_images
            and not row_images.get(row_0_based)
            and raw_image_val
        ):
            raw_image_str = str(raw_image_val).strip()
            if raw_image_str.startswith("http://") or raw_image_str.startswith("https://"):
                pending_remote_images.append((product, raw_image_str))
        total_products += 1

    if assets_path and download_remote_images and pending_remote_images:
        max_workers = max(1, min(16, int(os.environ.get("CATALOGUE_REMOTE_IMAGE_MAX_WORKERS", "6"))))
        unique_urls = [u for u in {url for _, url in pending_remote_images} if u not in image_url_cache]

        if unique_urls:
            with ThreadPoolExecutor(max_workers=max_workers) as pool:
                future_map = {
                    pool.submit(_download_image_to_assets, url, assets_path): url
                    for url in unique_urls
                }
                for future in as_completed(future_map):
                    url = future_map[future]
                    try:
                        image_url_cache[url] = future.result()
                    except Exception:
                        image_url_cache[url] = None

        for product, url in pending_remote_images:
            product.image_link = image_url_cache.get(url) or url

    wb.close()
    
    return CatalogueHierarchy(
        categories=list(categories.values()),
        source_file=str(path.name),
        total_products=total_products,
    )


def get_hierarchy_summary(hierarchy: CatalogueHierarchy) -> Dict[str, Any]:
    """Get a summary of the hierarchy for API response."""
    summary = {
        "source_file": hierarchy.source_file,
        "total_categories": hierarchy.category_count,
        "total_subcategories": sum(c.subcategory_count for c in hierarchy.categories),
        "total_products": hierarchy.total_products,
        "categories": []
    }
    
    for cat in hierarchy.categories:
        cat_info = {
            "name": cat.name,
            "subcategories": [
                {"name": sc.name, "product_count": sc.product_count}
                for sc in cat.subcategories
            ]
        }
        summary["categories"].append(cat_info)
    
    return summary
