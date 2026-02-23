# Catalogue POC - Architecture

> **OWNER**: pranz.m(pranjalMedhi)

> **PDF-to-Editor Pipeline**: Transform static catalogue PDFs into editable templates, modify content in a browser-based editor, and export fresh PDFs.

---

## High-Level Architecture

```mermaid
flowchart TB
    subgraph Client["Frontend (React + Vite)"]
        UI[Web UI]
        Canvas[Konva Canvas Editor]
        Store[Zustand State]
    end
    
    subgraph Server["Backend (FastAPI)"]
        API[REST API]
        Routers[Routers Layer]
        Services[Services Layer]
        DB[(SQLite DB)]
        FS[(File Storage)]
    end
    
    UI --> Canvas
    UI --> Store
    Canvas --> Store
    
    Client <--> |HTTP /api/*| API
    API --> Routers
    Routers --> Services
    Services --> DB
    Services --> FS
```

---

## Project Structure

```
catalogue-poc/
├── app/                          # Backend (Python/FastAPI)
│   ├── app/
│   │   ├── main.py              # FastAPI app entry point
│   │   ├── routers/             # API route handlers
│   │   │   ├── upload.py        # PDF upload
│   │   │   ├── parse.py         # PDF parsing
│   │   │   ├── export.py        # PDF export/generation
│   │   │   ├── assets.py        # Image asset management
│   │   │   ├── datasets.py      # Excel dataset handling
│   │   │   ├── templates.py     # Template CRUD
│   │   │   └── auth.py          # Authentication endpoints
│   │   ├── services/            # Business logic
│   │   │   ├── parser.py        # PDF parsing engine
│   │   │   ├── composer.py      # PDF composition/export
│   │   │   ├── storage.py       # File storage utilities
│   │   │   ├── db.py            # SQLite operations
│   │   │   ├── fields.py        # Field extraction
│   │   │   ├── category_parser.py  # Excel hierarchy parser
│   │   │   ├── page_templates.py   # Catalogue page generator
│   │   │   └── auth.py          # JWT + password hashing
│   │   ├── models/              # Pydantic data models
│   │   └── resources/           # Static resources (fonts)
│   ├── data/                    # Per-document data storage
│   │   └── <docId>/
│   │       ├── <docId>.pdf      # Original PDF
│   │       ├── template.json    # Extracted template
│   │       ├── assets/          # Image assets
│   │       └── bg/              # Page backgrounds
│   ├── catalogue.db             # SQLite database
│   ├── requirements.txt
│   └── run.sh                   # Backend startup script
│
├── web/                         # Frontend (React/TypeScript)
│   ├── src/
│   │   ├── main.tsx             # React entry point
│   │   ├── App.tsx              # Main application component
│   │   ├── components/
│   │   │   ├── PageCanvas.tsx   # Konva canvas editor
│   │   │   ├── PageStrip.tsx    # Page thumbnails
│   │   │   ├── Inspector.tsx    # Property inspector panel
│   │   │   ├── Toolbar.tsx      # Editor toolbar
│   │   │   ├── DatasetSelector.tsx  # Dataset picker
│   │   │   ├── DatasetManager.tsx   # Dataset management
│   │   │   ├── CatalogueGenerator.tsx # Excel-to-template wizard
│   │   │   ├── WelcomeScreen.tsx  # Landing page
│   │   │   └── HelpModal.tsx      # Help/documentation modal
│   │   ├── api/                 # API client modules
│   │   │   ├── templates.ts     # Template API
│   │   │   ├── dataset.ts       # Dataset API
│   │   │   ├── catalogue.ts     # Catalogue generation API
│   │   │   ├── auth.ts          # Authentication API
│   │   │   └── export.ts        # Export API
│   │   ├── store/               # Zustand state management
│   │   └── index.css            # Global styles
│   ├── vite.config.ts           # Vite configuration
│   └── package.json
│
└── README.md
```

---

## Backend Architecture

### Technology Stack
| Component | Technology |
|-----------|------------|
| Framework | FastAPI |
| PDF Processing | pdfplumber + pypdfium2 + reportlab |
| Database | SQLite |
| Image Processing | PIL/Pillow |
| Excel Parsing | openpyxl |

### Routers (API Layer)

| Router | Endpoint Pattern | Purpose |
|--------|-----------------|---------|
| [upload.py](file:///Users/pranjalmedhi/Desktop/Pet%20-%20PDF%20-%20Project/catalogue-poc/app/app/routers/upload.py) | `POST /api/upload` | Accept PDF uploads, allocate docId |
| [parse.py](file:///Users/pranjalmedhi/Desktop/Pet%20-%20PDF%20-%20Project/catalogue-poc/app/app/routers/parse.py) | `POST /api/parse/{docId}` | Parse PDF, extract items & backgrounds |
| [export.py](file:///Users/pranjalmedhi/Desktop/Pet%20-%20PDF%20-%20Project/catalogue-poc/app/app/routers/export.py) | `POST /api/export/{docId}` | Compose and download new PDF |
| [assets.py](file:///Users/pranjalmedhi/Desktop/Pet%20-%20PDF%20-%20Project/catalogue-poc/app/app/routers/assets.py) | `POST /api/asset/{docId}` | Upload/manage image assets |
| [datasets.py](file:///Users/pranjalmedhi/Desktop/Pet%20-%20PDF%20-%20Project/catalogue-poc/app/app/routers/datasets.py) | `POST/GET /api/dataset/*` | Excel dataset CRUD |
| [templates.py](file:///Users/pranjalmedhi/Desktop/Pet%20-%20PDF%20-%20Project/catalogue-poc/app/app/routers/templates.py) | `GET /api/templates/*` | Template management |
| [auth.py](file:///Users/pranjalmedhi/Desktop/Pet%20-%20PDF%20-%20Project/catalogue-poc/app/app/routers/auth.py) | `POST /api/auth/*` | JWT authentication, login, password management |

### Services (Business Logic)

| Service | Responsibility |
|---------|---------------|
| [parser.py](file:///Users/pranjalmedhi/Desktop/Pet%20-%20PDF%20-%20Project/catalogue-poc/app/app/services/parser.py) | PDF parsing, text/image extraction |
| [composer.py](file:///Users/pranjalmedhi/Desktop/Pet%20-%20PDF%20-%20Project/catalogue-poc/app/app/services/composer.py) | PDF composition, font handling, export |
| [storage.py](file:///Users/pranjalmedhi/Desktop/Pet%20-%20PDF%20-%20Project/catalogue-poc/app/app/services/storage.py) | File system operations, asset management |
| [db.py](file:///Users/pranjalmedhi/Desktop/Pet%20-%20PDF%20-%20Project/catalogue-poc/app/app/services/db.py) | SQLite database operations |
| [fields.py](file:///Users/pranjalmedhi/Desktop/Pet%20-%20PDF%20-%20Project/catalogue-poc/app/app/services/fields.py) | Template field extraction & normalization |
| [category_parser.py](file:///Users/pranjalmedhi/Desktop/Pet%20-%20PDF%20-%20Project/catalogue-poc/app/app/services/category_parser.py) | Excel Master File parsing (Category/Product hierarchy) |
| [page_templates.py](file:///Users/pranjalmedhi/Desktop/Pet%20-%20PDF%20-%20Project/catalogue-poc/app/app/services/page_templates.py) | Layout generation for Landing/Listing/Detail pages |
| [auth.py](file:///Users/pranjalmedhi/Desktop/Pet%20-%20PDF%20-%20Project/catalogue-poc/app/app/services/auth.py) | JWT token create/decode, bcrypt password hashing |

---

## Frontend Architecture

### Technology Stack
| Component | Technology |
|-----------|------------|
| Framework | React 19 |
| Build Tool | Vite |
| Canvas Rendering | Konva / react-konva |
| State Management | Zustand |
| Language | TypeScript |

### Components

```mermaid
flowchart TD
    App["App.tsx<br/>Main Container"]
    
    App --> Toolbar["Toolbar.tsx<br/>Actions & Controls"]
    App --> PageStrip["PageStrip.tsx<br/>Page Thumbnails"]
    App --> PageCanvas["PageCanvas.tsx<br/>Konva Editor"]
    App --> Inspector["Inspector.tsx<br/>Property Panel"]
    App --> DatasetSelector["DatasetSelector.tsx<br/>Dataset Picker"]
    App --> DatasetManager["DatasetManager.tsx<br/>Dataset CRUD"]
    App --> CatalogueGenerator["CatalogueGenerator.tsx<br/>Excel to Template"]
    
    PageCanvas --> |Konva Stage| Items["Text & Image Items"]
```

| Component | Purpose |
|-----------|---------|
| [App.tsx](file:///Users/pranjalmedhi/Desktop/Pet%20-%20PDF%20-%20Project/catalogue-poc/web/src/App.tsx) | Main container, routing, layout |
| [WelcomeScreen.tsx](file:///Users/pranjalmedhi/Desktop/Pet%20-%20PDF%20-%20Project/catalogue-poc/web/src/components/WelcomeScreen.tsx) | Premium landing page with feature highlights |
| [PageCanvas.tsx](file:///Users/pranjalmedhi/Desktop/Pet%20-%20PDF%20-%20Project/catalogue-poc/web/src/components/PageCanvas.tsx) | Konva-based canvas editor for page items |
| [PageStrip.tsx](file:///Users/pranjalmedhi/Desktop/Pet%20-%20PDF%20-%20Project/catalogue-poc/web/src/components/PageStrip.tsx) | Horizontal page thumbnail navigation |
| [Inspector.tsx](file:///Users/pranjalmedhi/Desktop/Pet%20-%20PDF%20-%20Project/catalogue-poc/web/src/components/Inspector.tsx) | Selected item property editor |
| [Toolbar.tsx](file:///Users/pranjalmedhi/Desktop/Pet%20-%20PDF%20-%20Project/catalogue-poc/web/src/components/Toolbar.tsx) | Export, dataset toggle, actions |
| [DatasetSelector.tsx](file:///Users/pranjalmedhi/Desktop/Pet%20-%20PDF%20-%20Project/catalogue-poc/web/src/components/DatasetSelector.tsx) | Excel dataset selection UI |
| [DatasetManager.tsx](file:///Users/pranjalmedhi/Desktop/Pet%20-%20PDF%20-%20Project/catalogue-poc/web/src/components/DatasetManager.tsx) | Dataset upload & management |
| [CatalogueGenerator.tsx](file:///Users/pranjalmedhi/Desktop/Pet%20-%20PDF%20-%20Project/catalogue-poc/web/src/components/CatalogueGenerator.tsx) | Excel processing wizard, hierarchy preview, and template generation |
| [HelpModal.tsx](file:///Users/pranjalmedhi/Desktop/Pet%20-%20PDF%20-%20Project/catalogue-poc/web/src/components/HelpModal.tsx) | In-app documentation and help overlay |
| [LoginPage.tsx](file:///Users/pranjalmedhi/Desktop/Pet%20-%20PDF%20-%20Project/catalogue-poc/web/src/components/LoginPage.tsx) | Full-page login form (authentication gate) |
| [ChangePasswordModal.tsx](file:///Users/pranjalmedhi/Desktop/Pet%20-%20PDF%20-%20Project/catalogue-poc/web/src/components/ChangePasswordModal.tsx) | Admin password change form |

---

## Data Flow

### 1. PDF Upload & Parse Flow

```mermaid
sequenceDiagram
    participant User
    participant Frontend
    participant API
    participant Parser
    participant Storage
    participant DB
    
    User->>Frontend: Upload PDF
    Frontend->>API: POST /api/upload
    API->>Storage: Save PDF to /data/{docId}/
    API-->>Frontend: { docId }
    
    Frontend->>API: POST /api/parse/{docId}
    API->>Parser: Parse PDF
    Parser->>Storage: Extract backgrounds (bg/*.png)
    Parser->>Storage: Extract images (assets/)
    Parser->>Storage: Save template.json
    Parser->>DB: Persist template
    API-->>Frontend: { template data }
```

### 2. Edit & Export Flow

```mermaid
sequenceDiagram
    participant User
    participant Canvas
    participant Store
    participant API
    participant Composer
    
    User->>Canvas: Edit items (drag, resize, text)
    Canvas->>Store: Update state
    
    User->>Canvas: Replace image
    Canvas->>API: POST /api/asset/{docId}
    API-->>Canvas: { assetId }
    
    User->>Canvas: Click Export
    Canvas->>API: POST /api/export/{docId}
    Note right of API: Optional: datasetId, rows
    API->>Composer: Build PDF
    Composer-->>API: PDF binary
    API-->>User: Download PDF
```

### 3. Dataset Integration Flow

```mermaid
sequenceDiagram
    participant User
    participant Frontend
    participant API
    participant DB
    
    User->>Frontend: Upload Excel
    Frontend->>API: POST /api/dataset/{docId}
    API->>DB: Parse & store rows
    API-->>Frontend: { datasetId, preview }
    
    User->>Frontend: Select rows for export
    Frontend->>API: POST /api/export/{docId}
    Note right of API: { datasetId, rows: [0,2,5] }
    API->>API: Generate per-row PDFs
    API-->>User: Combined PDF
```

### 4. Authentication Flow

```mermaid
sequenceDiagram
    participant User
    participant Frontend
    participant API
    participant Auth as auth.py
    participant DB
    
    User->>Frontend: Enter credentials
    Frontend->>API: POST /api/auth/login
    API->>Auth: verify_password(username, password)
    Auth->>DB: Lookup user, compare bcrypt hash
    Auth-->>API: JWT token (8h expiry)
    API-->>Frontend: { token, username }
    Frontend->>Frontend: Store token in localStorage
    
    Note over User,DB: Subsequent requests
    Frontend->>API: GET /api/auth/verify (Bearer token)
    API->>Auth: decode_token(token)
    Auth-->>API: { ok: true, username }
```

### 5. Two-Phase Dataset Import Flow

```mermaid
sequenceDiagram
    participant User
    participant Frontend
    participant API
    participant DB
    
    Note over User,DB: PHASE 1: FAST PREVIEW
    User->>Frontend: Upload Excel
    Frontend->>API: POST /api/dataset/preview
    API->>API: parse_workbook(read_only=True, skip_hyperlinks=True)
    API-->>Frontend: { tempId, fields, rows }
    
    Note over User,DB: PHASE 2: USER SELECTS ROWS
    Frontend->>Frontend: Show DatasetSelector modal
    User->>Frontend: Check/uncheck rows
    
    Note over User,DB: PHASE 3: FINALIZE
    Frontend->>API: POST /api/dataset/finalize
    API->>API: parse_workbook(read_only=False, extract images)
    API->>DB: Save dataset + rows
    API-->>Frontend: { datasetId, fields, rows }
```

---

## Data Models

### Template JSON Structure

```json
{
  "docId": "string",
  "pages": [
    {
      "pageIndex": 0,
      "width": 1440.0,
      "height": 2470.0,
      "bg": "bg/page_0.png",
      "items": [
        {
          "id": "unique_id",
          "type": "text | image",
          "x": 40.0,
          "y": 40.0,
          "w": 500.0,
          "h": 60.0,
          "rotation": 0.0,
          "layer": 0,
          "content": "Text content",
          "fontFamily": "Helvetica-Bold",
          "fontSize": 32.0,
          "color": "#111111",
          "assetId": null
        }
      ]
    }
  ]
}
```

### Database Schema (SQLite)

| Table | Purpose |
|-------|---------|
| `templates` | Stored template definitions |
| `datasets` | Uploaded Excel dataset metadata |
| `dataset_rows` | Individual rows from Excel files |
| `users` | User accounts (username, bcrypt password hash) |

---

## Key Design Decisions

1. **Document-based Storage**: Each document (`docId`) has its own folder containing the PDF, extracted assets, backgrounds, and template JSON. This enables easy cleanup and isolation.

2. **Background Rendering**: Pages are rendered as PNG backgrounds at configurable DPI, allowing the canvas to display non-editable PDF content while overlaying editable items.

3. **Canvas-based Editing**: Konva provides a flexible canvas for drag, resize, and rotation of items without DOM-based complexity.

4. **Dataset Merge**: Templates can be merged with Excel datasets to generate bulk catalogues, matching fields by normalized text keys.

5. **Font Fallback System**: The composer handles missing fonts gracefully with configurable fallback fonts for non-Latin text support.

---

## API Quick Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/upload` | Upload PDF, get docId |
| POST | `/api/parse/{docId}` | Parse PDF into template |
| GET | `/api/template/{docId}` | Fetch template JSON |
| POST | `/api/asset/{docId}` | Upload image asset |
| GET | `/api/templates` | List all templates |
| GET | `/api/templates/{docId}` | Get specific template |
| GET | `/api/fields/{docId}` | Extract normalized fields |
| POST | `/api/dataset/{docId}` | Upload Excel dataset |
| GET | `/api/dataset` | List datasets |
| GET | `/api/dataset/{datasetId}` | Get dataset details |
| POST | `/api/export/{docId}` | Export/generate PDF |
| POST | `/api/auth/login` | Exchange credentials for JWT |
| GET | `/api/auth/verify` | Verify JWT token validity |
| POST | `/api/auth/change-password` | Update admin password |
| POST | `/api/dataset/preview` | Fast Excel preview (no images) |
| POST | `/api/dataset/finalize` | Full import with image extraction |
| POST | `/api/catalogue/hierarchy` | Preview Excel category tree |
| POST | `/api/catalogue/generate` | Generate complete catalogue PDF |
| POST | `/api/catalogue/template` | Generate editable template from Excel |
| POST | `/api/catalogue/template-from-preview/{tempId}` | Generate template reusing preview temp file |

---

---

## Deployment Strategy (Google Cloud)

### Architecture
- **Backend**: Google Cloud Run (Service)
  - **Dockerized**: Python 3.10 image.
  - **Storage**: Cloud Storage FUSE volume mounted at `/app/data`.
    - *Why?* The application relies on file-system access for generated PDFs, extracted assets, and backgrounds. Cloud Run containers are stateless; FUSE allows using a GCS bucket as a persistent file system without rewriting the application code.
- **Frontend**: Firebase Hosting
  - Serves static assets (built via `npm run build`).
  - Rewrites `/api` requests to the Cloud Run backend service.
- **Database**: 
  - *Current*: SQLite file on the FUSE volume (`/app/data/catalogue.db`).
  - *Production Recommendation*: Cloud SQL (PostgreSQL) if high concurrency is needed.

### Preparation Checklist
1.  **Container**
    - Create `app/Dockerfile` (Python base, install app requirements from `requirements.txt`).
    - Ensure `requirements.txt` is complete.
2.  **Storage**
    - Create a GCS bucket (e.g., `gs://myapp-data`).
    - Configure Cloud Run Gen 2 execution environment to support volume mounts.
3.  **Frontend**
    - Update `vite.config.ts` if needed (though Firebase rewrites usually handle the API proxying transparently).

---

## Development Setup

### Backend
```bash
cd app
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
./run.sh
```

### Frontend
```bash
cd web
npm install
npm run dev
```

> The Vite dev server proxies `/api` and `/data` to `http://localhost:8000`.
