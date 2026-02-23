/**
 * ╔══════════════════════════════════════════════════════════════════════════════╗
 * ║                          PAGE CANVAS COMPONENT                               ║
 * ╠══════════════════════════════════════════════════════════════════════════════╣
 * ║ The interactive editor core, powered by Konva.js.                             ║
 * ║                                                                               ║
 * ║ RESPONSIBILITIES:                                                             ║
 * ║   - Render page background (clean PNG from backend)                           ║
 * ║   - Render overlay items (Text, Images) with correct scaling                  ║
 * ║   - Handle drag-and-drop repositioning with snapping                          ║
 * ║   - Handle resizing via Konva Transformer                                     ║
 * ║   - Manage item selection and z-index (layer) sorting                         ║
 * ║                                                                               ║
 * ║ COORDINATE SYSTEM:                                                            ║
 * ║   Uses a "fit-to-width" scale + user zoom. Internal coordinates are          ║
 * ║   always in PDF points (72dpi), rendered as scaled pixels on stage.           ║
 * ║                                                                               ║
 * ║ OWNER: pranz.m(pranjalMedhi)                                                ║
 * ╚══════════════════════════════════════════════════════════════════════════════╝
 */
import { useEffect, useMemo, useRef, useState } from 'react'
import { Stage, Layer, Group, Rect, Text as KText, Image as KImage, Transformer } from 'react-konva'
import { useEditor } from '../store/useEditor'

type Props = { pageModel: any; containerWidth: number }

// Snap to grid (in PDF points)
const SNAP = 8

export default function PageCanvas({ pageModel, containerWidth }: Props) {
  const { updateItem, setItemSize, setSelection, selection, zoom, deleteSelected, docId } = useEditor()
  const [bgImg, setBgImg] = useState<HTMLImageElement | null>(null)
  const [imgCache, setImgCache] = useState<Record<string, HTMLImageElement>>({})
  const selId = selection[0]
  const trRef = useRef<any>(null)
  const nodeRefs = useRef<Record<string, any>>({})

  // fit page width to container, then apply zoom
  const fitScale = useMemo(() => containerWidth / pageModel.width, [containerWidth, pageModel.width])
  const scale = fitScale * zoom

  // Detect if page bg is a color string (e.g. "#f8fafc") vs an image path
  const pageBgIsColor = pageModel.bg && /^#[0-9a-fA-F]{3,8}$/.test(pageModel.bg)

  // load clean background (rendered by backend)
  useEffect(() => {
    if (!pageModel.bg || pageBgIsColor) {
      setBgImg(null)
      return
    }
    const im = new Image()
    im.src = `/data/${docId}/${pageModel.bg}`
    im.onload = () => setBgImg(im)
    im.onerror = () => setBgImg(null)
  }, [docId, pageModel.pageIndex, pageModel.bg, pageBgIsColor])

  // cache overlay images
  useEffect(() => {
    const cache: Record<string, HTMLImageElement> = {}
    pageModel.items.forEach((it: any) => {
      if (it.type === 'image' && it.assetId) {
        const im = new Image()
        const fname = it.assetId.split('/').pop()
        if (!fname) return
        im.src = `/data/${docId}/assets/${fname}`
        im.onload = () => setImgCache(prev => ({ ...prev, [it.id]: im }))
        im.onerror = () => setImgCache(prev => ({ ...prev, [it.id]: undefined as any }))
        cache[it.id] = im
      }
    })
    setImgCache(cache)
  }, [pageModel, docId])

  // connect Transformer to selected node
  useEffect(() => {
    const node = nodeRefs.current[selId || '']
    if (trRef.current && node) {
      trRef.current.nodes([node])
      trRef.current.getLayer()?.batchDraw()
    } else if (trRef.current) {
      trRef.current.nodes([])
      trRef.current.getLayer()?.batchDraw()
    }
  }, [selId, pageModel.items])

  // delete key
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const tag = (document.activeElement as HTMLElement | null)?.tagName
      if (tag === 'TEXTAREA' || tag === 'INPUT') return
      if (e.key === 'Delete' || e.key === 'Backspace') deleteSelected()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [deleteSelected])

  const stageW = pageModel.width * scale
  const stageH = pageModel.height * scale

  return (
    <div style={{
      display: 'flex', justifyContent: 'center', background: '#f6f7fb',
      height: 'calc(100vh - 56px)', overflow: 'auto', padding: '24px 0'
    }}>
      <div style={{ boxShadow: '0 10px 24px rgba(0,0,0,0.12)', background: '#fff' }}>
        <Stage
          width={stageW}
          height={stageH}
          onMouseDown={(e) => { if (e.target === e.target.getStage()) setSelection([]) }}
          onTouchStart={(e) => { if (e.target === e.target.getStage()) setSelection([]) }}
        >
          {/* Background is non-interactive so it never eats clicks */}
          <Layer listening={false}>
            <Rect x={0} y={0} width={stageW} height={stageH} fill={pageBgIsColor ? pageModel.bg : '#fff'} />
            {bgImg && <KImage image={bgImg} x={0} y={0} width={stageW} height={stageH} />}
          </Layer>

          <Layer>
            {pageModel.items
              .slice()
              .sort((a: any, b: any) => (a.layer || 0) - (b.layer || 0))
              .map((it: any) => {
                const x = it.x * scale, y = it.y * scale, w = it.w * scale, h = it.h * scale
                const selected = selId === it.id

                return (
                  <Group
                    key={it.id}
                    ref={(n) => { if (n) nodeRefs.current[it.id] = n }}
                    x={x} y={y}
                    draggable={it.constraints?.movable !== false}
                    dragBoundFunc={(pos) => ({
                      x: Math.max(0, Math.min(pos.x, stageW - w)),
                      y: Math.max(0, Math.min(pos.y, stageH - h)),
                    })}
                    onClick={() => setSelection([it.id])}
                    onTap={() => setSelection([it.id])}
                    onDragEnd={(e) => {
                      const nx = Math.round((e.target.x() / scale) / SNAP) * SNAP
                      const ny = Math.round((e.target.y() / scale) / SNAP) * SNAP
                      updateItem(pageModel.pageIndex, it.id, { x: nx, y: ny })
                    }}
                    onTransformEnd={() => {
                      const node = nodeRefs.current[it.id]
                      const sx = node.scaleX() || 1
                      const sy = node.scaleY() || 1
                      const newW = Math.max(4, it.w * sx)
                      const newH = Math.max(4, it.h * sy)
                      node.scaleX(1); node.scaleY(1)
                      setItemSize(pageModel.pageIndex, it.id, newW, newH)
                    }}
                  >
                    {/* Item background color (if set) */}
                    {it.bg ? (
                      <Rect x={0} y={0} width={w} height={h} fill={it.bg} />
                    ) : (
                      <Rect x={0} y={0} width={w} height={h} fill="rgba(0,0,0,0.001)" />
                    )}

                    {selected && (
                      <Rect x={-2} y={-2} width={w + 4} height={h + 4} stroke="#4f46e5" dash={[6, 4]} strokeWidth={1} />
                    )}

                    {it.type === 'text' && (
                      <KText
                        text={it.content}
                        fontFamily={it.fontFamily}
                        fontSize={(it.fontSize || 12) * scale}
                        fill={it.color || '#111'}
                        width={w}
                        height={h}
                        wrap="word"
                        listening={false}
                      />
                    )}

                    {it.type === 'image' && (
                      imgCache[it.id]
                        ? <KImage image={imgCache[it.id]} width={w} height={h} listening={false} />
                        : <Rect x={0} y={0} width={w} height={h} fill="#e2e8f0" stroke="#94a3b8" dash={[4, 4]} listening={false} />
                    )}
                  </Group>
                )
              })}

            {/* Single transformer attached to current selection */}
            <Transformer
              ref={trRef}
              rotateEnabled={false}
              enabledAnchors={['top-left', 'top-right', 'bottom-left', 'bottom-right', 'middle-left', 'middle-right']}
              boundBoxFunc={(_oldBox, newBox) => {
                const min = 6
                return {
                  ...newBox,
                  width: Math.max(min, Math.min(newBox.width, stageW)),
                  height: Math.max(min, Math.min(newBox.height, stageH)),
                }
              }}
            />
          </Layer>
        </Stage>
      </div>
    </div>
  )
}
