import { useEffect, useRef, useState } from 'react'
import axios from 'axios'
import { useEditor } from './store/useEditor'
import Toolbar from './components/Toolbar'
import PageStrip from './components/PageStrip'
import PageCanvas from './components/PageCanvas'
import Inspector from './components/Inspector'

export default function App() {
  const { pages, setPages, setDocId, currentPage } = useEditor()
  const [docId, setDoc] = useState<string>()
  const containerRef = useRef<HTMLDivElement>(null)
  const [containerWidth, setContainerWidth] = useState(900)

  useEffect(() => {
    const onResize = () => {
      if (!containerRef.current) return
      setContainerWidth(containerRef.current.clientWidth - 48) // padding
    }
    onResize()
    window.addEventListener('resize', onResize)
    return () => window.removeEventListener('resize', onResize)
  }, [])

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

  return (
    <div style={{ height: '100vh', display: 'grid', gridTemplateRows: '56px 1fr' }}>
      <Toolbar />
      <div style={{ display: 'grid', gridTemplateColumns: '220px 220px 1fr 280px', height: '100%' }}>
        <aside className="sidebar-dark" style={{ padding: 16 }}>
          <label className="file">
            <input type="file" accept="application/pdf" onChange={onUpload} />
            <span>Choose PDF…</span>
          </label>
          {docId && <div style={{ marginTop: 12, fontSize: 12, opacity: .8 }}>{docId}</div>}
          <div style={{ marginTop: 16, fontSize: 12, opacity: .7 }}>Upload → Parse → Edit → Export</div>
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
