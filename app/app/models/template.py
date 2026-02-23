# app/app/models/template.py
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                       CORE DATA MODELS (Pydantic)                            ║
╠══════════════════════════════════════════════════════════════════════════════╣
║ Defines the three-level data structure used throughout the application:       ║
║                                                                               ║
║   Template                                                                    ║
║   └── PageModel[]                                                            ║
║       └── ItemModel[]                                                        ║
║                                                                               ║
║ These models are used for:                                                    ║
║   - JSON serialization between frontend ↔ backend                            ║
║   - Validation of incoming API requests                                      ║
║   - Storage in template.json files on disk                                   ║
║   - Input to the PDF composer (compose_pdf)                                  ║
║   - Output from the PDF parser (parse_to_template)                           ║
║                                                                               ║
║ COORDINATE SYSTEM:                                                            ║
║   All geometry (x, y, w, h) is in PDF points (72 points = 1 inch).          ║
║   Origin (0, 0) is the top-left corner of the page.                          ║
║   Y increases downward (standard PDF coordinates).                           ║
║                                                                               ║
║ OWNER: pranz.m(pranjalMedhi)                                                  ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

from typing import List, Optional, Literal
from pydantic import BaseModel, Field


class ItemModel(BaseModel):
    """
    A single visual element on a page (text block, image, or icon).

    Each item has a unique ID, a type, and geometry (position + size).
    Text items have content, font, and color properties.
    Image items have an assetId pointing to a file in the assets/ directory.
    """
    # Unique identifier for this item within the page.
    # For built-in templates, IDs match Excel column names (e.g., "SAP CODE")
    # so that field mapping works automatically.
    id: str

    # Item type determines how it's rendered:
    #   "text"  → drawn as styled text in the PDF composer
    #   "image" → drawn as an image loaded from assetId path
    #   "icon"  → (reserved for future use)
    type: Literal["text", "image", "icon"] = "text"

    # ── Page-space geometry (all values in PDF points) ──
    x: float    # Horizontal position from the left edge of the page
    y: float    # Vertical position from the top edge of the page
    w: float    # Width of the item's bounding box
    h: float    # Height of the item's bounding box

    # Rotation angle in degrees (clockwise). Used for rotated text/images.
    rotation: Optional[float] = 0.0

    # Z-order layer: items with higher layer values are drawn on top.
    # Images typically have layer=0, text has layer=1 (drawn after images).
    layer: Optional[int] = 0

    # ── Text-only properties ──
    content: Optional[str] = None          # The actual text string to display
    fontFamily: Optional[str] = None       # Font name (e.g., "Helvetica-Bold")
    fontSize: Optional[float] = None       # Font size in points
    color: Optional[str] = "#111111"       # Text color as hex (e.g., "#RRGGBB")

    # Background color for the item's bounding box.
    # Used for decorative elements like the "bg_accent" strip in the modern template.
    bg: Optional[str] = None

    # ── Image/icon-only properties ──
    # Relative path to the image file within the document's directory.
    # Example: "assets/image.png" or "bg/page_0.png"
    assetId: Optional[str] = None


class PageModel(BaseModel):
    """
    A single page in the template, containing positioned items.

    Each page has its own dimensions (width × height in PDF points)
    and an optional background image rendered behind all items.
    """
    pageIndex: int                          # 0-based page number within the template
    width: float                            # Page width in PDF points (e.g., 595 for A4)
    height: float                           # Page height in PDF points (e.g., 842 for A4)
    bg: Optional[str] = None                # Relative path to background PNG (e.g., "bg/page_0.png")
    items: List[ItemModel] = Field(default_factory=list)  # All visual elements on this page


class Template(BaseModel):
    """
    The top-level document model containing all pages.

    This is the primary data structure exchanged between frontend and backend.
    It represents the complete state of the document being edited.
    """
    docId: str                  # Unique document identifier (UUID or built-in name like "starter")
    pages: List[PageModel]      # Ordered list of pages in the document
