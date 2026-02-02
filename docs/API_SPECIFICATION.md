# Catalogue Studio API Specification
## OpenAPI 3.0 Documentation

---

## Base URL
```
http://localhost:8000/api
```

---

## Authentication
Currently: **None** (Open API)

Future: Bearer token authentication planned for SaaS release.

---

# 📤 Upload & Parse

## POST /upload
Upload a PDF file to create a new document.

**Request**
```
Content-Type: multipart/form-data
```

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `pdf` | file | Yes | PDF file to upload |

**Response** `200 OK`
```json
{
  "docId": "550e8400-e29b-41d4-a716-446655440000"
}
```

**Errors**
| Code | Description |
|------|-------------|
| 400 | Only PDF accepted |

---

## POST /parse/{docId}
Parse an uploaded PDF to extract text, images, and generate page backgrounds.

**Path Parameters**
| Parameter | Type | Description |
|-----------|------|-------------|
| `docId` | string | Document ID from upload |

**Response** `200 OK`
```json
{
  "docId": "550e8400...",
  "pages": [
    {
      "pageIndex": 0,
      "width": 595.0,
      "height": 842.0,
      "bg": "bg/page_0.png",
      "items": [
        {
          "id": "text_001",
          "type": "text",
          "x": 72.0,
          "y": 100.0,
          "w": 200.0,
          "h": 24.0,
          "content": "Product Name",
          "fontFamily": "Helvetica",
          "fontSize": 18,
          "color": "#000000"
        },
        {
          "id": "img_001",
          "type": "image",
          "x": 72.0,
          "y": 150.0,
          "w": 300.0,
          "h": 200.0,
          "assetId": "assets/image_001.png"
        }
      ]
    }
  ]
}
```

**Errors**
| Code | Description |
|------|-------------|
| 404 | Document not found |

---

## GET /template/{docId}
Retrieve the parsed template for a document.

**Path Parameters**
| Parameter | Type | Description |
|-----------|------|-------------|
| `docId` | string | Document ID |

**Response** `200 OK`
Returns the same structure as `/parse/{docId}`.

**Errors**
| Code | Description |
|------|-------------|
| 404 | Template not found |

---

# 📑 Templates

## GET /templates
List all saved templates.

**Response** `200 OK`
```json
{
  "templates": [
    {
      "docId": "starter",
      "name": "Starter template",
      "updatedAt": 0.0
    },
    {
      "docId": "550e8400...",
      "name": "My Catalogue",
      "updatedAt": 1706889600.0
    }
  ]
}
```

---

## GET /templates/{docId}
Get a specific template by ID.

**Path Parameters**
| Parameter | Type | Description |
|-----------|------|-------------|
| `docId` | string | Document ID or "starter" |

**Response** `200 OK`
```json
{
  "docId": "starter",
  "template": {
    "docId": "starter",
    "pages": [...]
  }
}
```

---

## POST /template/{docId}/apply-row
Apply a single dataset row to template (for preview).

**Path Parameters**
| Parameter | Type | Description |
|-----------|------|-------------|
| `docId` | string | Document ID |

**Request Body** `application/json`
```json
{
  "datasetId": 1,
  "rowIndex": 0,
  "imageField": "image_url"
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `datasetId` | integer | Yes | Dataset ID |
| `rowIndex` | integer | Yes | Row index (0-based) |
| `imageField` | string | No | Column name for images |

**Response** `200 OK`
Returns template with row data applied.

---

## POST /template/{docId}/apply-all
Apply all dataset rows, creating one page set per row.

**Request Body** `application/json`
```json
{
  "datasetId": 1,
  "rowIndexes": [0, 1, 5],
  "imageField": "embedded_image"
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `datasetId` | integer | Yes | Dataset ID |
| `rowIndexes` | array[int] | No | Specific rows (null = all) |
| `imageField` | string | No | Column name for images |

**Response** `200 OK`
Returns expanded template with pages for each row.

---

# 🖼️ Assets

## POST /asset/{docId}
Upload an image asset.

**Path Parameters**
| Parameter | Type | Description |
|-----------|------|-------------|
| `docId` | string | Document ID |

**Request**
```
Content-Type: multipart/form-data
```

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `file` | file | Yes | Image file (PNG/JPG/SVG) |

**Response** `200 OK`
```json
{
  "assetId": "assets/logo_abc123.png"
}
```

**Errors**
| Code | Description |
|------|-------------|
| 400 | Only png/jpg/svg accepted |

---

# 📊 Datasets

## POST /dataset/preview
Fast preview of Excel file structure (no processing).

**Request**
```
Content-Type: multipart/form-data
```

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `file` | file | Yes | Excel file (.xlsx/.xlsm) |
| `doc_id` | string | Yes | Target document ID |

**Response** `200 OK`
```json
{
  "tempId": "abc123",
  "fields": ["Category", "Product", "MRP"],
  "rows": [...],
  "totalRows": 150
}
```

---

## POST /dataset/finalize
Finalize dataset import with selected rows.

**Request Body** `application/json`
```json
{
  "tempId": "abc123",
  "docId": "550e8400...",
  "name": "My Dataset",
  "selectedIndices": [0, 1, 2, 5, 10]
}
```

**Response** `200 OK`
```json
{
  "datasetId": 1,
  "fields": ["Category", "Product", "MRP"],
  "rows": 5
}
```

---

## POST /dataset/{docId}
Full dataset upload (legacy, slower for large files).

**Path Parameters**
| Parameter | Type | Description |
|-----------|------|-------------|
| `docId` | string | Document ID |

**Query Parameters**
| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `name` | string | "excel-import" | Dataset name |

**Request**
```
Content-Type: multipart/form-data
```

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `file` | file | Yes | Excel file |

**Response** `200 OK`
```json
{
  "datasetId": 1,
  "fields": ["Category", "Product", "Price"],
  "rows": 100
}
```

---

## GET /dataset
List all datasets.

**Query Parameters**
| Parameter | Type | Description |
|-----------|------|-------------|
| `doc_id` | string | Filter by document (optional) |

**Response** `200 OK`
```json
{
  "datasets": [
    {
      "id": 1,
      "docId": "550e8400...",
      "name": "Product Master",
      "createdAt": 1706889600.0
    }
  ]
}
```

---

## GET /dataset/{datasetId}
Get dataset details with all rows.

**Path Parameters**
| Parameter | Type | Description |
|-----------|------|-------------|
| `datasetId` | integer | Dataset ID |

**Response** `200 OK`
```json
{
  "id": 1,
  "docId": "550e8400...",
  "name": "Product Master",
  "fields": ["Category", "Product", "MRP"],
  "rows": [
    {"Category": "Sanitary", "Product": "WC Pan", "MRP": "5999"},
    ...
  ]
}
```

---

## DELETE /dataset/{datasetId}/row/{rowIndex}
Delete a specific row from dataset.

**Path Parameters**
| Parameter | Type | Description |
|-----------|------|-------------|
| `datasetId` | integer | Dataset ID |
| `rowIndex` | integer | Row index (0-based) |

**Response** `200 OK`
```json
{
  "status": "ok",
  "rows": 99
}
```

---

# 📘 Catalogue Generation

## POST /catalogue/hierarchy
Preview category hierarchy from Excel.

**Request**
```
Content-Type: multipart/form-data
```

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `file` | file | Yes | Excel file |

**Query Parameters**
| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `sheet_name` | string | "Master" | Sheet to parse |

**Response** `200 OK`
```json
{
  "tempId": "abc123",
  "hierarchy": {
    "source_file": "Master.xlsx",
    "total_categories": 5,
    "total_subcategories": 20,
    "total_products": 150,
    "categories": [
      {
        "name": "Sanitaryware",
        "subcategories": [
          {"name": "WC Pans", "product_count": 25}
        ]
      }
    ]
  },
  "message": "Found 5 categories, 150 products"
}
```

---

## POST /catalogue/template
Generate editable template from Excel (loads into editor).

**Request**
```
Content-Type: multipart/form-data
```

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `file` | file | Yes | Excel file |

**Query Parameters**
| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `include_landing` | boolean | true | Include category landing page |
| `include_listing` | boolean | true | Include product listing pages |
| `include_details` | boolean | true | Include product detail pages |
| `products_per_page` | integer | 6 | Products per listing page |
| `sheet_name` | string | "Master" | Sheet to parse |

**Response** `200 OK`
Returns full Template object (same structure as `/parse`).

---

## POST /catalogue/generate
Generate PDF directly from Excel (no editing).

**Same parameters as `/catalogue/template`**

**Response** `200 OK`
```
Content-Type: application/pdf
Content-Disposition: attachment; filename="catalogue_Master.pdf"
```

Returns binary PDF file.

---

# 📤 Export

## POST /export/{docId}
Export document to PDF.

**Path Parameters**
| Parameter | Type | Description |
|-----------|------|-------------|
| `docId` | string | Document ID |

**Request Body** `application/json` (optional)
```json
{
  "tpl": { ... },
  "selectedPages": [0, 1, 2],
  "datasetId": 1,
  "rows": [0, 5, 10]
}
```

| Field | Type | Description |
|-------|------|-------------|
| `tpl` | object | Full template (overrides saved) |
| `selectedPages` | array[int] | Export only these pages |
| `datasetId` | integer | Generate per-row copies |
| `rows` | array[int] | Specific row indices for dataset |

**Response** `200 OK`
```
Content-Type: application/pdf
Content-Disposition: attachment; filename="{docId}.pdf"
```

Returns binary PDF file.

---

# 🔧 Utility

## GET /fields/{docId}
Extract normalized text fields from template.

**Path Parameters**
| Parameter | Type | Description |
|-----------|------|-------------|
| `docId` | string | Document ID |

**Response** `200 OK`
```json
{
  "docId": "550e8400...",
  "fields": ["product_title", "price", "description", "sku"]
}
```

---

# 📁 Static Files

## GET /data/{docId}/{path}
Serve static assets (backgrounds, images).

**Examples**
```
GET /data/550e8400/bg/page_0.png      → Page background
GET /data/550e8400/assets/logo.png    → Uploaded asset
GET /data/550e8400/template.json      → Saved template
```

---

# Data Models

## Template
```json
{
  "docId": "string",
  "pages": [PageModel]
}
```

## PageModel
```json
{
  "pageIndex": 0,
  "width": 595.0,
  "height": 842.0,
  "bg": "bg/page_0.png",
  "items": [ItemModel]
}
```

## ItemModel
```json
{
  "id": "string",
  "type": "text | image",
  "x": 0.0,
  "y": 0.0,
  "w": 100.0,
  "h": 50.0,
  "rotation": 0.0,
  "layer": 0,
  "visible": true,
  "content": "string (text only)",
  "fontFamily": "Helvetica",
  "fontSize": 12,
  "color": "#000000",
  "assetId": "string (image only)"
}
```

---

# Error Responses

All errors follow this format:
```json
{
  "detail": "Error message here"
}
```

| HTTP Code | Meaning |
|-----------|---------|
| 400 | Bad Request (invalid input) |
| 404 | Not Found (resource doesn't exist) |
| 500 | Internal Server Error |
