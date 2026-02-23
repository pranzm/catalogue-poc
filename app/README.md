# Catalogue POC - Backend

FastAPI backend for the Catalogue Generator. Handles PDF parsing, Excel data extraction, template management, and PDF composition.

## Setup

1.  **Python 3.10+ required.**
2.  Create virtual environment:
    ```bash
    python -m venv .venv
    source .venv/bin/activate
    ```
3.  Install dependencies:
    ```bash
    pip install -r requirements.txt
    ```

## Running Locally

```bash
./run.sh
# Server starts at http://localhost:8000
```
- API Docs: http://localhost:8000/docs
- Static Files: http://localhost:8000/data/

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `APP_PORT` | `8000` | Port to listen on. |
| `CATALOGUE_FALLBACK_FONT` | *None* | Path to a TTF font for non-Latin characters (e.g. Arial Unicode). |
| `CATALOGUE_BG_DPI` | `150` | DPI for rendering PDF pages as background images. |

## Key Components

- **`main.py`**: App entry point and router inclusion.
- **`services/parser.py`**: Extracts text and images from uploaded PDFs (`pdfplumber` + `pypdfium2`).
- **`services/category_parser.py`**: Parses Excel Master Files to build category hierarchies.
- **`services/page_templates.py`**: Generates layout templates (Landing, Listing, Detail page models).
- **`services/composer.py`**: Composes final PDFs using the template model and assets.
- **`services/db.py`**: SQLite database operations for templates and datasets.
- **`services/storage.py`**: File system utilities for document data storage.
- **`services/fields.py`**: Extracts and normalizes template field names.
- **`routers/datasets.py`**: Handles Excel uploads, parsing, and template generation.

## API Endpoints

### Catalogue Generation
- `POST /api/catalogue/hierarchy`: Preview category structure from Excel.
- `POST /api/catalogue/template`: Generate full editable template JSON from Excel.
- `POST /api/catalogue/generate`: (Legacy) Generate PDF directly from Excel.

### Core Pipeline
- `POST /api/upload`: Upload base PDF.
- `POST /api/parse/{docId}`: Parse PDF to template.
- `POST /api/export/{docId}`: Export template to PDF.

### Data Management
- `POST /api/dataset/{docId}`: Upload generic Excel dataset.
- `POST /api/asset/{docId}`: Upload image asset.
