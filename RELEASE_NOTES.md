# Release Notes - Catalogue Studio v1.2 Beta

## Draft Release Notes (Internal) - February 22, 2026
**Status:** Draft (working-tree summary; no commits dated 2026-02-22 were found)

### Highlights
* Completed a license audit of the current frontend lockfile and backend local virtualenv.
* Backend PDF pipeline/docs are aligned to the new permissive stack: `pdfplumber` + `pypdfium2` + `reportlab` (replacing prior PyMuPDF references).

### What Changed Today (Working Tree)
* **Backend dependency update**: `app/requirements.txt` now uses `pdfplumber`, `pypdfium2`, and `reportlab` instead of `pymupdf`.
* **Parser/Composer refactor**: `app/app/services/parser.py` and `app/app/services/composer.py` reflect the new parsing/rendering/composition implementation.
* **Documentation refresh**: Updated `README.md`, `app/README.md`, `web/README.md`, `ARCHITECTURE.md`, `PRODUCT_PLAN.md`, `docs/CODE_FLOW.md`, and `docs/DEVELOPER_ONBOARDING.md` to remove PyMuPDF-specific guidance.
* **License documentation added**: Added `docs/LICENSE_AUDIT_2026-02-22.md` and raw inventory exports in `docs/licenses/`.

### License Audit Summary
* **Frontend (`web/package-lock.json`)**: `283` packages scanned; primarily `MIT` (`245`), with `Apache-2.0`, `ISC`, and BSD variants.
* **Backend (`app/.venv`)**: `55` installed packages scanned; direct runtime requirements are permissive/mixed permissive.
* **Important note**: The local `.venv` still contains stale `PyMuPDF` / `PyMuPDFb` (`AGPL-3.0`) packages, but they are no longer declared in `app/requirements.txt` and are not referenced in app code.

### Release Readiness Follow-up
* Rebuild `app/.venv` from `app/requirements.txt` before packaging to remove stale AGPL packages from the local environment.
* Add a root `LICENSE` file and bundle font/dependency notices for redistribution.

---

**Release Date:** February 1, 2026

## 🚀 Highlights
This release introduces the **Catalogue Generator**, a powerful new workflow that transforms raw Excel data into fully editable multi-page catalogue templates. We've also overhauled the user experience with a new visual editor workflow, a sleek welcome screen, and robust developer documentation.

---

## ✨ New Features

### 1. Automated Catalogue Generator
Transform master data into professional catalogues in seconds.
*   **Excel Import**: Upload your "Master File" to automatically generate a structured hierarchy (Category → Subcategory → Product).
*   **Intelligent Layouts**: Automatically creates:
    *   **Category Index**: A grid view of all product categories.
    *   **Product Listings**: Clean, grid-based listing pages with images and pricing.
    *   **Product Details**: High-fidelity detail pages with specs, features, and technical drawings.
*   **Smart Parsing**: Extracts embedded images directly from Excel cells and maps widely-used columns (SAP Code, MRP, Features) automatically.

### 2. Verified "Edit-First" Workflow
We've moved away from static PDF generation to a dynamic, editable process.
*   **Template Loading**: Generated catalogues now load directly into the Visual Editor.
*   **Full Customization**: Move, resize, or edit any element (text, image, price) before final export.
*   **Persistent Assets**: Extracted images are now saved permanently to the project structure, ensuring they remain visible during editing sessions.

### 3. Polish & UI Enhancements
*   **Welcome Screen**: A new, immersive landing page introduces the application.
*   **Loading Feedback**: Added a full-screen loading overlay with status updates during the intensive Excel-to-Template generation process.
*   **Descriptive Headers**: Automatically adds context-aware headers (e.g., "Product Listing: Sanitaryware") to generated pages for better navigation.

---

## 🛠 Improvements & Fixes

*   **thumbnail Preview**: Fixed an issue where the page thumbnails (PageStrip) were blank for generated templates. They now render a lightweight visual preview of the template layout.
*   **Image Reliability**: Resolved 404 errors for extracted images by fixing the document ID reference scope in the rendering engine.
*   **Repo Hygiene**: Cleaned up the repository by properly configuring `.gitignore` for data and python artifacts.
*   **Type Safety**: Achieved a clean TypeScript build for the frontend.

---

## 👩‍💻 For Developers

*   **Architecture & Deployment Guide**: Added comprehensive documentation (`ARCHITECTURE.md`) including a Google Cloud deployment strategy (Cloud Run + Firebase + GCS FUSE).
*   **Postman Collection**: Published a complete API collection (`docs/catalogue_api.postman_collection.json`) with a usage guide.
*   **Project Plan**: Added `PROJECT_RESOURCE_PLAN.md` outlining a strategy for shipping the MVP with a lean AI-augmented team.

---

## 🔮 What's Next
*   **Cloud Integration**: Implementing the Google Cloud storage backend.
*   **Auth**: Adding user accounts to save and manage private catalogue libraries.
*   **Undo/Redo**: Enhancing the editor with history support.
