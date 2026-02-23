/**
 * ═══════════════════════════════════════════════════════════════════════
 * api/templates.ts — Template API Client
 * ═══════════════════════════════════════════════════════════════════════
 * Frontend API functions for managing templates (listing, fetching,
 * and applying dataset rows to templates).
 *
 * These functions call the corresponding backend endpoints defined in:
 *   app/app/routers/templates.py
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
 * Fetch the list of all available templates (built-in + user-saved).
 *
 * Calls: GET /api/templates
 * Returns: { templates: [{ docId, name, updatedAt }] }
 */
export async function fetchTemplates() {
  const res = await fetch(`${API}/api/templates`, {
    headers: authHeaders(),
  });
  const data = await jsonOrThrow(res);
  return Array.isArray(data) ? data : (data.templates || []);
}

/**
 * Fetch a specific template by its document ID.
 *
 * Calls: GET /api/templates/{docId}
 * Returns: { docId, template: { docId, pages: [...] } }
 */
export async function fetchTemplate(docId: string) {
  const res = await fetch(`${API}/api/templates/${docId}`, {
    headers: authHeaders(),
  });
  const data = await jsonOrThrow(res);
  return data?.template || data;
}

/**
 * Apply a single dataset row to a template.
 * Replaces text items whose IDs match column names with that row's values.
 *
 * Calls: POST /api/template/{docId}/apply-row
 *
 * @param docId - Template to apply to ("starter", "modern", or a custom docId)
 * @param datasetId - ID of the dataset in SQLite
 * @param rowIndex - Which row (0-based) to apply
 * @param imageField - Optional column name for image source
 */
export async function applyDatasetRow(docId: string, datasetId: number, rowIndex: number, imageField?: string) {
  const res = await fetch(`${API}/api/template/${docId}/apply-row`, {
    method: "POST",
    headers: authHeaders({ "Content-Type": "application/json" }),
    body: JSON.stringify({ datasetId, rowIndex, imageField }),
  });
  return jsonOrThrow(res);
}

/**
 * Apply ALL dataset rows to a template, generating one page per row.
 * For the "starter" template, multiple rows are packed per page.
 *
 * Calls: POST /api/template/{docId}/apply-all
 *
 * @param docId - Template to duplicate and fill
 * @param datasetId - ID of the dataset in SQLite
 * @param rowIndexes - Optional specific row indices to include
 * @param imageField - Optional column name for image source
 */
export async function applyAllRows(docId: string, datasetId: number, rowIndexes?: number[], imageField?: string) {
  const res = await fetch(`${API}/api/template/${docId}/apply-all`, {
    method: "POST",
    headers: authHeaders({ "Content-Type": "application/json" }),
    body: JSON.stringify({ datasetId, rowIndexes, imageField }),
  });
  return jsonOrThrow(res);
}

// Backward-compatible names used by App.tsx
export const applyTemplateRow = applyDatasetRow;
export const applyTemplateAll = applyAllRows;
