/**
 * ═══════════════════════════════════════════════════════════════════════
 * Inspector.tsx — Property Editing Panel
 * ═══════════════════════════════════════════════════════════════════════
 * Displays an editing panel for the currently selected canvas item.
 *
 * For TEXT items:
 *   - Editable textarea for content (with auto-resize logic)
 *   - Width/Height number inputs
 *   - Delete button
 *
 * For IMAGE items:
 *   - "Replace Image" file input (uploads via POST /api/asset/{docId})
 *   - Width/Height number inputs
 *   - Delete button
 *
 * Auto-Resize Logic (text):
 *   When the user types, the component measures text width using a
 *   hidden canvas. If text fits horizontally, it expands width.
 *   If it hits the page edge, it wraps and expands height instead.
 *
 * OWNER: pranz.m(pranjalMedhi)
 * ═══════════════════════════════════════════════════════════════════════
 */
import { useEffect, useState } from 'react'
import axios from 'axios'
import { useEditor } from '../store/useEditor'

function measurePx(text: string, fontFamily = 'Helvetica', fontPx = 12) {
  const c = document.createElement('canvas')
  const ctx = c.getContext('2d')!
  ctx.font = `${fontPx}px ${fontFamily}, sans-serif`
  return Math.ceil(ctx.measureText(text).width)
}

export default function Inspector() {
  const { docId, pages, currentPage, selection, updateItem, setItemSize, deleteSelected, setSelection } = useEditor()
  const page = pages[currentPage]
  const it = page?.items.find((i) => i.id === selection[0])
  const [draftId, setDraftId] = useState('')
  const [idError, setIdError] = useState<string>()

  useEffect(() => {
    setDraftId(it?.id || '')
    setIdError(undefined)
  }, [it?.id])

  if (!page || !it) {
    return <div style={{ padding: 12, fontSize: 12, color: '#64748b' }}>Select any text/image on the page to edit.</div>
  }
  const pageIndex = page.pageIndex
  const itemId = it.id

  function applyIdRename() {
    const nextId = (draftId || '').trim()
    if (!nextId || nextId === itemId) return
    if (page.items.some((x) => x.id === nextId && x.id !== itemId)) {
      setIdError('Another item already uses this ID on this page')
      return
    }
    updateItem(pageIndex, itemId, { id: nextId })
    setSelection([nextId])
    setIdError(undefined)
  }

  async function onReplaceImage(e: React.ChangeEvent<HTMLInputElement>) {
    const f = e.target.files?.[0]; if (!f || !docId) return
    const form = new FormData(); form.append('file', f)
    const res = await axios.post(`/api/asset/${docId}`, form)
    const assetId = res.data.assetId
    updateItem(pageIndex, itemId, { assetId })
  }

  return (
    <div style={{ padding: 12, display: 'grid', gap: 10 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div style={{ fontWeight: 700, fontSize: 14 }}>Inspector</div>
        <button className="btn" onClick={deleteSelected}>Delete</button>
      </div>

      <div style={{ fontSize: 12, color: '#334155' }}><b>ID:</b> {it.id}</div>
      <div style={{ fontSize: 12, color: '#334155' }}><b>Type:</b> {it.type}</div>
      <div>
        <label style={{ fontSize: 12, color: '#334155' }}>Field ID (match Excel column name)</label>
        <div style={{ display: 'flex', gap: 6, marginTop: 4 }}>
          <input
            value={draftId}
            onChange={(e) => setDraftId(e.target.value)}
            onBlur={applyIdRename}
            style={{ flex: 1, padding: 6, border: '1px solid #c7c9d1', borderRadius: 8 }}
          />
          <button className="btn" onClick={applyIdRename}>Set</button>
        </div>
        {idError && <div style={{ marginTop: 4, fontSize: 12, color: '#dc2626' }}>{idError}</div>}
      </div>

      {it.type === 'text' && (
        <>
          <label style={{ fontSize: 12, color: '#334155' }}>Text</label>
          <textarea
            value={it.content || ''}
            onChange={(e) => {
              const content = e.target.value
              const fontSize = it.fontSize || 12
              const fontFamily = it.fontFamily || 'Helvetica'
              const lineHDoc = Math.ceil(fontSize * 1.3)

              updateItem(page.pageIndex, it.id, { content })

              // --- auto-resize: grow width until page edge, then grow height ---
              const scale = 1
              const pxNeeded = measurePx(content, fontFamily, fontSize * scale) + 8 // small padding
              const maxDocW = Math.max(4, page.width - it.x - 2)                   // stay within page
              const maxPxW = maxDocW * scale

              if (pxNeeded <= maxPxW) {
                // can expand horizontally
                const newDocW = Math.max(it.w, Math.ceil(pxNeeded / scale))
                if (newDocW !== it.w) setItemSize(page.pageIndex, it.id, newDocW, Math.max(it.h || lineHDoc, lineHDoc))
              } else {
                // hit page edge: set width to max and increase height for wrapped lines
                const lines = Math.max(1, Math.ceil(pxNeeded / maxPxW))
                const newDocH = Math.max(it.h || lineHDoc, lineHDoc * lines)
                if (it.w !== maxDocW || it.h !== newDocH) {
                  setItemSize(page.pageIndex, it.id, maxDocW, newDocH)
                }
              }
            }}
            rows={4}
            style={{ width: '100%', padding: 8, border: '1px solid #c7c9d1', borderRadius: 8 }}
          />

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8 }}>
            <div>
              <label style={{ fontSize: 12, color: '#334155' }}>Width</label>
              <input
                type="number"
                value={Math.round(it.w)}
                onChange={(e) => setItemSize(page.pageIndex, it.id, Math.max(4, Number(e.target.value)), it.h)}
                style={{ width: '100%', padding: 6, border: '1px solid #c7c9d1', borderRadius: 8 }}
              />
            </div>
            <div>
              <label style={{ fontSize: 12, color: '#334155' }}>Height</label>
              <input
                type="number"
                value={Math.round(it.h)}
                onChange={(e) => setItemSize(page.pageIndex, it.id, it.w, Math.max(4, Number(e.target.value)))}
                style={{ width: '100%', padding: 6, border: '1px solid #c7c9d1', borderRadius: 8 }}
              />
            </div>
          </div>
        </>
      )}

      {it.type === 'image' && (
        <>
          <label style={{ fontSize: 12, color: '#334155' }}>Replace image</label>
          <input type="file" accept=".png,.jpg,.jpeg,.svg" onChange={onReplaceImage} />

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8 }}>
            <div>
              <label style={{ fontSize: 12, color: '#334155' }}>Width</label>
              <input
                type="number"
                value={Math.round(it.w)}
                onChange={(e) => setItemSize(page.pageIndex, it.id, Math.max(4, Number(e.target.value)), it.h)}
                style={{ width: '100%', padding: 6, border: '1px solid #c7c9d1', borderRadius: 8 }}
              />
            </div>
            <div>
              <label style={{ fontSize: 12, color: '#334155' }}>Height</label>
              <input
                type="number"
                value={Math.round(it.h)}
                onChange={(e) => setItemSize(page.pageIndex, it.id, it.w, Math.max(4, Number(e.target.value)))}
                style={{ width: '100%', padding: 6, border: '1px solid #c7c9d1', borderRadius: 8 }}
              />
            </div>
          </div>
        </>
      )}
    </div>
  )
}
