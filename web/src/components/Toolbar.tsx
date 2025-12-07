import { useEditor } from '../store/useEditor'
import { exportPdf } from '../api/export'

export default function Toolbar() {
  const { docId, pages, currentPage, setCurrentPage, zoom, setZoom, selectedPages } = useEditor()
  const total = pages.length

  const onExportSelected = async () => {
    if (!docId) return
    const pagesToExport = selectedPages.length ? selectedPages : [currentPage]
    await exportPdf(docId, { docId, pages }, pagesToExport)
  }

  const onExportAll = async () => {
    if (!docId) return
    await exportPdf(docId, { docId, pages })
  }

  return (
    <div style={{
      height: 56, display: 'flex', alignItems: 'center', justifyContent: 'space-between',
      padding: '0 16px', borderBottom: '1px solid #e6e7eb', background: '#fff',
      position: 'sticky', top: 0, zIndex: 10
    }}>
      <div style={{ fontWeight: 700 }}>Catalogue Editor</div>

      <div style={{ display: 'flex', gap: 10, alignItems: 'center' }}>
        <button className="btn" onClick={() => setZoom(zoom - 0.1)}>Zoom −</button>
        <input
          type="range" min="0.25" max="3" step="0.05"
          value={zoom}
          onChange={(e) => setZoom(parseFloat(e.target.value))}
          style={{ width: 160 }}
        />
        <div style={{ minWidth: 64, textAlign: 'center' }}>{Math.round(zoom * 100)}%</div>
        <button className="btn" onClick={() => setZoom(1)}>Fit</button>
        <button className="btn" onClick={() => setZoom(1.5)}>Reset 150%</button>

        <div style={{ width: 1, height: 24, background: '#e6e7eb' }} />

        <button className="btn" disabled={!total || currentPage <= 0} onClick={() => setCurrentPage(currentPage - 1)}>Prev</button>
        <div style={{ minWidth: 130, textAlign: 'center' }}>Page {total ? currentPage + 1 : 0} / {total || 0}</div>
        <button className="btn" disabled={!total || currentPage >= total - 1} onClick={() => setCurrentPage(currentPage + 1)}>Next</button>

        <div style={{ width: 1, height: 24, background: '#e6e7eb' }} />

        <button className="btn" disabled={!docId} onClick={onExportSelected}>
          Export Selected / Current
        </button>
        <button className="btn primary" disabled={!docId} onClick={onExportAll}>
          Export All
        </button>
      </div>
    </div>
  )
}
