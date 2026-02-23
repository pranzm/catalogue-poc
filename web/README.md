# Catalogue POC (frontend)

React + TypeScript + Vite UI for editing catalogue PDFs. Upload a PDF, the backend parses it into editable text/image items, you tweak them on canvas, then export a fresh PDF (all or selected pages).

## How it works
- Upload PDF 
  - `POST /api/upload` stores the file and returns `docId`.
- Parse 
  - `POST /api/parse/{docId}` renders clean page backgrounds and extracts text/images into a template.
  - `GET /api/template/{docId}` returns the template.
- Edit 
  - React UI shows thumbnails, a Konva canvas per page, and an inspector to change text or swap images (assets saved via `POST /api/asset/{docId}`).
- Export 
  - `POST /api/export/{docId}` composes a new PDF from the current template; supports selected pages.
- Catalogue Generator
  - Upload an Excel "Master File" to automatically generate a structured multi-page catalogue (Landing, Listing, Detail pages) via `POST /api/catalogue/template`. The result is loaded into the editor for customization.

## Stack
- Core: React 19, TypeScript, Vite 7.
- Canvas: Konva + react-konva.
- State: zustand.
- PDF thumbs: pdfjs-dist.
- HTTP: axios.
- Uploads: react-dropzone (installed; not heavily used in UI).
- Build/tooling: ESLint 9, TypeScript 5, @vitejs/plugin-react.
- Backend deps (in `app/requirements.txt`): fastapi, uvicorn, pydantic, python-multipart, pdfplumber, pypdfium2, reportlab, Pillow.

## Running locally
1) Backend (`app/`): `pip install -r requirements.txt && ./run.sh` (starts FastAPI on port 8000 by default).
2) Frontend (`web/`): `npm install && npm run dev` then open the Vite dev server (e.g. http://localhost:5173). Ensure API is reachable at `/api` and `/data`.

## Key files
- `src/App.tsx` layout and upload/parse bootstrap.
- `src/store/useEditor.ts` editor state (pages, selection, zoom, export selection).
- `src/components/WelcomeScreen.tsx` premium landing page.
- `src/components/Toolbar.tsx` zoom/nav/export controls.
- `src/components/PageStrip.tsx` PDF thumbnails and page selection.
- `src/components/PageCanvas.tsx` Konva stage for backgrounds and overlay items.
- `src/components/Inspector.tsx` edits text sizing/contents and replaces images.
- `src/components/CatalogueGenerator.tsx` wizard for parsing Excel and generating full templates.
- `src/components/HelpModal.tsx` in-app documentation and help overlay.
- `src/api/export.ts` triggers export and downloads the resulting PDF.
- `src/api/catalogue.ts` API client for catalogue generation endpoints.
