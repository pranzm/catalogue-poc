/**
 * ═══════════════════════════════════════════════════════════════════════
 * PageStrip.tsx — Page Thumbnail Navigation Sidebar
 * ═══════════════════════════════════════════════════════════════════════
 * Renders a vertical strip of page thumbnails in the left sidebar.
 * Users can:
 *   - Click a thumbnail to navigate to that page on the canvas
 *   - Check/uncheck pages for selective export
 *   - Select All / Clear selection
 *
 * Thumbnail Rendering Strategy:
 *   - For uploaded PDFs: renders actual PDF pages using pdfjs-dist
 *   - For generated templates (starter, catalogue_*): draws a simplified
 *     canvas preview of the template items (text as text, images as gray boxes)
 *   - Falls back to template preview if PDF loading fails
 *
 * OWNER: pranz.m(pranjalMedhi)
 * ═══════════════════════════════════════════════════════════════════════
 */
import { useEffect, useState } from 'react'
import { useEditor } from '../store/useEditor'
import * as pdfjs from 'pdfjs-dist'
import 'pdfjs-dist/build/pdf.worker.mjs'

export default function PageStrip() {
  const { docId, pages, currentPage, setCurrentPage, selectedPages, togglePageSelected, selectAllPages, clearSelectedPages } = useEditor()
  const [thumbs, setThumbs] = useState<HTMLCanvasElement[]>([])

  const renderTemplateToCanvas = (scale = 0.18) => {
    const list: HTMLCanvasElement[] = []

    pages.forEach((pg) => {
      const c = document.createElement('canvas')
      c.width = pg.width * scale
      c.height = pg.height * scale
      const ctx = c.getContext('2d')!

      // Background (Paper)
      ctx.fillStyle = '#ffffff'
      ctx.fillRect(0, 0, c.width, c.height)

      // Render simple preview of items
      pg.items.forEach(it => {
        const x = it.x * scale
        const y = it.y * scale
        const w = (it.w || 100) * scale
        const h = (it.h || 20) * scale

        if (it.type === 'image') {
          ctx.fillStyle = '#e2e8f0'
          ctx.fillRect(x, y, w, h)
          ctx.strokeStyle = '#cbd5e1'
          ctx.strokeRect(x, y, w, h)
        } else if (it.type === 'text') {
          // Approx text rendering
          ctx.fillStyle = it.color || '#333'
          // limit font size for thumbnails
          const fontSize = Math.max(4, (it.fontSize || 12) * scale)
          ctx.font = `${'normal'} ${fontSize}px sans-serif`
          ctx.fillText(it.content || '', x, y + fontSize)
        }
      })

      // Border
      ctx.strokeStyle = '#e2e8f0'
      ctx.strokeRect(0, 0, c.width, c.height)

      list.push(c)
    })
    setThumbs(list)
  }

  useEffect(() => {
    let cancel = false
      ; (async () => {
        if (!docId || pages.length === 0) { setThumbs([]); return }
        // Starter or missing PDF: use placeholders instead of /data fetch
        if (docId === 'starter' || docId?.startsWith('catalogue_')) {
          renderTemplateToCanvas()
          return
        }
        try {
          const url = `/data/${docId}/${docId}.pdf`
          const pdf = await pdfjs.getDocument(url).promise
          const list: HTMLCanvasElement[] = []
          for (let i = 0; i < pdf.numPages; i++) {
            const pg = await pdf.getPage(i + 1)
            const viewport = pg.getViewport({ scale: 0.18 })
            const c = document.createElement('canvas')
            c.width = viewport.width
            c.height = viewport.height
            const ctx = c.getContext('2d')!
            await pg.render({ canvas: c, canvasContext: ctx, viewport }).promise
            list.push(c)
          }
          if (!cancel) setThumbs(list)
        } catch (err) {
          if (!cancel) renderTemplateToCanvas()
        }
      })()
    return () => { cancel = true }
  }, [docId, pages.length])

  if (!docId) return null

  return (
    <div style={{ height: 'calc(100vh - 56px)', display: 'flex', flexDirection: 'column' }}>
      <div style={{ padding: '8px 12px', borderBottom: '1px solid #e6e7eb', background: '#fff' }}>
        <div style={{ display: 'flex', gap: 8, alignItems: 'center', fontSize: 12 }}>
          <button className="btn" onClick={selectAllPages}>Select all</button>
          <button className="btn" onClick={clearSelectedPages}>Clear</button>
          <span style={{ color: '#64748b' }}>{selectedPages.length} selected</span>
        </div>
      </div>

      <div style={{ padding: 12, overflow: 'auto' }}>
        {thumbs.map((c, i) => {
          const isCurrent = i === currentPage
          const isSelected = selectedPages.includes(i)
          return (
            <div
              key={i}
              onClick={() => setCurrentPage(i)}
              style={{
                position: 'relative',
                marginBottom: 12,
                padding: 4,
                borderRadius: 8,
                border: isCurrent ? '2px solid #4f46e5' : '1px solid #e6e7eb',
                boxShadow: isSelected ? '0 0 0 2px rgba(79,70,229,0.4)' : 'none',
                cursor: 'pointer',
                background: '#fff'
              }}
            >
              {/* checkbox overlay */}
              <label
                onClick={(e) => e.stopPropagation()}
                style={{
                  position: 'absolute', top: 8, left: 8, background: '#fff',
                  borderRadius: 6, padding: '4px 6px', boxShadow: '0 1px 4px rgba(0,0,0,0.12)'
                }}
              >
                <input
                  type="checkbox"
                  checked={isSelected}
                  onChange={() => togglePageSelected(i)}
                  style={{ marginRight: 6 }}
                />
                <span style={{ fontSize: 12 }}>Page {i + 1}</span>
              </label>

              <img src={c.toDataURL()} style={{ display: 'block', width: '100%', borderRadius: 4 }} />
            </div>
          )
        })}
      </div>
    </div>
  )
}
