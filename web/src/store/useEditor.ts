import { create } from 'zustand'

export type Item = {
  id: string
  type: 'text' | 'image' | 'icon'
  x: number; y: number; w: number; h: number
  rotation?: number; layer?: number
  content?: string; fontFamily?: string; fontSize?: number; color?: string
  assetId?: string
  lockToTemplate?: boolean
  constraints?: { movable: boolean; resizable: boolean; replaceable: boolean }
}

export type PageModel = {
  pageIndex: number
  width: number
  height: number
  items: Item[]
  docId?: string
  bg?: string
}

type State = {
  docId?: string
  pages: PageModel[]
  currentPage: number
  zoom: number
  selection: string[]
  /** canvas scale used by PageCanvas = fitScale * zoom */
  canvasScale: number

  /** export selection */
  selectedPages: number[]

  setDocId: (id: string) => void
  setPages: (p: PageModel[]) => void
  setCurrentPage: (p: number) => void
  setZoom: (z: number) => void
  setSelection: (ids: string[]) => void
  setCanvasScale: (s: number) => void

  togglePageSelected: (i: number) => void
  selectAllPages: () => void
  clearSelectedPages: () => void

  updateItem: (pageIndex: number, id: string, patch: Partial<Item>) => void
  setItemSize: (pageIndex: number, id: string, w: number, h: number) => void
  deleteSelected: () => void
}

export const useEditor = create<State>((set, get) => ({
  pages: [],
  currentPage: 0,
  zoom: 1,
  selection: [],
  canvasScale: 1,
  selectedPages: [],

  setDocId: (id) => set({ docId: id, selectedPages: [] }),
  setPages: (p) => set({ pages: p, currentPage: 0, selectedPages: [] }),
  setCurrentPage: (p) => set({ currentPage: p }),
  setZoom: (z) => set({ zoom: Math.max(0.25, Math.min(3, z)) }),
  setSelection: (ids) => set({ selection: ids }),
  setCanvasScale: (s) => set({ canvasScale: s }),

  togglePageSelected: (i) => set((s) => {
    const setSel = new Set(s.selectedPages)
    setSel.has(i) ? setSel.delete(i) : setSel.add(i)
    return { selectedPages: [...setSel].sort((a, b) => a - b) }
  }),
  selectAllPages: () => set((s) => ({ selectedPages: s.pages.map(p => p.pageIndex) })),
  clearSelectedPages: () => set({ selectedPages: [] }),

  updateItem: (pageIndex, id, patch) =>
    set((s) => {
      const pages = s.pages.map((pg) =>
        pg.pageIndex === pageIndex
          ? { ...pg, items: pg.items.map((it) => (it.id === id ? { ...it, ...patch } : it)) }
          : pg
      )
      return { pages }
    }),

  setItemSize: (pageIndex, id, w, h) =>
    set((s) => {
      const pages = s.pages.map((pg) =>
        pg.pageIndex === pageIndex
          ? { ...pg, items: pg.items.map((it) => (it.id === id ? { ...it, w, h } : it)) }
          : pg
      )
      return { pages }
    }),

  deleteSelected: () =>
    set((s) => {
      const id = s.selection[0]
      if (!id) return {}
      const pgIndex = s.currentPage
      const pages = s.pages.map((pg) =>
        pg.pageIndex === pgIndex ? { ...pg, items: pg.items.filter((i) => i.id !== id) } : pg
      )
      return { pages, selection: [] }
    }),
}))
