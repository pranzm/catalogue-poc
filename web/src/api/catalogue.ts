import axios from 'axios'

export interface HierarchySummary {
    source_file: string
    total_categories: number
    total_subcategories: number
    total_products: number
    categories: Array<{
        name: string
        subcategories: Array<{
            name: string
            product_count: number
        }>
    }>
}

export interface HierarchyResponse {
    tempId: string
    hierarchy: HierarchySummary
    message: string
}

export async function previewCatalogueHierarchy(file: File, sheetName: string = 'Master'): Promise<HierarchyResponse> {
    const form = new FormData()
    form.append('file', file)
    const res = await axios.post(`/api/catalogue/hierarchy?sheet_name=${encodeURIComponent(sheetName)}`, form, {
        headers: { 'Content-Type': 'multipart/form-data' }
    })
    return res.data
}

export interface GenerateCatalogueOptions {
    includeLanding: boolean
    includeListing: boolean
    includeDetails: boolean
    productsPerPage: number
    sheetName: string
}

export async function generateCataloguePdf(
    file: File,
    options: GenerateCatalogueOptions
): Promise<Blob> {
    const form = new FormData()
    form.append('file', file)

    const params = new URLSearchParams({
        include_landing: options.includeLanding.toString(),
        include_listing: options.includeListing.toString(),
        include_details: options.includeDetails.toString(),
        products_per_page: options.productsPerPage.toString(),
        sheet_name: options.sheetName
    })

    const res = await axios.post(`/api/catalogue/generate?${params.toString()}`, form, {
        headers: { 'Content-Type': 'multipart/form-data' },
        responseType: 'blob'
    })

    return res.data
}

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

export function downloadBlob(blob: Blob, filename: string) {
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = filename
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
    URL.revokeObjectURL(url)
}
