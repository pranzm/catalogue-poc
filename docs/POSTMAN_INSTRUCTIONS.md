# Postman Collection Guide

A Postman collection is included in this repository to help you test and explore the Catalogue Studio API.

## 1. Import
1. Open [Postman](https://www.postman.com/downloads/).
2. Click **Import** in the top-left corner.
3. Drag and drop the file `docs/catalogue_api.postman_collection.json` (or select it manually).

## 2. Configuration
The collection uses a variable `docId` to chain requests.
*   **Environment**: You don't strict need an environment, but you can set a global variable `docId` if you want to reuse it manually.
*   **Base URL**: Defaults to `http://localhost:8000`.

## 3. Recommended Workflows

### A. PDF to Editor Flow
1.  **Upload PDF**: Select a PDF file in the `Body` > `form-data` tab for the `pdf` key. Send request.
2.  Copy the `docId` from the response (e.g., `550e8400-e29b...`).
3.  **Parse PDF**: Update the URL path with the pasted `docId`. Send request.
4.  **Get Template**: Use the same `docId`. Returns the JSON structure used by the frontend.

### B. Excel Catalogue Generation Flow
1.  **Generate Catalogue Template**:
    *   Go to `Body` > `form-data`.
    *   Select your Excel Master File for the `file` key.
    *   Adjust params like `include_landing` (true/false) or `products_per_page`.
    *   Send request.
    *   Response contains the full generated template and a new `docId`.

### C. Export
1.  **Export PDF**:
    *   Use the `docId` from previous steps.
    *   The body expects the full `tpl` JSON object (which you can get from "Get Template").
    *   Send request to receive the PDF binary.
