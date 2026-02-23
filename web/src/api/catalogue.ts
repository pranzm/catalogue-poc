/**
 * ═══════════════════════════════════════════════════════════════════════
 * api/catalogue.ts — Catalogue Generation API Client
 * ═══════════════════════════════════════════════════════════════════════
 * Frontend API functions for the "Generate Catalogue" wizard
 * (CatalogueGenerator.tsx). These functions handle:
 *
 *   1. Previewing the category hierarchy from an Excel file
 *   2. Generating a full catalogue PDF from Excel data
 *   3. Creating an editable template (JSON) from Excel data
 *
 * Workflow:
 *   Upload Excel → Preview hierarchy → Configure options →
 *     → Generate PDF (direct download) OR
 *     → Create Template (opens in canvas editor for editing)
 *
 * These functions call the corresponding backend endpoints defined in:
 *   app/app/routers/datasets.py (catalogue section)
 *
 * OWNER: pranz.m(pranjalMedhi)
 * ═══════════════════════════════════════════════════════════════════════
 */

import axios from 'axios'

// ── TypeScript Interfaces ───────────────────────────────────────────────

/** Summary of the parsed Excel hierarchy (category → subcategory → product tree) */
export interface HierarchySummary {
    source_file: string                 // Original Excel filename
    total_categories: number            // Number of top-level categories
    total_subcategories: number         // Total subcategories across all categories
    total_products: number              // Total product count
    categories: Array<{                 // Category tree structure
        name: string
        subcategories: Array<{
            name: string
            product_count: number
        }>
    }>
}

/** Response from the hierarchy preview endpoint */
export interface HierarchyResponse {
    tempId: string                      // UUID for the temp Excel file (reused later)
    hierarchy: HierarchySummary         // The parsed category tree
    message: string                     // Human-readable summary message
}

/** Options for controlling which pages to generate in the catalogue */
export interface GenerateCatalogueOptions {
    includeLanding: boolean             // Generate a landing page with category overview?
    includeListing: boolean             // Generate listing pages (product grids)?
    includeDetails: boolean             // Generate detail pages (one per product)?
    productsPerPage: number             // Products per listing page (default: 6)
    sheetName: string                   // Excel sheet name to parse (default: "Master")
}

// ── API Functions ───────────────────────────────────────────────────────

/**
 * Step 1: Upload Excel and preview the category hierarchy.
 * Does not save anything — just parses and returns the tree structure.
 *
 * Calls: POST /api/catalogue/hierarchy
 * Returns: { tempId, hierarchy, message }
 */
export async function previewCatalogueHierarchy(file: File, sheetName: string = 'Master'): Promise<HierarchyResponse> {
    const form = new FormData()
    form.append('file', file)
    const res = await axios.post(`/api/catalogue/hierarchy?sheet_name=${encodeURIComponent(sheetName)}`, form, {
        headers: { 'Content-Type': 'multipart/form-data' }
    })
    return res.data
}

/**
 * Generate a complete catalogue PDF from an Excel file (direct download).
 * Creates landing + listing + detail pages and renders as PDF.
 *
 * Calls: POST /api/catalogue/generate
 * Returns: PDF binary as Blob
 */
export async function generateCataloguePdf(
    file: File,
    options: GenerateCatalogueOptions
): Promise<Blob> {
    const form = new FormData()
    form.append('file', file)

    // Build query parameters from options
    const params = new URLSearchParams({
        include_landing: options.includeLanding.toString(),
        include_listing: options.includeListing.toString(),
        include_details: options.includeDetails.toString(),
        products_per_page: options.productsPerPage.toString(),
        sheet_name: options.sheetName
    })

    const res = await axios.post(`/api/catalogue/generate?${params.toString()}`, form, {
        headers: { 'Content-Type': 'multipart/form-data' },
        responseType: 'blob'             // Important: receive as binary blob
    })

    return res.data
}

/**
 * Generate an editable template (JSON) from an Excel file.
 * The template opens in the canvas editor for manual editing.
 *
 * Calls: POST /api/catalogue/template
 * Returns: Template JSON (docId, pages, items)
 */
export async function createCatalogueTemplate(
    file: File,
    options: GenerateCatalogueOptions
): Promise<any> {
    const form = new FormData()
    form.append('file', file)

    const params = new URLSearchParams({
        include_landing: options.includeLanding.toString(),
        include_listing: options.includeListing.toString(),
        include_details: options.includeDetails.toString(),
        products_per_page: options.productsPerPage.toString(),
        sheet_name: options.sheetName
    })

    const res = await axios.post(`/api/catalogue/template?${params.toString()}`, form, {
        headers: { 'Content-Type': 'multipart/form-data' }
    })

    return res.data
}

/**
 * Faster variant: generate template using the temp Excel file saved during
 * the hierarchy preview step. Avoids re-uploading the file.
 *
 * Calls: POST /api/catalogue/template-from-preview/{tempId}
 * Returns: Template JSON (docId, pages, items)
 */
export async function createCatalogueTemplateFromPreview(
    tempId: string,
    options: GenerateCatalogueOptions
): Promise<any> {
    const params = new URLSearchParams({
        include_landing: options.includeLanding.toString(),
        include_listing: options.includeListing.toString(),
        include_details: options.includeDetails.toString(),
        products_per_page: options.productsPerPage.toString(),
        sheet_name: options.sheetName
    })

    const res = await axios.post(`/api/catalogue/template-from-preview/${encodeURIComponent(tempId)}?${params.toString()}`)
    return res.data
}

// ── Utility Functions ───────────────────────────────────────────────────

/**
 * Trigger a browser download for a Blob (used for PDF downloads).
 * Creates a temporary <a> element, triggers click, then cleans up.
 *
 * @param blob - The binary data to download
 * @param filename - The suggested filename for the download
 */
export function downloadBlob(blob: Blob, filename: string) {
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = filename
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
    URL.revokeObjectURL(url)       // Free memory used by the object URL
}
