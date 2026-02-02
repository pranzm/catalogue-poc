# Catalogue POC

> **OWNER**: pranz.m(pranjalMedhi)
PDF-to-editor pipeline: upload a PDF, extract editable items, tweak them in the browser, then export a fresh PDF.

## Project description
Turn static catalogue PDFs into editable templates. The backend ingests a PDF, renders clean page backgrounds, and extracts every text span and image as structured items. The React editor lets you swap images, edit text, and selectively export pages; the exporter rebuilds a brand-new PDF using the edited template with robust font handling.

**New:** The **Catalogue Generator** allows uploading a Master Excel file to automatically generate a multi-page catalogue (Category → Listing → Products) which is fully editable in the browser.

## Project layout
- `app/` — FastAPI backend (upload, parse, asset save, export). Entry: `app/main.py`; run helper: `run.sh`.
- `web/` — Vite + React 19 frontend (canvas editor powered by Konva + zustand). Dev proxy points `/api` and `/data` to the backend.
- Data lives under `app/data/<docId>/` (PDF, `template.json`, `assets/`, `bg/`). Legacy data under `app/app/data/` is migrated on access.
- Templates/datasets are also persisted in `app/catalogue.db` (SQLite) for reuse.

## Prerequisites
- Python 3.10+ with `pip`.
- Node.js 18+ and npm.
- macOS/Linux (PyMuPDF and font paths assume a Unix-like environment).

## Architecture & Deployment
See [ARCHITECTURE.md](./ARCHITECTURE.md) for detailed system diagrams and **Google Cloud Deployment Plan**.

---

## 📚 Documentation Guide

All project documentation is organized below by audience and purpose:

### Business & Product Documentation

| Document | Description |
|----------|-------------|
| [PRODUCT_PLAN.md](./PRODUCT_PLAN.md) | **Product vision, roadmap, and SaaS strategy.** Covers the business problem we solve, competitive analysis, pricing tiers, go-to-market strategy, and success metrics. Essential reading for stakeholders and investors. |
| [RELEASE_NOTES.md](./RELEASE_NOTES.md) | **What's new in each release.** A changelog documenting new features, improvements, and bug fixes in the current v1.2 Beta version. Great for understanding recent product updates. |
| [PROJECT_RESOURCE_PLAN.md](./PROJECT_RESOURCE_PLAN.md) | **Team and execution plan.** Outlines the lean 2-person team structure, AI-assisted development workflow, MVP roadmap (6-8 weeks), and cost estimates for shipping the product. |

### Technical Documentation

| Document | Description |
|----------|-------------|
| [ARCHITECTURE.md](./ARCHITECTURE.md) | **System architecture and deployment guide.** Includes high-level diagrams, project structure, backend/frontend tech stacks, data flow diagrams, and Google Cloud deployment strategy (Cloud Run + Firebase). |
| [docs/API_SPECIFICATION.md](./docs/API_SPECIFICATION.md) | **Complete API reference.** OpenAPI 3.0 documentation covering all endpoints: upload, parse, export, datasets, templates, and catalogue generation. Includes request/response examples and error codes. |
| [docs/LLM_ROADMAP.md](./docs/LLM_ROADMAP.md) | **AI/LLM integration roadmap.** Vision for AI-powered features including document intelligence, smart field mapping, AI-generated layouts, and natural language editing. Compares Gemini, OpenAI, and local LLM options. |

### Developer Getting Started

| Document | Description |
|----------|-------------|
| [docs/DEVELOPER_ONBOARDING.md](./docs/DEVELOPER_ONBOARDING.md) | **Role-based onboarding guide.** Separate setup instructions for Backend Developers, Frontend Developers, and LLM Specialists. Includes first tasks, key files to understand, and troubleshooting tips. |
| [docs/POSTMAN_INSTRUCTIONS.md](./docs/POSTMAN_INSTRUCTIONS.md) | **API testing guide.** How to import and use the included Postman collection to test the API endpoints with recommended workflows. |
| [app/README.md](./app/README.md) | **Backend-specific setup.** Quick reference for running the FastAPI backend, environment variables, and key backend components. |
| [web/README.md](./web/README.md) | **Frontend-specific setup.** Quick reference for running the React/Vite frontend, tech stack details, and key component files. |

---

## Backend: setup & run
```sh
cd app
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# optional
export APP_PORT=8000                        # default 8000
export CATALOGUE_FALLBACK_FONT=/path/to.ttf # overrides bundled NotoSans
export CATALOGUE_BG_DPI=150                 # PNG background DPI

./run.sh
```
The API will listen on `http://localhost:$APP_PORT` (default 8000). Static data is served from `/data`.

## Frontend: setup & run
```sh
cd web
npm install
npm run dev
# visit the URL shown (default http://localhost:5173)
```
The dev server proxies `/api` and `/data` to `http://localhost:8000`; keep the backend running alongside.

## Typical flow
1) Upload: `POST /api/upload` with a PDF → returns `{ docId }`.  
2) Parse: `POST /api/parse/{docId}` → renders clean backgrounds and extracts text/images.  
3) Edit in the UI: thumbnails + Konva canvas, replace images via `POST /api/asset/{docId}`.  
4) Export: `POST /api/export/{docId}` (optionally send `selectedPages` or `tpl` in JSON) → downloads a composed PDF.

## Templates, fields, datasets
- Persist templates: templates are saved to SQLite automatically on parse/export; list via `GET /api/templates` or fetch one via `GET /api/templates/{docId}`.
- Starter template: the API exposes a built-in starter layout (`docId: starter`), selectable in the UI without uploading a PDF.
- Extract reusable fields: `GET /api/fields/{docId}` returns normalized text fields from the template (derived from text items).
- Ingest Excel datasets: `POST /api/dataset/{docId}` with an `.xlsx` file saves rows/columns to the DB; list with `GET /api/dataset` (filter by `?doc_id=`) and inspect one via `GET /api/dataset/{datasetId}`.
- Generate per-row catalogues: include `datasetId` (and optional `rows` indices) in `POST /api/export/{docId}` to duplicate the template for each selected row, replace matching text fields, and export a combined PDF. Text matching normalizes the text content/headers (alphanumeric + underscores, case-insensitive).
- UI notes: left sidebar lets you pick a starter template or load any saved template, then upload `.xlsx` and link it to the current document; toggle “Use dataset” in the top toolbar to export using those rows. You can also apply a specific row into the editor to adjust positioning before export.

## API quick reference
- `POST /api/upload` — accept PDF, allocate docId, store at `app/data/<docId>/<docId>.pdf`.
- `POST /api/parse/{docId}` — generate backgrounds (`bg/page_*.png`), extract overlay items, persist `template.json`.
- `GET /api/template/{docId}` — fetch last parsed template.
- `POST /api/asset/{docId}` — save an uploaded image (png/jpg/jpeg/svg); returns `assetId`.
- `GET /api/templates` — list persisted templates (SQLite); `GET /api/templates/{docId}` returns one.
- `GET /api/fields/{docId}` — extract normalized text fields from the template.
- `POST /api/dataset/{docId}` — upload Excel (`.xlsx/.xlsm`) and store rows in SQLite.
- `GET /api/dataset` — list datasets (optional `?doc_id=` filter); `GET /api/dataset/{datasetId}` fetches details.
- `POST /api/export/{docId}` — compose a PDF from the current template; optional JSON keys: `tpl` (frontend state), `selectedPages`/`pages`, `datasetId`, and `rows` indices for per-row generation.

## Useful scripts & commands
- Backend dev: `cd app && source .venv/bin/activate && ./run.sh`.
- Frontend dev: `cd web && npm run dev`.
- Frontend build: `cd web && npm run build`.
- Frontend lint: `cd web && npm run lint`.

## Troubleshooting
- Fonts: for non-Latin text, set `CATALOGUE_FALLBACK_FONT` to a system TTF (default uses bundled `app/resources/fonts/NotoSans-Regular.ttf` or Arial Unicode on macOS).
- Data cleanup: delete `app/data/<docId>/` to remove a document and its assets/backgrounds.
- SQLite cleanup: delete `app/catalogue.db` to wipe stored templates/datasets.
- CORS: already open to `*` in `app/main.py`; the Vite dev proxy handles local dev.

## Software Licenses & Cost Analysis

All dependencies used in this project are **open-source**. However, one library has **copyleft licensing** that requires attention for commercial use.

### Backend Dependencies (Python)

| Package | Version | License | Cost | Notes |
|---------|---------|---------|------|-------|
| FastAPI | 0.111.0 | MIT | Free | |
| Uvicorn | 0.30.0 | BSD-3-Clause | Free | |
| Pydantic | 2.7.4 | MIT | Free | |
| python-multipart | 0.0.9 | Apache-2.0 | Free | |
| **PyMuPDF** | 1.24.5 | **AGPL-3.0** | ⚠️ See below | Copyleft license |
| Pillow | 10.3.0 | HPND | Free | Permissive |
| openpyxl | 3.1.5 | MIT | Free | |

### Frontend Dependencies (Node.js)

| Package | Version | License | Cost |
|---------|---------|---------|------|
| React | 19.1.1 | MIT | Free |
| React-DOM | 19.1.1 | MIT | Free |
| Axios | 1.11.0 | MIT | Free |
| Konva | 9.3.22 | MIT | Free |
| pdfjs-dist | 5.4.149 | Apache-2.0 | Free |
| react-dropzone | 14.3.8 | MIT | Free |
| react-konva | 19.0.7 | MIT | Free |
| Zustand | 5.0.8 | MIT | Free |
| Vite | 7.1.2 | MIT | Free |
| TypeScript | 5.8.3 | Apache-2.0 | Free |

### ⚠️ PyMuPDF (AGPL-3.0) License Notice

**PyMuPDF** is the PDF parsing/rendering engine and is licensed under **AGPL-3.0**. This means:

1. **For internal/personal use**: No cost, fully open-source.
2. **For SaaS/commercial distribution**: If you deploy this as a networked service (SaaS), AGPL requires you to **open-source your entire application** OR purchase a commercial license.

**Commercial License Options (Artifex Software):**
- Per-developer seat: ~$950/year
- Enterprise/Unlimited: Custom pricing
- More info: [https://pymupdf.io/pricing](https://pymupdf.io/pricing)

**Free-Licensed Alternatives to PyMuPDF:**

| Library | License | Parsing | Rendering | Text Extract | Image Extract | PDF Creation | Trade-off |
|---------|---------|---------|-----------|--------------|---------------|--------------|-----------|
| **pypdf** | BSD-3 | ✅ | ❌ | ✅ | ✅ | ✅ | No page-to-image rendering |
| **pdfplumber** | MIT | ✅ | ❌ | ✅ | ✅ | ❌ | Read-only, great for tables |
| **reportlab** | BSD | ❌ | N/A | N/A | N/A | ✅ | Creation only, not parsing |
| **pikepdf** | MPL-2.0 | ✅ | ❌ | ⚠️ | ✅ | ✅ | Low-level, needs more code |
| **pdf2image** | MIT | ❌ | ✅* | ❌ | ❌ | ❌ | Requires Poppler (GPL) |
| **WeasyPrint** | BSD-3 | ❌ | N/A | N/A | N/A | ✅ | HTML→PDF only |

*\*pdf2image uses Poppler (GPL) as a system dependency for rendering.*

**Recommended Migration Path (if avoiding AGPL):**
1. **For PDF Parsing (text/images):** Replace with `pypdf` + `pdfplumber`
2. **For PDF Rendering (backgrounds):** Use `pdf2image` (Poppler is GPL, not AGPL—less restrictive)
3. **For PDF Creation:** Continue using `reportlab` (BSD, free)

**Example Hybrid Stack (100% permissive for your code):**
```
pypdf        → Read PDF structure, extract images
pdfplumber   → Extract text with positions
pdf2image    → Render pages to PNG (Poppler is a system binary, not linked)
reportlab    → Generate new PDFs
```

> **Note:** The `pdf2image` + Poppler approach is commonly used in commercial products because Poppler runs as a separate process (system utility), which many legal interpretations consider outside the scope of GPL's linking requirements.

### Summary

| Component | Total Cost |
|-----------|------------|
| All Frontend Deps | **$0** |
| Backend (excl. PyMuPDF) | **$0** |
| PyMuPDF (Internal Use) | **$0** |
| PyMuPDF (Commercial SaaS) | **~$950/year** per developer |

---

## Repo tips
- Ignore paths are configured in `.gitignore` for `app/data`, `node_modules`, virtualenvs, and build artifacts.
- If you move the backend port, update the Vite proxy in `web/vite.config.ts`.
