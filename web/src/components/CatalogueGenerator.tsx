/**
 * ╔══════════════════════════════════════════════════════════════════════════════╗
 * ║                      CATALOGUE GENERATOR WIZARD                              ║
 * ╠══════════════════════════════════════════════════════════════════════════════╣
 * ║ A multi-step modal for generating complex catalogues from Excel data.         ║
 * ║                                                                               ║
 * ║ WORKFLOW:                                                                     ║
 * ║   Step 1: Upload Excel File                                                   ║
 * ║           - Select file & specific sheet (e.g., "Master")                     ║
 * ║   Step 2: Data Analysis & Preview                                             ║
 * ║           - Backend parses hierarchy (Cat -> Subcat -> Prod)                  ║
 * ║           - Frontend displays summary counts and tree structure               ║
 * ║   Step 3: Configuration & Generation                                          ║
 * ║           - Toggle landing/listing/detail page types                          ║
 * ║           - Set products-per-page for listing pages                           ║
 * ║           - Execute generation command to backend                              ║
 * ║                                                                               ║
 * ║ OWNER: pranz.m(pranjalMedhi)                                                ║
 * ║ OUTPUT:                                                                       ║
 * ║   A complete multi-page Template model loaded into the editor.                ║
 * ╚══════════════════════════════════════════════════════════════════════════════╝
 */
import { useState, useRef } from 'react'
import {
  previewCatalogueHierarchy,
  createCatalogueTemplate,
  createCatalogueTemplateFromPreview,
} from '../api/catalogue'
import { useEditor } from '../store/useEditor'
import type { HierarchySummary } from '../api/catalogue'

interface CatalogueGeneratorProps {
  onClose?: () => void
}

export default function CatalogueGenerator({ onClose }: CatalogueGeneratorProps) {
  const { setPages, setDocId } = useEditor()
  const fileInputRef = useRef<HTMLInputElement>(null)
  const [file, setFile] = useState<File | null>(null)
  const [sheetName, setSheetName] = useState('Master')
  const [hierarchy, setHierarchy] = useState<HierarchySummary | null>(null)
  const [previewTempId, setPreviewTempId] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)
  const [generating, setGenerating] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState<string | null>(null)

  // Generation options
  const [includeLanding, setIncludeLanding] = useState(true)
  const [includeListing, setIncludeListing] = useState(true)
  const [includeDetails, setIncludeDetails] = useState(true)
  const [productsPerPage, setProductsPerPage] = useState(6)

  const handleFileSelect = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const selectedFile = e.target.files?.[0]
    if (!selectedFile) return

    setFile(selectedFile)
    setHierarchy(null)
    setPreviewTempId(null)
    setError(null)
    setSuccess(null)
    setLoading(true)

    try {
      const res = await previewCatalogueHierarchy(selectedFile, sheetName)
      setHierarchy(res.hierarchy)
      setPreviewTempId(res.tempId)
      setSuccess(res.message)
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : 'Failed to parse Excel file'
      setError(message)
    } finally {
      setLoading(false)
    }
  }

  const handleGenerate = async () => {
    if (!file) return

    setGenerating(true)
    setError(null)
    setSuccess(null)

    try {
      const options = {
        includeLanding,
        includeListing,
        includeDetails,
        productsPerPage,
        sheetName
      }
      const template = previewTempId
        ? await createCatalogueTemplateFromPreview(previewTempId, options)
        : await createCatalogueTemplate(file, options)

      // Load into editor
      setDocId(template.docId)
      setPages(template.pages)

      setSuccess(`Template generated! Loaded ${template.pages.length} pages.`)

      // Close automatically
      if (onClose) onClose()
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : 'Failed to generate catalogue'
      setError(message)
    } finally {
      setGenerating(false)
    }
  }

  const estimatedPages = hierarchy ? (
    (includeLanding ? 1 : 0) +
    (includeListing ? hierarchy.total_subcategories : 0) +
    (includeDetails ? hierarchy.total_products : 0)
  ) : 0

  return (
    <div className="catalogue-generator-overlay">
      <div className="catalogue-generator-modal">
        <div className="cg-header">
          <h2>Generate Catalogue</h2>
          {onClose && (
            <button className="cg-close" onClick={onClose} title="Close modal">×</button>
          )}
        </div>

        <div className="cg-content">
          {/* Step 1: Upload Excel */}
          <div className="cg-section">
            <div className="cg-section-header">
              <span className="cg-step">1</span>
              Upload Excel File
            </div>
            <input
              ref={fileInputRef}
              type="file"
              accept=".xlsx,.xlsm"
              onChange={handleFileSelect}
              style={{ display: 'none' }}
            />
            <div className="cg-upload-row">
              <button
                className="cg-upload-btn"
                onClick={() => fileInputRef.current?.click()}
                disabled={loading}
                title="Select Excel file from your computer"
              >
                {file ? '📄 ' + file.name : 'Choose Excel File'}
              </button>
              <input
                type="text"
                placeholder="Sheet name"
                value={sheetName}
                onChange={(e) => setSheetName(e.target.value)}
                className="cg-sheet-input"
                title="Name of the sheet containing product data (default: Master)"
              />
            </div>
            {loading && <div className="cg-loading">Analyzing file...</div>}
          </div>

          {/* Step 2: Hierarchy Preview */}
          {hierarchy && (
            <div className="cg-section">
              <div className="cg-section-header">
                <span className="cg-step">2</span>
                Data Preview
              </div>
              <div className="cg-hierarchy">
                <div className="cg-stats">
                  <div className="cg-stat">
                    <span className="cg-stat-value">{hierarchy.total_categories}</span>
                    <span className="cg-stat-label">Categories</span>
                  </div>
                  <div className="cg-stat">
                    <span className="cg-stat-value">{hierarchy.total_subcategories}</span>
                    <span className="cg-stat-label">Subcategories</span>
                  </div>
                  <div className="cg-stat">
                    <span className="cg-stat-value">{hierarchy.total_products}</span>
                    <span className="cg-stat-label">Products</span>
                  </div>
                </div>
                <div className="cg-tree">
                  {hierarchy.categories.map((cat, i) => (
                    <div key={i} className="cg-category">
                      <div className="cg-cat-name">📁 {cat.name}</div>
                      <div className="cg-subcats">
                        {cat.subcategories.map((sub, j) => (
                          <div key={j} className="cg-subcat">
                            📂 {sub.name} <span className="cg-count">({sub.product_count})</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* Step 3: Options */}
          {hierarchy && (
            <div className="cg-section">
              <div className="cg-section-header">
                <span className="cg-step">3</span>
                Page Options
              </div>
              <div className="cg-options">
                <label className="cg-option" title="Overview page with all categories listed">
                  <input
                    type="checkbox"
                    checked={includeLanding}
                    onChange={(e) => setIncludeLanding(e.target.checked)}
                  />
                  <span>Category Landing Page</span>
                </label>
                <label className="cg-option" title="Grid of products grouped by subcategory">
                  <input
                    type="checkbox"
                    checked={includeListing}
                    onChange={(e) => setIncludeListing(e.target.checked)}
                  />
                  <span>Product Listing Pages</span>
                </label>
                <label className="cg-option" title="Full specification page for every product">
                  <input
                    type="checkbox"
                    checked={includeDetails}
                    onChange={(e) => setIncludeDetails(e.target.checked)}
                  />
                  <span>Product Detail Pages</span>
                </label>
                <div className="cg-option-inline">
                  <label>Products per listing page:</label>
                  <select
                    value={productsPerPage}
                    onChange={(e) => setProductsPerPage(Number(e.target.value))}
                    title="Number of products to show per listing page"
                  >
                    <option value={4}>4</option>
                    <option value={6}>6</option>
                    <option value={9}>9</option>
                    <option value={12}>12</option>
                  </select>
                </div>
              </div>
              <div className="cg-estimate">
                Estimated pages: <strong>{estimatedPages}</strong>
              </div>
            </div>
          )}

          {/* Messages */}
          {error && <div className="cg-error">{error}</div>}
          {success && <div className="cg-success">{success}</div>}

          {/* Loading Overlay */}
          {generating && (
            <div className="cg-loading-overlay">
              <div className="cg-spinner"></div>
              <div className="cg-loading-text">Generating template...</div>
              <div className="cg-loading-sub">This may take a minute for large files with many images.</div>
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="cg-footer">
          {onClose && (
            <button className="cg-btn-secondary" onClick={onClose} title="Close without generating">
              Cancel
            </button>
          )}
          <button
            className="cg-btn-primary"
            onClick={handleGenerate}
            disabled={!hierarchy || generating}
            title="Process Excel and generate editable template"
          >
            {generating ? 'Generating...' : '📝 Create & Edit Template'}
          </button>
        </div>
      </div>

      <style>{`
        .catalogue-generator-overlay {
          position: fixed;
          inset: 0;
          background: rgba(0, 0, 0, 0.7);
          display: flex;
          align-items: center;
          justify-content: center;
          z-index: 1000;
        }
        .catalogue-generator-modal {
          background: #1e293b;
          border-radius: 12px;
          width: 90%;
          max-width: 600px;
          max-height: 85vh;
          display: flex;
          flex-direction: column;
          box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.5);
        }
        .cg-header {
          display: flex;
          justify-content: space-between;
          align-items: center;
          padding: 20px 24px;
          border-bottom: 1px solid #334155;
        }
        .cg-header h2 {
          margin: 0;
          font-size: 20px;
          color: #f1f5f9;
        }
        .cg-close {
          background: none;
          border: none;
          font-size: 28px;
          color: #94a3b8;
          cursor: pointer;
        }
        .cg-close:hover { color: #f1f5f9; }
        
        .cg-content {
          flex: 1;
          overflow-y: auto;
          padding: 24px;
        }
        .cg-section {
          margin-bottom: 24px;
        }
        .cg-section-header {
          display: flex;
          align-items: center;
          gap: 12px;
          font-size: 14px;
          font-weight: 600;
          color: #e2e8f0;
          margin-bottom: 12px;
        }
        .cg-step {
          width: 24px;
          height: 24px;
          background: #3b82f6;
          border-radius: 50%;
          display: flex;
          align-items: center;
          justify-content: center;
          font-size: 12px;
          color: white;
        }
        
        .cg-upload-row {
          display: flex;
          gap: 8px;
        }
        .cg-upload-btn {
          flex: 1;
          padding: 12px 16px;
          background: #0f172a;
          border: 2px dashed #475569;
          border-radius: 8px;
          color: #cbd5e1;
          cursor: pointer;
          font-size: 14px;
          text-align: left;
        }
        .cg-upload-btn:hover { border-color: #3b82f6; }
        .cg-sheet-input {
          width: 100px;
          padding: 8px 12px;
          border: 1px solid #475569;
          border-radius: 8px;
          background: #0f172a;
          color: #e2e8f0;
          font-size: 13px;
        }
        .cg-loading {
          margin-top: 8px;
          color: #60a5fa;
          font-size: 13px;
        }
        
        .cg-hierarchy {
          background: #0f172a;
          border-radius: 8px;
          padding: 16px;
        }
        .cg-stats {
          display: flex;
          gap: 16px;
          margin-bottom: 16px;
          padding-bottom: 16px;
          border-bottom: 1px solid #334155;
        }
        .cg-stat {
          flex: 1;
          text-align: center;
        }
        .cg-stat-value {
          display: block;
          font-size: 24px;
          font-weight: 700;
          color: #3b82f6;
        }
        .cg-stat-label {
          font-size: 11px;
          color: #94a3b8;
          text-transform: uppercase;
        }
        .cg-tree {
          max-height: 200px;
          overflow-y: auto;
        }
        .cg-category {
          margin-bottom: 12px;
        }
        .cg-cat-name {
          font-weight: 600;
          color: #e2e8f0;
          margin-bottom: 4px;
        }
        .cg-subcats {
          padding-left: 20px;
        }
        .cg-subcat {
          color: #94a3b8;
          font-size: 13px;
          padding: 2px 0;
        }
        .cg-count {
          color: #64748b;
        }
        
        .cg-options {
          display: flex;
          flex-direction: column;
          gap: 12px;
        }
        .cg-option {
          display: flex;
          align-items: center;
          gap: 10px;
          color: #cbd5e1;
          cursor: pointer;
        }
        .cg-option input[type="checkbox"] {
          width: 18px;
          height: 18px;
          accent-color: #3b82f6;
        }
        .cg-option-inline {
          display: flex;
          align-items: center;
          gap: 12px;
          color: #94a3b8;
          font-size: 13px;
        }
        .cg-option-inline select {
          padding: 6px 10px;
          background: #0f172a;
          border: 1px solid #475569;
          border-radius: 6px;
          color: #e2e8f0;
        }
        .cg-estimate {
          margin-top: 16px;
          padding: 12px;
          background: #0f172a;
          border-radius: 8px;
          color: #94a3b8;
          font-size: 13px;
        }
        .cg-estimate strong {
          color: #22c55e;
        }
        
        .cg-error {
          padding: 12px;
          background: #450a0a;
          border: 1px solid #b91c1c;
          border-radius: 8px;
          color: #fca5a5;
          font-size: 13px;
        }
        .cg-success {
          padding: 12px;
          background: #052e16;
          border: 1px solid #16a34a;
          border-radius: 8px;
          color: #86efac;
          font-size: 13px;
        }
        
        .cg-footer {
          display: flex;
          justify-content: flex-end;
          gap: 12px;
          padding: 16px 24px;
          border-top: 1px solid #334155;
        }
        .cg-btn-secondary {
          padding: 10px 20px;
          background: transparent;
          border: 1px solid #475569;
          border-radius: 8px;
          color: #cbd5e1;
          cursor: pointer;
          font-size: 14px;
        }
        .cg-btn-secondary:hover { background: #334155; }
        .cg-btn-primary {
          padding: 10px 24px;
          background: #3b82f6;
          border: none;
          border-radius: 8px;
          color: white;
          cursor: pointer;
          font-size: 14px;
          font-weight: 600;
        }
        .cg-btn-primary:hover { background: #2563eb; }
        .cg-btn-primary:disabled {
          background: #475569;
          cursor: not-allowed;
        }

        .cg-loading-overlay {
          position: absolute;
          inset: 0;
          background: rgba(15, 23, 42, 0.9);
          display: flex;
          flex-direction: column;
          align-items: center;
          justify-content: center;
          z-index: 10;
          border-radius: 12px;
        }
        .cg-spinner {
          width: 48px;
          height: 48px;
          border: 4px solid #334155;
          border-top-color: #3b82f6;
          border-radius: 50%;
          animation: spin 1s linear infinite;
          margin-bottom: 16px;
        }
        .cg-loading-text {
          font-size: 16px;
          font-weight: 600;
          color: #f1f5f9;
          margin-bottom: 8px;
        }
        .cg-loading-sub {
          font-size: 13px;
          color: #94a3b8;
        }
        @keyframes spin {
          to { transform: rotate(360deg); }
        }
      `}</style>
    </div>
  )
}
