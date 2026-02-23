/**
 * ═══════════════════════════════════════════════════════════════════════
 * Toolbar.tsx — Top Navigation Bar
 * ═══════════════════════════════════════════════════════════════════════
 * Renders the main toolbar at the top of the application with:
 *   - Zoom controls (slider + buttons)
 *   - Page navigation (Prev/Next + page indicator)
 *   - Dataset toggle ("Rebuild from dataset" checkbox)
 *   - Export buttons (Export Selected/Current, Export All)
 *
 * Export Modes:
 *   - "Export Selected/Current": exports only checked pages (from PageStrip)
 *     or the current page if none are checked
 *   - "Export All": exports all pages in the document
 *   - If "Rebuild from dataset" is checked, the backend re-generates
 *     pages from the linked dataset before composing the PDF
 *
 * OWNER: pranz.m(pranjalMedhi)
 * ═══════════════════════════════════════════════════════════════════════
 */
import { useEditor } from '../store/useEditor'
import { exportPdf } from '../api/export'

export default function Toolbar() {
  const { docId, pages, currentPage, setCurrentPage, zoom, setZoom, selectedPages, datasetId, datasetName, datasetRows, useDataset, setUseDataset } = useEditor()
  const total = pages.length

  const onExportSelected = async () => {
    if (!docId) return
    const pagesToExport = selectedPages.length ? selectedPages : [currentPage]
    await exportPdf(docId, { docId, pages }, { selectedPages: pagesToExport, datasetId: useDataset ? datasetId : undefined })
  }

  const onExportAll = async () => {
    if (!docId) return
    await exportPdf(docId, { docId, pages }, { datasetId: useDataset ? datasetId : undefined })
  }

  return (
    <div style={{
      height: 56, display: 'flex', alignItems: 'center', gap: 12,
      padding: '0 16px', borderBottom: '1px solid #e6e7eb', background: '#fff',
      position: 'sticky', top: 0, zIndex: 10, overflowX: 'auto', whiteSpace: 'nowrap'
    }}>
      <div style={{ fontWeight: 700 }}>Catalogue Editor</div>

      <div style={{ display: 'flex', gap: 10, alignItems: 'center' }}>
        <button className="btn" onClick={() => setZoom(zoom - 0.1)} title="Zoom out">Zoom −</button>
        <input
          type="range" min="0.25" max="3" step="0.05"
          value={zoom}
          onChange={(e) => setZoom(parseFloat(e.target.value))}
          style={{ width: 160 }}
          title="Zoom level"
        />
        <div style={{ minWidth: 64, textAlign: 'center' }}>{Math.round(zoom * 100)}%</div>
        <button className="btn" onClick={() => setZoom(1)} title="Fit to screen width">Fit</button>
        <button className="btn" onClick={() => setZoom(1.5)} title="Reset to 150% zoom">Reset 150%</button>

        <div style={{ width: 1, height: 24, background: '#e6e7eb' }} />

        <button className="btn" disabled={!total || currentPage <= 0} onClick={() => setCurrentPage(currentPage - 1)} title="Previous page">Prev</button>
        <div style={{ minWidth: 130, textAlign: 'center' }}>Page {total ? currentPage + 1 : 0} / {total || 0}</div>
        <button className="btn" disabled={!total || currentPage >= total - 1} onClick={() => setCurrentPage(currentPage + 1)} title="Next page">Next</button>

        <div style={{ width: 1, height: 24, background: '#e6e7eb' }} />

        <div style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '0 8px', borderRadius: 999, border: '1px solid #e6e7eb', background: '#f8fafc' }}>
          <label style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 13 }} title="When enabled, export rebuilds pages from the linked dataset. Leave off to export exactly what you edited.">
            <input type="checkbox" disabled={!datasetId} checked={!!datasetId && useDataset} onChange={(e) => setUseDataset(e.target.checked)} />
            <span>Rebuild from dataset</span>
          </label>
          <div style={{ fontSize: 12, color: '#64748b' }}>
            {datasetId ? (datasetName || `Dataset #${datasetId}`) : 'No dataset'}
            {datasetRows ? ` • ${datasetRows} rows` : ''}
          </div>
        </div>

        <button className="btn" disabled={!docId} onClick={onExportSelected} title="Export only selected/current pages to PDF">
          Export Selected / Current
        </button>
        <button className="btn primary" disabled={!docId} onClick={onExportAll} title="Export all pages in document to PDF">
          Export All
        </button>
      </div>
    </div>
  )
}
