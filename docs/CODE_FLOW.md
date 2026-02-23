# Catalogue Studio - Code Flow Documentation

> **OWNER**: pranz.m(pranjalMedhi)

> A comprehensive guide to understanding how the application works, from code structure to data flow.

---

## Table of Contents

1. [System Overview](#system-overview)
2. [Flow 1: PDF Upload → Parse → Edit → Export](#flow-1-pdf-pipeline)
3. [Flow 2: Excel → Catalogue Generation](#flow-2-excel-catalogue-generation)
4. [Flow 3: Authentication](#flow-3-authentication)
5. [Frontend Component Lifecycle](#frontend-component-lifecycle)
6. [API Endpoint Reference](#api-endpoint-reference)

---

## System Overview

The application follows a **three-tier architecture** with clear separation between presentation (React), API (FastAPI), and data storage (SQLite + File System).

```mermaid
flowchart TB
    subgraph Frontend["Frontend (React + Vite)"]
        Login[LoginPage.tsx] --> App[App.tsx]
        WS[WelcomeScreen.tsx] --> App
        App --> Canvas[PageCanvas.tsx]
        App --> Strip[PageStrip.tsx]
        App --> Inspector[Inspector.tsx]
        App --> CatGen[CatalogueGenerator.tsx]
        App --> DSelector[DatasetSelector.tsx]
        App --> DManager[DatasetManager.tsx]
        App --> HelpMod[HelpModal.tsx]
        App --> ChgPwd[ChangePasswordModal.tsx]
        App --> Store[(Zustand Store)]
    end
    
    subgraph API["Backend API (FastAPI)"]
        Auth["/api/auth"]
        Upload["/api/upload"]
        Parse["/api/parse"]
        Export["/api/export"]
        Dataset["/api/dataset"]
        Catalogue["/api/catalogue"]
    end
    
    subgraph Services["Business Logic Layer"]
        Parser[parser.py]
        Composer[composer.py]
        CatParser[category_parser.py]
        PageGen[page_templates.py]
        DB[db.py]
        Storage[storage.py]
    end
    
    subgraph Data["Data Layer"]
        SQLite[(SQLite DB)]
        FS[(File System)]
    end
    
    Frontend --> API
    API --> Services
    Services --> Data
```

### Key Entry Points

| Entry Point | File | Description |
|-------------|------|-------------|
| Frontend Start | `web/src/main.tsx` | Mounts React app to DOM |
| Backend Start | `app/app/main.py` | Initializes FastAPI, registers routers |
| PDF Upload | `app/app/routers/upload.py` | Receives PDF, allocates docId |
| Catalogue Gen | `app/app/routers/datasets.py` | Handles `/api/catalogue/*` endpoints |
| Authentication | `app/app/routers/auth.py` | Login, verify, change password |

---

## Flow 1: PDF Pipeline

### Upload → Parse → Edit → Export

This is the primary flow for editing existing PDF catalogues.

```mermaid
sequenceDiagram
    autonumber
    participant User
    participant App as App.tsx
    participant API as FastAPI
    participant Parser as parser.py
    participant Composer as composer.py
    participant FS as File System
    
    Note over User,FS: PHASE 1: UPLOAD
    User->>App: Select PDF file
    App->>API: POST /api/upload (multipart)
    API->>FS: Save PDF to /data/{docId}/{docId}.pdf
    API-->>App: { docId: "abc123" }
    
    Note over User,FS: PHASE 2: PARSE
    App->>API: POST /api/parse/{docId}
    API->>Parser: parse_to_template(docId)
    Parser->>Parser: Open PDF with pdfplumber + pypdfium2
    loop For each page
        Parser->>FS: Render background PNG (bg/page_N.png)
        Parser->>Parser: Extract text spans → ItemModel[]
        Parser->>FS: Extract images → assets/*.png
    end
    Parser->>FS: Save template.json
    API-->>App: { docId, pages: [...] }
    App->>App: setPages(pages) via Zustand
    
    Note over User,FS: PHASE 3: EDIT
    User->>App: Drag/resize/edit items on canvas
    App->>App: updateItem() in Zustand store
    
    Note over User,FS: PHASE 4: EXPORT
    User->>App: Click Export button
    App->>API: POST /api/export/{docId} { tpl: {...} }
    API->>Composer: compose_pdf(tpl, doc_dir)
    Composer->>Composer: Create new PDF with reportlab
    loop For each page
        Composer->>FS: Load background image
        Composer->>Composer: Draw images (layer 0)
        Composer->>Composer: Draw text with font fallback
    end
    Composer-->>API: PDF bytes
    API-->>User: Download catalogue.pdf
```

### Code Walkthrough

#### Step 1: Upload (`routers/upload.py`)

```python
# User uploads PDF file
# → Generates unique docId (UUID)
# → Creates directory: app/data/{docId}/
# → Saves file as app/data/{docId}/{docId}.pdf
# → Returns { "docId": "..." }
```

#### Step 2: Parse (`services/parser.py`)

```python
def parse_to_template(doc_id: str) -> Template:
    """
    STEP 1: Open PDF with pdfplumber + pypdfium2
    STEP 2: For each page:
        a) Render full page image with pypdfium2
           - Extract text/image boxes with pdfplumber
           - White-out extracted regions to build clean editable background
           - Save PNG at configured DPI (default 150)
        
        b) _extract_items_for_page()
           - Crop image regions → save as assets/*.png → create ItemModel
           - Find text words/spans → create ItemModel with font, size, color, position
    
    STEP 3: Assemble Template model with all pages
    STEP 4: Save to template.json and SQLite
    """
```

#### Step 3: Compose/Export (`services/composer.py`)

```python
def compose_pdf(tpl: Template, doc_dir: str) -> bytes:
    """
    STEP 1: Create new blank PDF document
    STEP 2: For each page in template:
        a) Insert background image (full page)
        b) Sort items by layer (images first, then text)
        c) Draw images at their positions with rotation
        d) Two-pass text rendering:
           - Pass A: Knockout (white rectangles behind text if needed)
           - Pass B: Draw text using core fonts or Unicode TTF fallback
    STEP 3: Save to bytes and return
    """
```

---

## Flow 2: Excel Catalogue Generation

### Excel Upload → Hierarchy → Multi-page Template

This flow generates complete catalogues from raw Excel data.

```mermaid
sequenceDiagram
    autonumber
    participant User
    participant CatGen as CatalogueGenerator.tsx
    participant API as FastAPI
    participant CatParser as category_parser.py
    participant PageGen as page_templates.py
    participant App as App.tsx
    
    Note over User,App: PHASE 1: PREVIEW HIERARCHY
    User->>CatGen: Select Excel file
    CatGen->>API: POST /api/catalogue/hierarchy (multipart)
    API->>CatParser: parse_excel_hierarchy(file_path)
    CatParser->>CatParser: Find header row with "Category", "Sub Category"
    CatParser->>CatParser: Build Category → SubCategory → Product tree
    CatParser->>CatParser: Extract embedded images from Excel
    API-->>CatGen: { hierarchy: {...}, tempId: "..." }
    CatGen->>CatGen: Display category tree preview
    
    Note over User,App: PHASE 2: GENERATE TEMPLATE
    User->>CatGen: Click "Generate Catalogue"
    CatGen->>API: POST /api/catalogue/template + options
    API->>PageGen: generate_catalogue_template(hierarchy)
    
    rect rgb(240, 248, 255)
        Note over PageGen: Generate Landing Page
        PageGen->>PageGen: generate_landing_page(categories)
        Note right of PageGen: - Title header<br>- 2-column category cards<br>- Product counts
    end
    
    rect rgb(255, 248, 240)
        Note over PageGen: Generate Listing Pages
        loop For each category/subcategory
            PageGen->>PageGen: generate_listing_page(cat, subcat)
            Note right of PageGen: - Breadcrumb<br>- 2x3 product grid<br>- Image + Name + Price
        end
    end
    
    rect rgb(240, 255, 240)
        Note over PageGen: Generate Detail Pages
        loop For each product
            PageGen->>PageGen: generate_detail_page(product)
            Note right of PageGen: - Large image<br>- Full specs<br>- Feature grid
        end
    end
    
    API-->>CatGen: { docId, pages: [...template...] }
    CatGen->>App: setPages(pages)
    CatGen->>CatGen: Close modal
    
    Note over User,App: User can now edit and export
```

### Code Walkthrough

#### Step 1: Parse Excel Hierarchy (`category_parser.py`)

```python
def parse_excel_hierarchy(file_path, sheet_name="Master"):
    """
    STEP 1: Open Excel with openpyxl (read_only=False to access images)
    
    STEP 2: _find_header_row()
        - Scan first 20 rows for "Category" + "Sub Category" columns
        - Build column index map: {"category": 0, "sub_category": 1, ...}
    
    STEP 3: _extract_images()
        - Loop through worksheet._images
        - Get anchor row for each image
        - Save image bytes to assets directory
        - Return map: {row_index: "assets/img_xxx.png"}
    
    STEP 4: Iterate data rows
        - Extract Category, Sub Category, SAP Code, MRP, etc.
        - Link embedded images by row index
        - Build ProductData models
        - Organize into Category → SubCategory → Product hierarchy
    
    STEP 5: Return CatalogueHierarchy model
    """
```

#### Step 2: Generate Templates (`page_templates.py`)

```python
def generate_catalogue_template(hierarchy):
    """
    PAGE 1: Landing Page
        - generate_landing_page(categories)
        - Shows category index with product counts
    
    FOR EACH Category:
        FOR EACH SubCategory:
            - generate_listing_page(cat, subcat)
            - 2×3 product grid per page
            - Paginates if > 6 products
            
            FOR EACH Product:
                - generate_detail_page(product)
                - Full product info with image and specs
    
    RETURNS: Template with all pages
    """
```

### Layout Constants

| Constant | Value | Description |
|----------|-------|-------------|
| `PAGE_WIDTH` | 595 pts | A4 width (72 pts = 1 inch) |
| `PAGE_HEIGHT` | 842 pts | A4 height |
| `MARGIN_TOP` | 60 pts | Top page margin |
| `MARGIN_LEFT` | 40 pts | Left page margin |
| `FONT_HEADING` | Helvetica-Bold | Primary heading font |
| `COLOR_PRIMARY` | #1a1a2e | Dark blue for titles |
| `COLOR_PRICE` | #e94560 | Red accent for prices |

---

## Flow 3: Authentication

### Login → JWT Token → Protected Routes

```mermaid
sequenceDiagram
    autonumber
    participant User
    participant Login as LoginPage.tsx
    participant App as App.tsx
    participant API as FastAPI
    participant Auth as auth.py (service)
    participant DB as SQLite
    
    Note over User,DB: INITIAL LOGIN
    User->>Login: Enter username + password
    Login->>API: POST /api/auth/login
    API->>Auth: verify_password(username, password)
    Auth->>DB: SELECT password_hash WHERE username=...
    Auth->>Auth: bcrypt.checkpw(password, hash)
    Auth-->>API: JWT token (8-hour expiry)
    API-->>Login: { token, username }
    Login->>App: onSuccess({ token, username })
    App->>App: localStorage.setItem("token", token)
    App->>App: axios.defaults.headers.Authorization = "Bearer {token}"
    
    Note over User,DB: ON PAGE RELOAD
    App->>API: GET /api/auth/verify (Bearer token)
    API->>Auth: decode_token(token)
    Auth-->>API: { ok: true, username }
    App->>App: Show main editor (skip login)
```

### Code Walkthrough

#### Auth Service (`services/auth.py`)

```python
# JWT token lifecycle:
# 1. create_token(username) → Signs {sub: username, exp: now+8h} with SECRET_KEY
# 2. decode_token(token) → Verifies signature and expiry, returns username
# 3. verify_password(username, password) → Checks bcrypt hash from SQLite
# 4. require_auth dependency → Extracts Bearer token from request headers
```

---

## Frontend Component Lifecycle

### State Management with Zustand

```mermaid
flowchart LR
    subgraph Store["useEditor.ts (Zustand)"]
        pages["pages: PageModel[]"]
        currentPage["currentPage: number"]
        selection["selection: string | null"]
        zoom["zoom: number"]
        docId["docId: string"]
        datasetMeta["datasetMeta: {...}"]
    end
    
    subgraph Components
        App[App.tsx]
        Canvas[PageCanvas.tsx]
        Strip[PageStrip.tsx]
        Inspector[Inspector.tsx]
    end
    
    App -->|setPages| pages
    App -->|setDocId| docId
    Strip -->|setCurrentPage| currentPage
    Canvas -->|setSelection| selection
    Canvas -->|updateItem| pages
    Inspector -->|updateItem| pages
    
    pages -->|renders| Canvas
    currentPage -->|renders| Strip
    selection -->|renders| Inspector
```

### Component Responsibilities

| Component | State Read | State Write | Purpose |
|-----------|------------|-------------|---------|
| **App.tsx** | pages, docId | setPages, setDocId | Layout, API calls, routing |
| **PageStrip.tsx** | pages, currentPage | setCurrentPage | Page thumbnails, navigation |
| **PageCanvas.tsx** | pages[currentPage], selection, zoom | updateItem, setSelection | Canvas editor (Konva) |
| **Inspector.tsx** | pages, selection | updateItem | Property editing panel |
| **WelcomeScreen.tsx** | - | - | Landing page (pure UI) |
| **LoginPage.tsx** | - | - | Login form, calls auth API |
| **ChangePasswordModal.tsx** | - | - | Password change form |
| **DatasetSelector.tsx** | - | - | Row selection modal |
| **DatasetManager.tsx** | - | - | Row deletion modal |
| **HelpModal.tsx** | - | - | Help/documentation |
| **CatalogueGenerator.tsx** | - | setPages | Excel wizard, API calls |

### User Interaction Flow

```mermaid
sequenceDiagram
    participant User
    participant Canvas as PageCanvas
    participant Store as Zustand
    participant Inspector
    
    User->>Canvas: Click on text item
    Canvas->>Store: setSelection("txt_0_5")
    Store-->>Inspector: selection changed
    Inspector->>Inspector: Re-render with item props
    
    User->>Inspector: Change font size to 24
    Inspector->>Store: updateItem(pageIdx, "txt_0_5", {fontSize: 24})
    Store-->>Canvas: pages changed
    Canvas->>Canvas: Re-render item with new size
```

---

## API Endpoint Reference

### Core Pipeline

| Endpoint | Method | Input | Output | Handler |
|----------|--------|-------|--------|---------|
| `/api/upload` | POST | PDF file | `{docId}` | `routers/upload.py` |
| `/api/parse/{docId}` | POST | - | Template JSON | `routers/parse.py` → `parser.py` |
| `/api/template/{docId}` | GET | - | Template JSON | `routers/templates.py` |
| `/api/export/{docId}` | POST | Optional template JSON | PDF binary | `routers/export.py` → `composer.py` |

### Catalogue Generation

| Endpoint | Method | Input | Output | Handler |
|----------|--------|-------|--------|---------|
| `/api/catalogue/hierarchy` | POST | Excel file | Hierarchy preview | `datasets.py` → `category_parser.py` |
| `/api/catalogue/template` | POST | Excel + options | Full template | `datasets.py` → `page_templates.py` |

### Authentication

| Endpoint | Method | Input | Output | Handler |
|----------|--------|-------|--------|---------|
| `/api/auth/login` | POST | `{ username, password }` | `{ token, username }` | `routers/auth.py` → `auth.py` |
| `/api/auth/verify` | GET | Bearer token | `{ ok, username }` | `routers/auth.py` |
| `/api/auth/change-password` | POST | `{ currentPassword, newPassword }` | `{ ok }` | `routers/auth.py` |

### Data Management

| Endpoint | Method | Input | Output | Handler |
|----------|--------|-------|--------|---------|
| `/api/dataset/preview` | POST | Excel file | Preview rows | `routers/datasets.py` |
| `/api/dataset/finalize` | POST | tempId + indices | Dataset ID | `routers/datasets.py` |
| `/api/dataset/{id}` | GET | - | Dataset rows | `routers/datasets.py` → `db.py` |

---

## File Structure Quick Reference

```
app/app/
├── main.py              # FastAPI app initialization
├── routers/
│   ├── upload.py        # PDF upload → docId
│   ├── parse.py         # PDF → template
│   ├── export.py        # Template → PDF
│   ├── assets.py        # Image asset upload
│   ├── datasets.py      # Excel handling + catalogue generation
│   └── templates.py     # Template CRUD
├── services/
│   ├── parser.py        # PDF parsing with pdfplumber + pypdfium2
│   ├── composer.py      # PDF composition with reportlab
│   ├── category_parser.py  # Excel → Hierarchy
│   ├── page_templates.py   # Hierarchy → Template pages
│   ├── db.py            # SQLite operations
│   ├── storage.py       # File system utilities
│   └── fields.py        # Template field extraction
└── models/
    └── template.py      # Pydantic data models

web/src/
├── App.tsx              # Main container
├── store/useEditor.ts   # Zustand state
├── components/
│   ├── PageCanvas.tsx   # Konva canvas editor
│   ├── PageStrip.tsx    # Page thumbnails
│   ├── Inspector.tsx    # Property panel
│   ├── Toolbar.tsx      # Top toolbar
│   ├── CatalogueGenerator.tsx  # Excel wizard
│   ├── WelcomeScreen.tsx       # Landing page
│   └── HelpModal.tsx           # Help overlay
└── api/
    ├── catalogue.ts     # Catalogue API client
    ├── dataset.ts       # Dataset API client
    ├── export.ts        # Export API client
    ├── auth.ts          # Authentication API client
    └── templates.ts     # Templates API client
```

---

*Last Updated: February 2026*
