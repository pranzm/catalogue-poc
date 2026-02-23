/**
 * ═══════════════════════════════════════════════════════════════════════
 * api/export.ts — PDF Export API Client
 * ═══════════════════════════════════════════════════════════════════════
 * Frontend API function for generating and downloading PDF files.
 * Sends the current editor state (template) to the backend, which
 * renders it into a PDF using reportlab and returns the binary data.
 *
 * Supports two export modes:
 *   1. Simple Export: just the template as-is
 *   2. Dataset Export: template + dataset rows → one page per row
 *
 * These functions call the corresponding backend endpoints defined in:
 *   app/app/routers/export.py
 *
 * OWNER: pranz.m(pranjalMedhi)
 * ═══════════════════════════════════════════════════════════════════════
 */

/**
 * Export the current template state as a downloadable PDF.
 *
 * Flow:
 *   1. POST the template JSON (+ optional dataset/page selection) to the backend
 *   2. Backend renders the PDF using reportlab
 *   3. Receive the PDF as a binary blob
 *   4. Create a browser download link and trigger the download
 *
 * @param docId - Document ID for the export URL path
 * @param tpl - The full template state from the Zustand store
 * @param opts - Optional export options:
 *   - selectedPages: array of page indices to export (undefined = all)
 *   - datasetId: if provided, merge dataset rows into the template
 *   - rows: specific row indices to include from the dataset
 *
 * Calls: POST /api/export/{docId}
 * Returns: Downloads a PDF file named "{docId}.pdf"
 */
const AUTH_TOKEN_KEY = "catalogue_auth_token";

export async function exportPdf(
  docId: string,
  tpl: any,
  opts?: { selectedPages?: number[]; datasetId?: number; rows?: number[] }
) {
  // Build the JSON payload with the template and options
  const body: Record<string, any> = { tpl };
  if (opts?.selectedPages) body.selectedPages = opts.selectedPages;
  if (opts?.datasetId) body.datasetId = opts.datasetId;
  if (opts?.rows) body.rows = opts.rows;

  // Send to the backend export endpoint
  const token = localStorage.getItem(AUTH_TOKEN_KEY);
  const res = await fetch(`/api/export/${docId}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify(body),
  });

  // Bail if the backend returned an error
  if (!res.ok) throw new Error("Export failed");

  // Convert the response to a binary blob and trigger a download
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);

  // Create a temporary <a> element to trigger the browser download
  const a = document.createElement("a");
  a.href = url;
  a.download = `${docId}.pdf`;  // Default filename for the download
  a.click();

  // Clean up the temporary object URL to free memory
  URL.revokeObjectURL(url);
}
