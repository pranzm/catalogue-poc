from typing import List, Optional, Literal
from pydantic import BaseModel, Field


class ItemModel(BaseModel):
    id: str
    type: Literal["text", "image", "icon"] = "text"

    # page-space geometry (PDF points)
    x: float
    y: float
    w: float
    h: float

    rotation: Optional[float] = 0.0
    layer: Optional[int] = 0

    # text-only
    content: Optional[str] = None
    fontFamily: Optional[str] = None
    fontSize: Optional[float] = None
    color: Optional[str] = "#111111"  # hex like #RRGGBB

    # image/icon-only
    assetId: Optional[str] = None


class PageModel(BaseModel):
    pageIndex: int
    width: float
    height: float
    bg: Optional[str] = None                    # relative path to a pre-rendered PNG background
    items: List[ItemModel] = Field(default_factory=list)


class Template(BaseModel):
    docId: str
    pages: List[PageModel]
