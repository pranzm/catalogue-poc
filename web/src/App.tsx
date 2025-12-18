import { useEffect, useRef, useState } from 'react'
import axios from 'axios'
import { useEditor } from './store/useEditor'
import Toolbar from './components/Toolbar'
import PageStrip from './components/PageStrip'
import PageCanvas from './components/PageCanvas'
import Inspector from './components/Inspector'
import { uploadDataset, fetchDataset } from './api/dataset'
import { applyTemplateRow, applyTemplateAll, fetchTemplate, fetchTemplates } from './api/templates'

const LOCAL_STARTER = {
  docId: 'starter',
  pages: [{
    pageIndex: 0,
    width: 800,
    height: 1100,
    bg: null,
    items: [
      { id: 'title', type: 'text', x: 60, y: 60, w: 500, h: 60, content: 'Product Title', fontFamily: 'Helvetica-Bold', fontSize: 32 },
      { id: 'subtitle', type: 'text', x: 60, y: 120, w: 480, h: 40, content: 'Tagline or subtitle', fontSize: 18, color: '#475569' },
      { id: 'image', type: 'image', x: 60, y: 180, w: 260, h: 260, assetId: null },
      { id: 'desc', type: 'text', x: 340, y: 180, w: 380, h: 200, content: 'Description goes here. Add details, materials, or highlights.', fontSize: 14 },
      { id: 'price', type: 'text', x: 340, y: 400, w: 200, h: 40, content: '$99.00', fontSize: 24, fontFamily: 'Helvetica-Bold' },
      { id: 'cta', type: 'text', x: 60, y: 470, w: 200, h: 36, content: 'SKU / CTA', fontSize: 14, color: '#2563eb' },
    ]
  }]
}

export default function App() {
  const { pages, setPages, setDocId, currentPage, setDatasetMeta, datasetId, datasetName, datasetRows, datasetFields, setDatasetFields } = useEditor()
  const [docId, setDoc] = useState<string>()
  const containerRef = useRef<HTMLDivElement>(null)
  const datasetInputRef = useRef<HTMLInputElement>(null)
  const [containerWidth, setContainerWidth] = useState(900)
  const [uploadingDataset, setUploadingDataset] = useState(false)
  const [datasetMessage, setDatasetMessage] = useState<string>()
  const [templateOptions, setTemplateOptions] = useState<{ docId: string; name: string }[]>([])
  const [loadingTemplate, setLoadingTemplate] = useState(false)
  const [rowPreviewIdx, setRowPreviewIdx] = useState<number>(0)
  const [rowPreviewMsg, setRowPreviewMsg] = useState<string>()
  const [datasetPreview, setDatasetPreview] = useState<{ fields: string[]; rows: any[] }>({ fields: [], rows: [] })
  const [applyingAll, setApplyingAll] = useState(false)
  const [imageField, setImageField] = useState<string | undefined>(undefined)

  useEffect(() => {
    const onResize = () => {
      if (!containerRef.current) return
      setContainerWidth(containerRef.current.clientWidth - 48) // padding
    }
    onResize()
    window.addEventListener('resize', onResize)
    return () => window.removeEventListener('resize', onResize)
  }, [])

  useEffect(() => {
    fetchTemplates().then((tpls) => setTemplateOptions(tpls)).catch(() => {})
    // preload starter so the canvas is never blank on first load
    hydratePages(LOCAL_STARTER, 'starter')
  }, [])

  function hydratePages(tpl: any, idFallback?: string) {
    const id = tpl?.docId || idFallback || 'unknown'
    const mapped = (tpl?.pages || []).map((p: any) => ({ ...p, docId: id }))
    setDoc(id)
    // only reset store docId if it changes
    setDocId(id)
    setPages(mapped)
  }

  async function loadTemplate(id: string) {
    setLoadingTemplate(true)
    setRowPreviewMsg(undefined)
    try {
      const tpl = id === 'starter' ? LOCAL_STARTER : await fetchTemplate(id)
      hydratePages(tpl, id)
      setDatasetMeta(null)
      setDatasetMessage(undefined)
    } catch (err: any) {
      setRowPreviewMsg(err?.response?.data?.detail || 'Failed to load template')
    } finally {
      setLoadingTemplate(false)
    }
  }

  async function onUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0]; if (!file) return
    const form = new FormData(); form.append('pdf', file)
    const up = await axios.post('/api/upload', form)
    const id = up.data.docId; setDoc(id); setDocId(id)
    await axios.post(`/api/parse/${id}`)
    const tpl = await axios.get(`/api/template/${id}`)
    const pg = tpl.data.pages.map((p: any) => ({ ...p, docId: id }))
    setPages(pg)
  }

  async function onDatasetUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0]; if (!file) return
    if (!docId) { setDatasetMessage('Upload a PDF first'); return }
    setUploadingDataset(true)
    setDatasetMessage(undefined)
    try {
      const res = await uploadDataset(docId, file, file.name)
      const ds = await fetchDataset(res.datasetId)
      setDatasetMeta({ id: res.datasetId, name: file.name, rows: ds.rows?.length || res.rows })
      setDatasetFields(ds.fields || [])
      setDatasetPreview({ fields: ds.fields || [], rows: ds.rows || [] })
      setDatasetMessage(`Dataset saved (${res.rows} rows)`)
    } catch (err: any) {
      setDatasetMessage(err?.response?.data?.detail || 'Failed to upload dataset')
    } finally {
      setUploadingDataset(false)
      e.target.value = ''
    }
  }

  function triggerDatasetSelect() {
    if (!docId) {
      setDatasetMessage('Upload a PDF first')
      return
    }
    datasetInputRef.current?.click()
  }

  async function onPreviewRow() {
    if (!docId || !datasetId) { setRowPreviewMsg('Upload PDF/template and dataset first'); return }
    setRowPreviewMsg(undefined)
    try {
      const tpl = await applyTemplateRow(docId, datasetId, rowPreviewIdx, imageField)
      hydratePages(tpl, docId)
      setRowPreviewMsg(`Row ${rowPreviewIdx} applied for editing`)
    } catch (err: any) {
      setRowPreviewMsg(err?.response?.data?.detail || 'Failed to apply row')
    }
  }

  async function onApplyAllRows() {
    if (!docId || !datasetId) { setRowPreviewMsg('Upload PDF/template and dataset first'); return }
    setApplyingAll(true)
    setRowPreviewMsg(undefined)
    try {
      const tpl = await applyTemplateAll(docId, datasetId, undefined, imageField)
      hydratePages(tpl, docId)
      setRowPreviewMsg(`All rows applied (${datasetRows ?? ''})`)
    } catch (err: any) {
      setRowPreviewMsg(err?.response?.data?.detail || 'Failed to apply all rows (may be large)')
    } finally {
      setApplyingAll(false)
    }
  }

  return (
    <div style={{ height: '100vh', display: 'grid', gridTemplateRows: '56px 1fr' }}>
      <Toolbar />
      <div style={{ display: 'grid', gridTemplateColumns: '220px 220px 1fr 280px', height: '100%' }}>
        <aside className="sidebar-dark" style={{ padding: 16 }}>
          <div style={{ fontSize: 13, fontWeight: 600, color: '#cbd5e1', marginBottom: 8 }}>Templates</div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
            <button className="file" onClick={() => loadTemplate('starter')} disabled={loadingTemplate}>Use starter</button>
            <select
              style={{ padding: 8, borderRadius: 8, border: '1px solid #475569', background: '#0f172a', color: '#e2e8f0' }}
              onChange={(e) => loadTemplate(e.target.value)}
              defaultValue=""
            >
              <option value="" disabled>Select saved template</option>
              {templateOptions.filter(t => t.docId !== 'starter').map((t) => (
                <option key={t.docId} value={t.docId}>{t.name || t.docId}</option>
              ))}
            </select>
          </div>

          <div style={{ marginTop: 14, height: 1, background: '#1e293b' }} />

          <label className="file">
            <input type="file" accept="application/pdf" onChange={onUpload} />
            <span>Choose PDF…</span>
          </label>
          {docId && <div style={{ marginTop: 12, fontSize: 12, opacity: .8 }}>{docId}</div>}
          <div style={{ marginTop: 16, fontSize: 12, opacity: .7 }}>Upload → Parse → Edit → Export</div>

          <div style={{ marginTop: 20, fontSize: 13, fontWeight: 600, color: '#cbd5e1' }}>Dataset (Excel)</div>
          <input
            ref={datasetInputRef}
            type="file"
            accept=".xlsx,.xlsm"
            style={{ display: 'none' }}
            onChange={onDatasetUpload}
            disabled={uploadingDataset}
          />
          <button
            className="file"
            style={{ marginTop: 8, borderStyle: 'dashed', borderColor: '#475569', background: 'transparent' }}
            onClick={triggerDatasetSelect}
            disabled={uploadingDataset}
          >
            {uploadingDataset ? 'Uploading…' : 'Upload .xlsx'}
          </button>
          {datasetId && (
            <div style={{ marginTop: 10, fontSize: 12, color: '#cbd5e1' }}>
              Linked dataset: <strong>{datasetName || `#${datasetId}`}</strong><br />
              Rows: {datasetRows ?? '—'}
            </div>
          )}
            {datasetMessage && <div style={{ marginTop: 8, fontSize: 12, color: '#f97316' }}>{datasetMessage}</div>}

          <div style={{ marginTop: 16, fontSize: 12, color: '#cbd5e1' }}>Preview a dataset row into the editor to tweak positions/content before exporting.</div>
          {datasetFields && datasetFields.length > 0 && (
            <div style={{ marginTop: 10 }}>
              <label style={{ fontSize: 12, color: '#cbd5e1' }}>Image column</label>
              <select
                value={imageField || ''}
                onChange={(e) => setImageField(e.target.value || undefined)}
                style={{ width: '100%', padding: 6, borderRadius: 6, border: '1px solid #475569', background: '#0f172a', color: '#e2e8f0', marginTop: 4 }}
              >
                <option value="">Auto (embedded / URL)</option>
                {datasetFields.map((f) => <option key={f} value={f}>{f}</option>)}
              </select>
            </div>
          )}
          <div style={{ marginTop: 8, display: 'flex', gap: 8, alignItems: 'center' }}>
            <input
              type="number"
              min={0}
              value={rowPreviewIdx}
              onChange={(e) => setRowPreviewIdx(Number(e.target.value))}
              style={{ width: 80, padding: 6, borderRadius: 6, border: '1px solid #475569', background: '#0f172a', color: '#e2e8f0' }}
            />
            <button className="file" onClick={onPreviewRow} disabled={!datasetId || loadingTemplate}>Apply row</button>
          </div>
          <div style={{ marginTop: 8 }}>
            <button className="file" onClick={onApplyAllRows} disabled={!datasetId || applyingAll} style={{ width: '100%', borderStyle: 'dashed' }}>
              {applyingAll ? 'Applying all…' : 'Apply all rows'}
            </button>
          </div>
          {rowPreviewMsg && <div style={{ marginTop: 6, fontSize: 12, color: '#f97316' }}>{rowPreviewMsg}</div>}

          {datasetPreview.rows.length > 0 && (
            <div style={{ marginTop: 14, fontSize: 12, color: '#cbd5e1', maxHeight: 180, overflow: 'auto', borderTop: '1px solid #1e293b', paddingTop: 10 }}>
              <div style={{ marginBottom: 6, fontWeight: 600 }}>Dataset preview</div>
              <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 11, color: '#e2e8f0' }}>
                <thead>
                  <tr>
                    <th style={{ textAlign: 'left', padding: '4px 6px', borderBottom: '1px solid #1e293b' }}>#</th>
                    {datasetPreview.fields.slice(0, 6).map((f) => (
                      <th key={f} style={{ textAlign: 'left', padding: '4px 6px', borderBottom: '1px solid #1e293b' }}>{f}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {datasetPreview.rows.slice(0, 6).map((row, idx) => (
                    <tr key={idx}>
                      <td style={{ padding: '4px 6px', borderBottom: '1px solid #1e293b' }}>{idx}</td>
                      {datasetPreview.fields.slice(0, 6).map((f) => (
                        <td key={f} style={{ padding: '4px 6px', borderBottom: '1px solid #1e293b', maxWidth: 160, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                          {row[f]}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </aside>

        <div className="thumb-panel">
          <PageStrip />
        </div>

        <main ref={containerRef} style={{ position: 'relative', zIndex: 0 }}>
          {pages.length > 0 ? (
            <PageCanvas pageModel={pages[currentPage]} containerWidth={containerRef.current?.clientWidth ?? 900} />
          ) : (
            <div style={{ height: '100%', display: 'grid', placeItems: 'center', color: '#94a3b8' }}>
              <div>Upload a catalogue PDF to begin</div>
            </div>
          )}
        </main>

        <aside style={{ borderLeft: '1px solid #e6e7eb', background: '#fff', zIndex: 1 }}>
          <Inspector />
        </aside>
      </div>
    </div>
  )
}
