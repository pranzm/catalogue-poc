# app/app/services/page_templates.py
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                      PAGE TEMPLATE GENERATOR SERVICE                          ║
╠══════════════════════════════════════════════════════════════════════════════╣
║ Generates multi-page catalogue layouts from parsed product hierarchy.        ║
║                                                                               ║
║ PAGE TYPES GENERATED:                                                        ║
║   1. Landing Page (Category Index)                                           ║
║      - Grid of all categories with product counts                           ║
║      - 2-column card layout                                                  ║
║                                                                               ║
║   2. Listing Pages (Product Grid)                                            ║
║      - Products grouped by subcategory                                       ║
║      - 2x3 grid layout (6 products per page)                                ║
║      - Breadcrumb navigation                                                 ║
║                                                                               ║
║   3. Detail Pages (Product Info)                                             ║
║      - Full product specifications                                           ║
║      - Large image + info panel layout                                       ║
║      - Feature grid at bottom                                                ║
║                                                                               ║
║ COORDINATE SYSTEM:                                                           ║
║   - Origin (0,0) at top-left                                                 ║
║   - Units in PDF points (72 pts = 1 inch)                                   ║
║   - A4 page: 595 × 842 pts                                                   ║
║                                                                               ║
║ OWNER: pranz.m(pranjalMedhi)                                                  ║
║ OUTPUT: Template model with PageModel[] containing ItemModel[]              ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
import uuid

from app.models.template import Template, PageModel, ItemModel
from app.services.category_parser import (
    CatalogueHierarchy, Category, SubCategory, ProductData
)


# ============================================================================
# Configuration Constants
# ============================================================================

# Page dimensions (in PDF points, 72 pts = 1 inch)
PAGE_WIDTH = 595.0   # A4 width
PAGE_HEIGHT = 842.0  # A4 height

# Margins
MARGIN_TOP = 60.0
MARGIN_BOTTOM = 40.0
MARGIN_LEFT = 40.0
MARGIN_RIGHT = 40.0

CONTENT_WIDTH = PAGE_WIDTH - MARGIN_LEFT - MARGIN_RIGHT

# Typography
FONT_HEADING = "Helvetica-Bold"
FONT_SUBHEADING = "Helvetica-Bold"
FONT_BODY = "Helvetica"
FONT_PRICE = "Helvetica-Bold"

COLOR_PRIMARY = "#1a1a2e"
COLOR_SECONDARY = "#16213e"
COLOR_ACCENT = "#0f3460"
COLOR_TEXT = "#333333"
COLOR_MUTED = "#666666"
COLOR_PRICE = "#e94560"


# ============================================================================
# Helper Functions
# ============================================================================

def _uid() -> str:
    """Generate unique item ID."""
    return f"item_{uuid.uuid4().hex[:8]}"


def _create_text_item(
    x: float, y: float, w: float, h: float,
    content: str,
    font: str = FONT_BODY,
    size: float = 12.0,
    color: str = COLOR_TEXT,
    item_id: Optional[str] = None,
) -> ItemModel:
    """Create a text item."""
    return ItemModel(
        id=item_id or _uid(),
        type="text",
        x=x, y=y, w=w, h=h,
        content=content,
        fontFamily=font,
        fontSize=size,
        color=color,
    )


def _create_image_item(
    x: float, y: float, w: float, h: float,
    asset_id: Optional[str] = None,
    item_id: Optional[str] = None,
) -> ItemModel:
    """Create an image placeholder item."""
    return ItemModel(
        id=item_id or _uid(),
        type="image",
        x=x, y=y, w=w, h=h,
        assetId=asset_id,
    )


# ============================================================================
# Landing Page Generator
# ============================================================================

def generate_landing_page(
    categories: List[Category],
    title: str = "Product Catalogue",
) -> PageModel:
    """
    Generate a category landing page with all categories and their subcategories.
    
    Layout:
    - Title header
    - Grid of category cards (2 columns)
    - Each card shows: Category name, subcategory list, product counts
    """
    items: List[ItemModel] = []
    y_cursor = MARGIN_TOP
    
    # Page title
    items.append(_create_text_item(
        x=MARGIN_LEFT, y=y_cursor,
        w=CONTENT_WIDTH, h=50,
        content=title,
        font=FONT_HEADING,
        size=32,
        color=COLOR_PRIMARY,
        item_id="landing_title",
    ))
    y_cursor += 50

    # Page type heading
    items.append(_create_text_item(
        x=MARGIN_LEFT, y=y_cursor,
        w=CONTENT_WIDTH, h=30,
        content="Category Index",
        font=FONT_SUBHEADING,
        size=18,
        color=COLOR_ACCENT,
        item_id="landing_subtitle",
    ))
    y_cursor += 25

    # Description
    items.append(_create_text_item(
        x=MARGIN_LEFT, y=y_cursor,
        w=CONTENT_WIDTH, h=20,
        content="Browse our complete collection by category below.",
        font=FONT_BODY,
        size=12,
        color=COLOR_MUTED,
        item_id="landing_desc",
    ))
    y_cursor += 30
    y_cursor += 40
    
    # Category cards (2-column grid)
    card_width = (CONTENT_WIDTH - 20) / 2  # 20px gap
    card_height = 120.0
    col = 0
    row_y = y_cursor
    
    for cat_idx, category in enumerate(categories):
        x = MARGIN_LEFT + col * (card_width + 20)
        y = row_y
        
        # Category name
        items.append(_create_text_item(
            x=x + 10, y=y + 10,
            w=card_width - 20, h=30,
            content=category.name,
            font=FONT_SUBHEADING,
            size=18,
            color=COLOR_PRIMARY,
            item_id=f"cat_{cat_idx}_name",
        ))
        
        # Subcategory list
        subcat_text = " • ".join([sc.name for sc in category.subcategories[:4]])
        if len(category.subcategories) > 4:
            subcat_text += f" +{len(category.subcategories) - 4} more"
        
        items.append(_create_text_item(
            x=x + 10, y=y + 45,
            w=card_width - 20, h=40,
            content=subcat_text,
            font=FONT_BODY,
            size=11,
            color=COLOR_MUTED,
            item_id=f"cat_{cat_idx}_subcats",
        ))
        
        # Product count
        items.append(_create_text_item(
            x=x + 10, y=y + 90,
            w=card_width - 20, h=20,
            content=f"{category.total_products} Products",
            font=FONT_BODY,
            size=12,
            color=COLOR_ACCENT,
            item_id=f"cat_{cat_idx}_count",
        ))
        
        col += 1
        if col >= 2:
            col = 0
            row_y += card_height + 20
    
    return PageModel(
        pageIndex=0,
        width=PAGE_WIDTH,
        height=max(PAGE_HEIGHT, row_y + card_height + MARGIN_BOTTOM),
        items=items,
    )


# ============================================================================
# Listing Page Generator
# ============================================================================

def generate_listing_page(
    category: Category,
    subcategory: SubCategory,
    page_index: int = 0,
    products_per_page: int = 6,
) -> List[PageModel]:
    """
    Generate listing page(s) for a subcategory's products.
    
    Layout:
    - Breadcrumb header (Category > Subcategory)
    - Product grid (2x3 per page)
    - Each product card: Image, Name, SAP Code, MRP
    
    Returns multiple pages if products exceed products_per_page.
    """
    pages: List[PageModel] = []
    products = subcategory.products
    
    # Grid layout
    cols = 2
    rows_per_page = products_per_page // cols
    card_width = (CONTENT_WIDTH - 20) / cols
    card_height = 200.0
    
    for page_num, chunk_start in enumerate(range(0, len(products), products_per_page)):
        chunk = products[chunk_start:chunk_start + products_per_page]
        items: List[ItemModel] = []
        y_cursor = MARGIN_TOP
        
        # Breadcrumb header
        breadcrumb = f"{category.name} › {subcategory.name}"
        items.append(_create_text_item(
            x=MARGIN_LEFT, y=y_cursor,
            w=CONTENT_WIDTH, h=25,
            content=breadcrumb,
            font=FONT_BODY,
            size=11,
            color=COLOR_MUTED,
            item_id=f"listing_breadcrumb_{page_num}",
        ))
        y_cursor += 30
        
        # Subcategory title
        items.append(_create_text_item(
            x=MARGIN_LEFT, y=y_cursor,
            w=CONTENT_WIDTH, h=35,
            content=subcategory.name,
            font=FONT_HEADING,
            size=24,
            color=COLOR_PRIMARY,
            item_id=f"listing_title_{page_num}",
        ))
        y_cursor += 40

        # Sub Category Page heading
        items.append(_create_text_item(
            x=MARGIN_LEFT, y=y_cursor,
            w=CONTENT_WIDTH, h=25,
            content=f"Product Listing: {subcategory.name}",
            font=FONT_SUBHEADING,
            size=14,
            color=COLOR_ACCENT,
            item_id=f"listing_subtitle_{page_num}",
        ))
        y_cursor += 40
        
        # Product cards
        for idx, product in enumerate(chunk):
            row = idx // cols
            col = idx % cols
            
            x = MARGIN_LEFT + col * (card_width + 20)
            y = y_cursor + row * (card_height + 20)
            
            # Product image placeholder
            img_size = min(card_width - 20, 120)
            items.append(_create_image_item(
                x=x + 10, y=y + 10,
                w=img_size, h=img_size,
                asset_id=product.image_link,
                item_id=f"prod_{chunk_start + idx}_img",
            ))
            
            # Product name
            items.append(_create_text_item(
                x=x + 10, y=y + img_size + 15,
                w=card_width - 20, h=25,
                content=product.product_type or product.description[:40],
                font=FONT_SUBHEADING,
                size=12,
                color=COLOR_TEXT,
                item_id=f"prod_{chunk_start + idx}_name",
            ))
            
            # SAP Code
            items.append(_create_text_item(
                x=x + 10, y=y + img_size + 40,
                w=card_width - 20, h=18,
                content=f"Code: {product.sap_code}",
                font=FONT_BODY,
                size=10,
                color=COLOR_MUTED,
                item_id=f"prod_{chunk_start + idx}_code",
            ))
            
            # MRP
            price = product.mrp_roi or product.mrp_south
            if price:
                items.append(_create_text_item(
                    x=x + 10, y=y + img_size + 58,
                    w=card_width - 20, h=22,
                    content=f"₹{price:,.0f}",
                    font=FONT_PRICE,
                    size=14,
                    color=COLOR_PRICE,
                    item_id=f"prod_{chunk_start + idx}_price",
                ))
        
        # Calculate page height
        total_rows = (len(chunk) + cols - 1) // cols
        page_height = y_cursor + total_rows * (card_height + 20) + MARGIN_BOTTOM
        
        pages.append(PageModel(
            pageIndex=page_index + page_num,
            width=PAGE_WIDTH,
            height=max(PAGE_HEIGHT, page_height),
            items=items,
        ))
    
    return pages


# ============================================================================
# Product Detail Page Generator
# ============================================================================

def generate_detail_page(
    product: ProductData,
    category_name: str,
    subcategory_name: str,
    page_index: int = 0,
) -> PageModel:
    """
    Generate a full product detail page.
    
    Layout:
    - Breadcrumb
    - Large product image (left half)
    - Product info (right half): Name, Code, Description, Dimensions
    - Features grid (bottom)
    - MRP pricing
    """
    items: List[ItemModel] = []
    y_cursor = MARGIN_TOP
    
    # Breadcrumb
    breadcrumb = f"{category_name} › {subcategory_name} › {product.sap_code}"
    items.append(_create_text_item(
        x=MARGIN_LEFT, y=y_cursor,
        w=CONTENT_WIDTH, h=20,
        content=breadcrumb,
        font=FONT_BODY,
        size=10,
        color=COLOR_MUTED,
        item_id="detail_breadcrumb",
    ))
    y_cursor += 30
    
    # "Product Landing Page" heading
    items.append(_create_text_item(
        x=MARGIN_LEFT, y=y_cursor,
        w=CONTENT_WIDTH, h=30,
        content="Product Details", 
        font=FONT_HEADING,
        size=24,
        color=COLOR_PRIMARY,
        item_id="detail_page_title",
    ))
    y_cursor += 40
    
    # Two-column layout
    left_width = (CONTENT_WIDTH - 30) * 0.5
    right_width = (CONTENT_WIDTH - 30) * 0.5
    right_x = MARGIN_LEFT + left_width + 30
    
    # Large product image
    img_height = 280
    items.append(_create_image_item(
        x=MARGIN_LEFT, y=y_cursor,
        w=left_width, h=img_height,
        asset_id=product.image_link,
        item_id="detail_image",
    ))
    
    # Product name
    info_y = y_cursor
    items.append(_create_text_item(
        x=right_x, y=info_y,
        w=right_width, h=40,
        content=product.product_type or product.description[:50],
        font=FONT_HEADING,
        size=20,
        color=COLOR_PRIMARY,
        item_id="detail_name",
    ))
    info_y += 50
    
    # Range
    if product.range_name:
        items.append(_create_text_item(
            x=right_x, y=info_y,
            w=right_width, h=20,
            content=f"Range: {product.range_name}",
            font=FONT_BODY,
            size=12,
            color=COLOR_SECONDARY,
            item_id="detail_range",
        ))
        info_y += 25
    
    # SAP Code
    items.append(_create_text_item(
        x=right_x, y=info_y,
        w=right_width, h=20,
        content=f"SAP Code: {product.sap_code}",
        font=FONT_BODY,
        size=11,
        color=COLOR_TEXT,
        item_id="detail_sap_code",
    ))
    info_y += 25
    
    # Description
    if product.description:
        items.append(_create_text_item(
            x=right_x, y=info_y,
            w=right_width, h=50,
            content=product.description,
            font=FONT_BODY,
            size=11,
            color=COLOR_TEXT,
            item_id="detail_description",
        ))
        info_y += 55
    
    # Dimensions
    if product.dimensions or (product.length and product.width and product.height):
        dim_text = product.dimensions or f"{product.length} × {product.width} × {product.height} mm"
        items.append(_create_text_item(
            x=right_x, y=info_y,
            w=right_width, h=20,
            content=f"Dimensions: {dim_text}",
            font=FONT_BODY,
            size=11,
            color=COLOR_TEXT,
            item_id="detail_dimensions",
        ))
        info_y += 30
    
    # MRP
    price = product.mrp_roi or product.mrp_south
    if price:
        items.append(_create_text_item(
            x=right_x, y=info_y,
            w=right_width, h=35,
            content=f"MRP ₹{price:,.0f}",
            font=FONT_PRICE,
            size=24,
            color=COLOR_PRICE,
            item_id="detail_price",
        ))
        info_y += 45
    
    # Move cursor below image/info section
    y_cursor += img_height + 30
    
    # Features section
    if product.features:
        items.append(_create_text_item(
            x=MARGIN_LEFT, y=y_cursor,
            w=CONTENT_WIDTH, h=25,
            content="Features",
            font=FONT_SUBHEADING,
            size=14,
            color=COLOR_PRIMARY,
            item_id="detail_features_title",
        ))
        y_cursor += 30
        
        # Feature grid (3 columns)
        feat_cols = 3
        feat_width = (CONTENT_WIDTH - 20) / feat_cols
        feat_height = 25
        
        for i, feature in enumerate(product.features[:12]):  # Max 12 features
            row = i // feat_cols
            col = i % feat_cols
            
            items.append(_create_text_item(
                x=MARGIN_LEFT + col * feat_width, y=y_cursor + row * feat_height,
                w=feat_width - 10, h=feat_height - 5,
                content=f"✓ {feature}",
                font=FONT_BODY,
                size=10,
                color=COLOR_TEXT,
                item_id=f"detail_feat_{i}",
            ))
        
        feat_rows = (min(len(product.features), 12) + feat_cols - 1) // feat_cols
        y_cursor += feat_rows * feat_height + 20
    
    return PageModel(
        pageIndex=page_index,
        width=PAGE_WIDTH,
        height=max(PAGE_HEIGHT, y_cursor + MARGIN_BOTTOM),
        items=items,
    )


# ============================================================================
# Full Catalogue Generator
# ============================================================================

def generate_catalogue_template(
    hierarchy: CatalogueHierarchy,
    include_landing: bool = True,
    include_listing: bool = True,
    include_details: bool = True,
    products_per_listing_page: int = 6,
) -> Template:
    """
    Generate a complete catalogue template from hierarchy.
    
    Pages order:
    1. Landing page (if include_landing)
    2. For each category:
       - Listing pages for each subcategory (if include_listing)
       - Detail pages for each product (if include_details)
    
    Returns a Template ready for PDF composition.
    """
    pages: List[PageModel] = []
    page_idx = 0
    
    # Landing page
    if include_landing and hierarchy.categories:
        landing = generate_landing_page(hierarchy.categories)
        landing.pageIndex = page_idx
        pages.append(landing)
        page_idx += 1
    
    # Category and product pages
    for category in hierarchy.categories:
        for subcategory in category.subcategories:
            # Listing pages
            if include_listing:
                listing_pages = generate_listing_page(
                    category=category,
                    subcategory=subcategory,
                    page_index=page_idx,
                    products_per_page=products_per_listing_page,
                )
                for lp in listing_pages:
                    lp.pageIndex = page_idx
                    pages.append(lp)
                    page_idx += 1
            
            # Detail pages
            if include_details:
                for product in subcategory.products:
                    detail = generate_detail_page(
                        product=product,
                        category_name=category.name,
                        subcategory_name=subcategory.name,
                        page_index=page_idx,
                    )
                    pages.append(detail)
                    page_idx += 1
    
    return Template(
        docId=f"catalogue_{hierarchy.source_file or 'generated'}",
        pages=pages,
    )
