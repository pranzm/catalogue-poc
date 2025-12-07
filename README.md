# Catalogue POC
PDF-to-editor pipeline: upload a PDF, extract editable items, tweak them in the browser, then export a fresh PDF.

## Project description
Turn static catalogue PDFs into editable templates. The backend ingests a PDF, renders clean page backgrounds, and extracts every text span and image as structured items. The React editor lets you swap images, edit text, and selectively export pages; the exporter rebuilds a brand-new PDF using the edited template with robust font handling.

## Project layout
- `app/` — FastAPI backend (upload, parse, asset save, export). Entry: `app/main.py`; run helper: `run.sh`.
- `web/` — Vite + React 19 frontend (canvas editor powered by Konva + zustand). Dev proxy points `/api` and `/data` to the backend.
- Data lives under `app/data/<docId>/` (PDF, `template.json`, `assets/`, `bg/`). Legacy data under `app/app/data/` is migrated on access.

## Prerequisites
- Python 3.10+ with `pip`.
- Node.js 18+ and npm.
- macOS/Linux (PyMuPDF and font paths assume a Unix-like environment).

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

## API quick reference
- `POST /api/upload` — accept PDF, allocate docId, store at `app/data/<docId>/<docId>.pdf`.
- `POST /api/parse/{docId}` — generate backgrounds (`bg/page_*.png`), extract overlay items, persist `template.json`.
- `GET /api/template/{docId}` — fetch last parsed template.
- `POST /api/asset/{docId}` — save an uploaded image (png/jpg/jpeg/svg); returns `assetId`.
- `POST /api/export/{docId}` — compose a PDF from the current template (request JSON `tpl` takes priority over disk).

## Useful scripts & commands
- Backend dev: `cd app && source .venv/bin/activate && ./run.sh`.
- Frontend dev: `cd web && npm run dev`.
- Frontend build: `cd web && npm run build`.
- Frontend lint: `cd web && npm run lint`.

## Troubleshooting
- Fonts: for non-Latin text, set `CATALOGUE_FALLBACK_FONT` to a system TTF (default uses bundled `app/resources/fonts/NotoSans-Regular.ttf` or Arial Unicode on macOS).
- Data cleanup: delete `app/data/<docId>/` to remove a document and its assets/backgrounds.
- CORS: already open to `*` in `app/main.py`; the Vite dev proxy handles local dev.

## Repo tips
- Ignore paths are configured in `.gitignore` for `app/data`, `node_modules`, virtualenvs, and build artifacts.
- If you move the backend port, update the Vite proxy in `web/vite.config.ts`.
