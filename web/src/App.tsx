/**
 * ╔══════════════════════════════════════════════════════════════════════════════╗
 * ║                    CATALOGUE STUDIO - MAIN APPLICATION                        ║
 * ╠══════════════════════════════════════════════════════════════════════════════╣
 * ║ This is the root React component that orchestrates the entire UI.            ║
 * ║                                                                               ║
 * ║ LAYOUT STRUCTURE:                                                            ║
 * ║   ┌───────────────────────────────────────────────────────────────────────┐  ║
 * ║   │                           Toolbar                                     │  ║
 * ║   ├───────────┬───────────┬─────────────────────────────┬─────────────────┤  ║
 * ║   │ Sidebar   │ PageStrip │      PageCanvas             │   Inspector     │  ║
 * ║   │ (Source)  │ (Thumbs)  │      (Editor)               │   (Properties)  │  ║
 * ║   └───────────┴───────────┴─────────────────────────────┴─────────────────┘  ║
 * ║                                                                               ║
 * ║ STATE MANAGEMENT:                                                            ║
 * ║   Uses Zustand store (useEditor) for global state:                           ║
 * ║   - pages: PageModel[] - all template pages                                 ║
 * ║   - currentPage: number - active page index                                 ║
 * ║   - selection: string | null - selected item ID                             ║
 * ║   - docId: string - current document ID                                      ║
 * ║   - datasetMeta: object - linked Excel dataset info                         ║
 * ║                                                                               ║
 * ║ USER WORKFLOWS:                                                              ║
 * ║   1. Upload PDF → Parse → Edit items on canvas → Export PDF                 ║
 * ║   2. Upload Excel → Preview rows → Apply to template → Export               ║
 * ║   3. Excel Master → Generate Catalogue (multi-page) → Edit → Export         ║
 * ║                                                                               ║
 * ║ MODALS:                                                                      ║
 * ║   - WelcomeScreen: Landing page shown on first load                         ║
 * ║   - CatalogueGenerator: Excel → multi-page catalogue wizard                 ║
 * ║   - DatasetSelector: Row selection for Excel import                         ║
 * ║   - DatasetManager: Edit/delete dataset rows                                ║
 * ║   - HelpModal: In-app documentation                                         ║
 * ║                                                                               ║
 * ║ OWNER: pranz.m(pranjalMedhi)                                                ║
 * ╚══════════════════════════════════════════════════════════════════════════════╝
 */

import { useEffect, useRef, useState } from 'react'
import axios from 'axios'
import { useEditor } from './store/useEditor'
import Toolbar from './components/Toolbar'
import PageStrip from './components/PageStrip'
import PageCanvas from './components/PageCanvas'
import Inspector from './components/Inspector'
import DatasetManager from './components/DatasetManager'
import DatasetSelector from './components/DatasetSelector'
import CatalogueGenerator from './components/CatalogueGenerator'
import HelpModal from './components/HelpModal'
import WelcomeScreen from './components/WelcomeScreen'
import LoginPage from './components/LoginPage'
import ChangePasswordModal from './components/ChangePasswordModal'
import { fetchDataset, previewDataset, finalizeDataset } from './api/dataset'
import { applyTemplateRow, applyTemplateAll, fetchTemplate, fetchTemplates } from './api/templates'
import { changePassword, verifyAuth } from './api/auth'

const LOCAL_STARTER = {
  docId: 'starter',
  pages: [{
    pageIndex: 0,
    width: 800,
    height: 1100,
    bg: null,
    items: [
      { id: 'Category', type: 'text', x: 60, y: 15, w: 680, h: 30, content: 'CATEGORY', fontFamily: 'Helvetica-Bold', fontSize: 12, color: '#64748b', align: 'left' },
      { id: 'Product Type', type: 'text', x: 60, y: 50, w: 500, h: 60, content: 'Product Name', fontFamily: 'Helvetica-Bold', fontSize: 32 },
      { id: 'Description', type: 'text', x: 60, y: 110, w: 480, h: 40, content: 'Product description here', fontSize: 18, color: '#475569' },
      { id: 'embedded_image', type: 'image', x: 60, y: 170, w: 260, h: 260, assetId: null },
      { id: 'Range', type: 'text', x: 340, y: 170, w: 380, h: 60, content: 'Range / Category', fontSize: 14 },
      { id: 'MRP ROI', type: 'text', x: 340, y: 250, w: 200, h: 40, content: '₹0.00', fontSize: 24, fontFamily: 'Helvetica-Bold' },
      { id: 'SAP CODE', type: 'text', x: 340, y: 310, w: 200, h: 36, content: 'SKU-CODE', fontSize: 14, color: '#2563eb' },
      { id: 'Final Code', type: 'text', x: 340, y: 350, w: 200, h: 36, content: 'Final Code', fontSize: 12, color: '#64748b' },
    ]
  }]
}


const LOCAL_MODERN = {
  docId: 'modern',
  pages: [{
    pageIndex: 0,
    width: 800,
    height: 1100,
    bg: '#f8fafc',
    items: [
      { id: 'Category', type: 'text', x: 60, y: 20, w: 680, h: 30, content: 'CATEGORY', fontFamily: 'Helvetica-Bold', fontSize: 14, color: '#94a3b8', align: 'center' },
      { id: 'bg_accent', type: 'text', x: 0, y: 50, w: 800, h: 350, content: '', bg: '#1e293b' },
      { id: 'Product Type', type: 'text', x: 60, y: 80, w: 680, h: 70, content: 'PRODUCT NAME', fontFamily: 'Helvetica-Bold', fontSize: 48, color: '#ffffff', align: 'center' },
      { id: 'Description', type: 'text', x: 60, y: 160, w: 680, h: 40, content: 'Product description here', fontSize: 20, color: '#94a3b8', align: 'center' },
      { id: 'embedded_image', type: 'image', x: 100, y: 240, w: 600, h: 400, assetId: null },
      { id: 'Range', type: 'text', x: 60, y: 680, w: 300, h: 50, content: 'Category / Range', fontSize: 16, color: '#334155' },
      { id: 'SAP CODE', type: 'text', x: 400, y: 680, w: 340, h: 40, content: 'SKU: SAP-CODE', fontSize: 14, color: '#475569' },
      { id: 'Final Code', type: 'text', x: 400, y: 720, w: 340, h: 40, content: 'Code: FINAL-CODE', fontSize: 14, color: '#475569' },
      { id: 'MRP ROI', type: 'text', x: 60, y: 820, w: 200, h: 60, content: '₹0.00', fontSize: 36, fontFamily: 'Helvetica-Bold', color: '#0f172a' },
      { id: 'MRP SOUTH', type: 'text', x: 280, y: 840, w: 200, h: 30, content: 'South: ₹0.00', fontSize: 14, color: '#64748b' },
    ]
  }]
}

const AUTH_TOKEN_KEY = 'catalogue_auth_token'
const AUTH_USER_KEY = 'catalogue_auth_user'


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

  // For Selective Import
  const [previewData, setPreviewData] = useState<{ tempId: string; rows: any[]; totalRows: number; docId: string; name: string } | null>(null)

  const [showManager, setShowManager] = useState(false)
  const [showCatalogueGenerator, setShowCatalogueGenerator] = useState(false)
  const [showHelp, setShowHelp] = useState(false)
  const [applyingAll, setApplyingAll] = useState(false)
  const [imageField, setImageField] = useState<string | undefined>(undefined)
  const [entered, setEntered] = useState(false)
  const [authReady, setAuthReady] = useState(false)
  const [authUser, setAuthUser] = useState<string | null>(null)
  const [showChangePassword, setShowChangePassword] = useState(false)

  useEffect(() => {
    let cancelled = false

    async function bootstrapAuth() {
      const token = localStorage.getItem(AUTH_TOKEN_KEY)
      const savedUser = localStorage.getItem(AUTH_USER_KEY)
      if (!token) {
        if (!cancelled) setAuthReady(true)
        return
      }

      axios.defaults.headers.common.Authorization = `Bearer ${token}`
      try {
        const res = await verifyAuth()
        if (cancelled) return
        setAuthUser(res.username || savedUser || 'admin')
      } catch {
        delete axios.defaults.headers.common.Authorization
        localStorage.removeItem(AUTH_TOKEN_KEY)
        localStorage.removeItem(AUTH_USER_KEY)
        if (!cancelled) setAuthUser(null)
      } finally {
        if (!cancelled) setAuthReady(true)
      }
    }

    bootstrapAuth()
    return () => { cancelled = true }
  }, [])

  useEffect(() => {
    const id = axios.interceptors.response.use(
      (res) => res,
      (error) => {
        const status = error?.response?.status
        const url = String(error?.config?.url || '')
        if (status === 401 && !url.includes('/api/auth/login')) {
          delete axios.defaults.headers.common.Authorization
          localStorage.removeItem(AUTH_TOKEN_KEY)
          localStorage.removeItem(AUTH_USER_KEY)
          setAuthUser(null)
          setAuthReady(true)
        }
        return Promise.reject(error)
      }
    )
    return () => axios.interceptors.response.eject(id)
  }, [])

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
    if (!authReady || !authUser) return
    fetchTemplates().then((tpls) => setTemplateOptions(tpls)).catch(() => { })
    // preload starter so the canvas is never blank on first load
    hydratePages(LOCAL_STARTER, 'starter')
  }, [authReady, authUser])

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
      let tpl
      if (id === 'starter') tpl = LOCAL_STARTER
      else if (id === 'modern') tpl = LOCAL_MODERN
      else tpl = await fetchTemplate(id)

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
      // Step 1: Preview (Fast)
      const res = await previewDataset(docId, file)
      setPreviewData({ tempId: res.tempId, rows: res.rows, totalRows: res.totalRows, docId, name: file.name })
      // Don't set dataset fields/rows yet, wait for confirmation
      setDatasetMessage(`Preview loaded. Please select rows to import.`)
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

  function clearEditor() {
    // Reset to starter state
    hydratePages(LOCAL_STARTER, 'starter')
    setDatasetMeta(null)
    setDatasetMessage(undefined)
    setDatasetPreview({ fields: [], rows: [] })
    setDatasetFields([])
    setRowPreviewMsg(undefined)
    if (datasetInputRef.current) datasetInputRef.current.value = ''
  }

  async function onDatasetConfirm(indices: number[]) {
    if (!previewData) return
    setUploadingDataset(true) // Re-use this loading state for finalizing
    try {
      const res = await finalizeDataset(previewData.docId, previewData.tempId, indices, previewData.name)
      const ds = await fetchDataset(res.datasetId)
      setDatasetMeta({ id: res.datasetId, name: previewData.name, rows: ds.rows?.length || res.rows })
      setDatasetFields(ds.fields || [])
      setDatasetPreview({ fields: ds.fields || [], rows: ds.rows || [] })
      setDatasetMessage(`Dataset saved (${res.rows} rows)`)
      setPreviewData(null)
    } catch (err: any) {
      setDatasetMessage(err?.response?.data?.detail || 'Failed to finalize dataset')
    } finally {
      setUploadingDataset(false)
    }
  }

  function onLoginSuccess(data: { token: string; username: string }) {
    localStorage.setItem(AUTH_TOKEN_KEY, data.token)
    localStorage.setItem(AUTH_USER_KEY, data.username)
    axios.defaults.headers.common.Authorization = `Bearer ${data.token}`
    setAuthUser(data.username)
    setAuthReady(true)
  }

  function logout() {
    delete axios.defaults.headers.common.Authorization
    localStorage.removeItem(AUTH_TOKEN_KEY)
    localStorage.removeItem(AUTH_USER_KEY)
    setAuthUser(null)
    setShowChangePassword(false)
  }

  async function onChangePassword(currentPassword: string, newPassword: string) {
    await changePassword(currentPassword, newPassword)
  }

  if (!authReady) {
    return (
      <div style={{ minHeight: '100vh', display: 'grid', placeItems: 'center', color: '#475569', background: '#f8fafc' }}>
        <div>Checking authentication…</div>
      </div>
    )
  }

  if (!authUser) {
    return <LoginPage onSuccess={onLoginSuccess} />
  }

  return (
    <div style={{ height: '100vh', display: 'grid', gridTemplateRows: '56px 1fr', overflow: 'hidden' }}>
      {!entered && <WelcomeScreen onEnter={() => setEntered(true)} />}

      {showCatalogueGenerator && (
        <CatalogueGenerator onClose={() => setShowCatalogueGenerator(false)} />
      )}
      {showHelp && (
        <HelpModal onClose={() => setShowHelp(false)} />
      )}
      {showChangePassword && (
        <ChangePasswordModal
          onClose={() => setShowChangePassword(false)}
          onSubmit={onChangePassword}
        />
      )}
      {previewData && (
        <DatasetSelector
          rows={previewData.rows}
          onCancel={() => { setPreviewData(null); setDatasetMessage('Import cancelled') }}
          onConfirm={onDatasetConfirm}
          isFinalizing={uploadingDataset}
        />
      )}
      {showManager && datasetId && (
        <DatasetManager
          datasetId={datasetId}
          rows={datasetPreview.rows}
          onClose={() => setShowManager(false)}
          onUpdate={(count) => {
            setDatasetMessage(`Dataset updated (${count} rows)`)
            setDatasetMeta({ id: datasetId, name: datasetName, rows: count })
            // Re-fetch dataset to update preview rows (simple way)
            fetchDataset(datasetId).then(ds => setDatasetPreview({ fields: ds.fields, rows: ds.rows }))
          }}
        />
      )}
      <Toolbar />
      <div style={{ display: 'grid', gridTemplateColumns: '220px 220px 1fr 280px', height: '100%', overflow: 'hidden' }}>
        <aside className="sidebar-dark" style={{ padding: 0, display: 'flex', flexDirection: 'column', overflowY: 'auto' }}>
          <div style={{ padding: '10px 16px', borderBottom: '1px solid #1e293b', background: '#020617' }}>
            <div style={{ fontSize: 12, color: '#cbd5e1', marginBottom: 8 }}>
              Signed in as <strong>{authUser}</strong>
            </div>
            <div style={{ display: 'flex', gap: 8 }}>
              <button className="file" onClick={() => setShowChangePassword(true)} style={{ flex: 1, fontSize: 12, padding: '6px 8px' }}>
                Change Password
              </button>
              <button className="file" onClick={logout} style={{ flex: 1, fontSize: 12, padding: '6px 8px', borderColor: '#ef4444', color: '#ef4444' }}>
                Logout
              </button>
            </div>
          </div>

          {/* Section 1: Template & PDF */}
          <div style={{ padding: 16, borderBottom: '1px solid #1e293b', background: '#0f172a' }}>
            <div style={{ fontSize: 13, fontWeight: 700, color: '#e2e8f0', marginBottom: 12, textTransform: 'uppercase', letterSpacing: '0.05em' }}>
              1. Document Source
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8 }}>
                <button className="file" onClick={() => loadTemplate('starter')} disabled={loadingTemplate} title="Reset to blank starter template">Starter</button>
                <button className="file" onClick={() => loadTemplate('modern')} disabled={loadingTemplate} style={{ borderColor: '#60a5fa', color: '#60a5fa' }} title="Load the modern design template">Modern</button>
              </div>
              <button className="file" onClick={clearEditor} style={{ width: '100%', borderColor: '#ef4444', color: '#ef4444' }} title="Reset all pages to blank">Clear Editor</button>
              <button
                className="file"
                onClick={() => setShowCatalogueGenerator(true)}
                style={{ width: '100%', background: 'linear-gradient(135deg, #3b82f6, #8b5cf6)', borderColor: '#3b82f6', color: 'white', fontWeight: 600 }}
                title="Create a multi-page PDF catalogue from an Excel file (Master sheet)"
              >
                📊 Generate Catalogue
              </button>

              <button
                className="file"
                onClick={() => setShowHelp(true)}
                style={{ width: '100%', borderColor: '#64748b', color: '#94a3b8' }}
                title="View documentation and FAQs"
              >
                ❓ Help & FAQ
              </button>

              <label className="file" style={{ textAlign: 'center' }} title="Upload a base PDF template to overlay dynamic data on">
                <input type="file" accept="application/pdf" onChange={onUpload} />
                <span>Upload New PDF</span>
              </label>

              <select
                style={{ padding: 8, borderRadius: 6, border: '1px solid #334155', background: '#1e293b', color: '#e2e8f0', fontSize: 13 }}
                onChange={(e) => loadTemplate(e.target.value)}
                defaultValue=""
                title="Load a saved template from the server"
              >
                <option value="" disabled>Load saved template...</option>
                {(Array.isArray(templateOptions) ? templateOptions : []).filter(t => t.docId !== 'starter' && t.docId !== 'modern').map((t) => (
                  <option key={t.docId} value={t.docId}>{t.name || t.docId}</option>
                ))}
              </select>
            </div>
            {docId && <div style={{ marginTop: 8, fontSize: 11, color: '#94a3b8' }}>Active: <strong>{docId}</strong></div>}
          </div>

          {/* Section 2: Excel Data */}
          <div style={{ padding: 16, flex: 1, background: '#020617' }}>
            <div style={{ fontSize: 13, fontWeight: 700, color: '#e2e8f0', marginBottom: 12, textTransform: 'uppercase', letterSpacing: '0.05em' }}>
              2. Data Source (Excel)
            </div>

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
              style={{ width: '100%', borderStyle: 'dashed', borderColor: '#475569', background: '#0f172a', color: '#cbd5e1' }}
              onClick={triggerDatasetSelect}
              disabled={uploadingDataset}
              title="Upload Excel file to use as data source for the editor (dataset)"
            >
              {uploadingDataset ? 'Uploading & Extracting Images…' : 'Upload .xlsx File'}
            </button>

            {datasetId && (
              <div style={{ marginTop: 12, padding: 12, background: '#1e293b', borderRadius: 8 }}>
                <div style={{ fontSize: 12, color: '#cbd5e1', marginBottom: 4 }}>
                  Linked: <strong>{datasetName || `#${datasetId}`}</strong>
                  <div style={{ opacity: 0.6 }}>{datasetRows} rows found</div>
                </div>
                <button
                  onClick={() => setShowManager(true)}
                  style={{ marginTop: 8, width: '100%', padding: '4px 8px', fontSize: 12, background: '#334155', height: 28, color: '#fff', border: '1px solid #475569', borderRadius: 4, cursor: 'pointer' }}
                  title="View, edit, or delete rows in the uploaded dataset"
                >
                  Manage Data
                </button>
              </div>
            )}
            {datasetMessage && <div style={{ marginTop: 8, fontSize: 12, color: '#f97316' }}>{datasetMessage}</div>}

            {datasetFields && datasetFields.length > 0 && (
              <div style={{ marginTop: 20 }}>
                <div style={{ fontSize: 12, fontWeight: 600, color: '#cbd5e1', marginBottom: 8 }}>Image Source Preference</div>

                <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
                  <label style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 12, color: '#cbd5e1', cursor: 'pointer' }}>
                    <input
                      type="radio"
                      name="imgSource"
                      checked={!imageField || imageField === 'embedded_image'}
                      onChange={() => setImageField('embedded_image')}
                    />
                    <span>Embedded in Excel</span>
                  </label>

                  <label style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 12, color: '#cbd5e1', cursor: 'pointer' }}>
                    <input
                      type="radio"
                      name="imgSource"
                      checked={!!imageField && imageField !== 'embedded_image'}
                      onChange={() => setImageField('')} // Reset to trigger dropdown selection if needed, or just let them pick below
                    />
                    <span>Image Link / Column</span>
                  </label>

                  {(imageField !== 'embedded_image') && (
                    <select
                      value={imageField && imageField !== 'embedded_image' ? imageField : ''}
                      onChange={(e) => setImageField(e.target.value)}
                      style={{ width: '100%', padding: 6, borderRadius: 6, border: '1px solid #475569', background: '#0f172a', color: '#e2e8f0', marginTop: 4 }}
                    >
                      <option value="" disabled>Select Image Column...</option>
                      {datasetFields.map((f) => <option key={f} value={f}>{f}</option>)}
                    </select>
                  )}
                </div>
              </div>
            )}

            <div style={{ marginTop: 24, paddingTop: 16, borderTop: '1px solid #1e293b' }}>
              <div style={{ fontSize: 12, fontWeight: 600, color: '#cbd5e1', marginBottom: 8 }}>Row Application</div>
              <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
                <input
                  type="number"
                  min={1}
                  placeholder="#"
                  value={rowPreviewIdx}
                  onChange={(e) => setRowPreviewIdx(Number(e.target.value))}
                  style={{ width: 60, padding: 8, borderRadius: 6, border: '1px solid #475569', background: '#0f172a', color: '#e2e8f0', textAlign: 'center' }}
                />
                <button
                  className="file"
                  style={{ flex: 1 }}
                  onClick={onPreviewRow}
                  disabled={!datasetId || loadingTemplate}
                  title="Preview how a single row of data looks on the template"
                >
                  Apply Single Row
                </button>
              </div>

              <button
                className="file"
                onClick={onApplyAllRows}
                disabled={!datasetId || applyingAll}
                style={{ width: '100%', marginTop: 8, borderStyle: 'solid', background: '#2563eb', color: 'white', borderColor: '#2563eb' }}
                title="Generate final PDF pages for ALL rows in the dataset"
              >
                {applyingAll ? 'Generating...' : 'Apply All & Export'}
              </button>
            </div>
            {rowPreviewMsg && <div style={{ marginTop: 8, fontSize: 12, color: '#f97316' }}>{rowPreviewMsg}</div>}
          </div>
        </aside>

        <div className="thumb-panel">
          <PageStrip />
        </div>

        <main ref={containerRef} style={{ position: 'relative', zIndex: 0, overflow: 'auto', background: '#cbd5e1' }}>
          {pages.length > 0 ? (
            // Subtract padding or scrollbar width from calculation if needed, but flex/grid usually handles it.
            // Passes dynamic width to canvas to allow "Fit" to work properly.
            <PageCanvas pageModel={pages[currentPage]} containerWidth={containerWidth} />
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
