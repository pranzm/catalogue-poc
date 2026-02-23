/**
 * ═══════════════════════════════════════════════════════════════════════
 * api/dataset.ts — Dataset API Client
 * ═══════════════════════════════════════════════════════════════════════
 * Frontend API functions for managing Excel datasets (upload, preview,
 * selective import, retrieval, and row deletion).
 *
 * Implements the two-phase import flow:
 *   1. uploadDatasetPreview() → fast preview (no images)
 *   2. finalizeDataset()     → full import with image extraction
 *
 * These functions call the corresponding backend endpoints defined in:
 *   app/app/routers/datasets.py
 *
 * OWNER: pranz.m(pranjalMedhi)
 * ═══════════════════════════════════════════════════════════════════════
 */

/** Base URL for all API requests (proxied by Vite in dev mode) */
const API = "";
const AUTH_TOKEN_KEY = "catalogue_auth_token";

function authHeaders(extra?: Record<string, string>) {
  const token = localStorage.getItem(AUTH_TOKEN_KEY);
  return {
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(extra || {}),
  };
}

async function jsonOrThrow(res: Response) {
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail = typeof data?.detail === "string" ? data.detail : "Request failed";
    throw new Error(detail);
  }
  return data;
}

/**
 * Phase 1: Preview an Excel file (fast, no image extraction).
 * Returns the parsed rows for user selection in DatasetSelector.
 *
 * Calls: POST /api/dataset/preview?doc_id={docId}
 * Returns: { tempId, fields, rows, totalRows }
 */
export async function uploadDatasetPreview(docId: string, file: File) {
  const form = new FormData();
  form.append("file", file);
  const res = await fetch(`${API}/api/dataset/preview?doc_id=${docId}`, {
    method: "POST",
    headers: authHeaders(),
    body: form,
  });
  return jsonOrThrow(res);
}

/**
 * Phase 2: Finalize the import with selected row indices.
 * Re-parses the Excel file with full image extraction (slower).
 * Saves the dataset to SQLite for future access.
 *
 * Calls: POST /api/dataset/finalize
 * Returns: { datasetId, fields, rows (count) }
 */
async function _finalizeDatasetInternal(
  tempId: string,
  docId: string,
  selectedIndices: number[],
  name: string = "excel-import"
) {
  const res = await fetch(`${API}/api/dataset/finalize`, {
    method: "POST",
    headers: authHeaders({ "Content-Type": "application/json" }),
    body: JSON.stringify({ tempId, docId, name, selectedIndices }),
  });
  return jsonOrThrow(res);
}

// Current app call signature: (docId, tempId, selectedIndices, name)
export async function finalizeDataset(
  docId: string,
  tempId: string,
  selectedIndices: number[],
  name: string = "excel-import"
) {
  return _finalizeDatasetInternal(tempId, docId, selectedIndices, name);
}

/**
 * Fetch a specific dataset by ID (fields + all rows).
 *
 * Calls: GET /api/dataset/{datasetId}
 * Returns: { id, docId, name, fields, rows }
 */
export async function fetchDataset(datasetId: number) {
  const res = await fetch(`${API}/api/dataset/${datasetId}`, {
    headers: authHeaders(),
  });
  return jsonOrThrow(res);
}

/**
 * List all saved datasets, optionally filtered by document ID.
 *
 * Calls: GET /api/dataset?doc_id={docId}
 * Returns: { datasets: [{ id, docId, name, rowCount, createdAt }] }
 */
export async function listDatasets(docId?: string) {
  const qs = docId ? `?doc_id=${docId}` : "";
  const res = await fetch(`${API}/api/dataset${qs}`, {
    headers: authHeaders(),
  });
  return jsonOrThrow(res);
}

/**
 * Delete a single row from a dataset by index.
 * Used by the DatasetManager component.
 *
 * Calls: DELETE /api/dataset/{datasetId}/row/{rowIndex}
 * Returns: { status: "ok", rows: <remaining count> }
 */
export async function deleteDatasetRow(datasetId: number, rowIndex: number) {
  const res = await fetch(`${API}/api/dataset/${datasetId}/row/${rowIndex}`, {
    method: "DELETE",
    headers: authHeaders(),
  });
  return jsonOrThrow(res);
}

// Backward-compatible alias used by App.tsx
export const previewDataset = uploadDatasetPreview;
