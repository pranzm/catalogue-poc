/**
 * ╔══════════════════════════════════════════════════════════════════════════════╗
 * ║                      EDITOR STATE STORE (Zustand)                            ║
 * ╠══════════════════════════════════════════════════════════════════════════════╣
 * ║ Central state management for the Catalogue Studio producer.                   ║
 * ║                                                                               ║
 * ║ CORE STATE ENTITIES:                                                          ║
 * ║   - pages: The primary Template model containing all UI items.                ║
 * ║   - selection: Array of selected item IDs on the canvas.                      ║
 * ║   - selectedPages: Indices of pages selected for export/bulk-action.          ║
 * ║   - datasetMeta: Metadata about the linked Excel source.                      ║
 * ║                                                                               ║
 * ║ KEY ACTIONS:                                                                  ║
 * ║   - setPages: Hydrates the editor with a new template (from PDF or Excel).    ║
 * ║   - updateItem: Performs immutable updates on a specific item's property.     ║
 * ║   - deleteSelected: Removes the currently selected item from its page.        ║
 * ║                                                                               ║
 * ║ OWNER: pranz.m(pranjalMedhi)                                                ║
 * ╚══════════════════════════════════════════════════════════════════════════════╝
 */
import { create } from 'zustand'

export type Item = {
  id: string
  type: 'text' | 'image' | 'icon'
  x: number; y: number; w: number; h: number
  rotation?: number; layer?: number
  content?: string; fontFamily?: string; fontSize?: number; color?: string
  bg?: string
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
  /** export selection */
  selectedPages: number[]
  datasetId?: number
  datasetName?: string
  datasetRows?: number
  datasetFields?: string[]
  useDataset: boolean

  setDocId: (id: string) => void
  setPages: (p: PageModel[]) => void
  setCurrentPage: (p: number) => void
  setZoom: (z: number) => void
  setSelection: (ids: string[]) => void
  togglePageSelected: (i: number) => void
  selectAllPages: () => void
  clearSelectedPages: () => void

  setDatasetMeta: (info: { id?: number; name?: string; rows?: number } | null) => void
  setDatasetFields: (fields: string[]) => void
  setUseDataset: (use: boolean) => void

  updateItem: (pageIndex: number, id: string, patch: Partial<Item>) => void
  setItemSize: (pageIndex: number, id: string, w: number, h: number) => void
  deleteSelected: () => void
}

export const useEditor = create<State>((set, _get) => ({
  pages: [],
  currentPage: 0,
  zoom: 1,
  selection: [],
  selectedPages: [],
  useDataset: false,

  setDocId: (id) => set((s) => {
    if (s.docId === id) return { docId: id }
    return { docId: id, selectedPages: [], datasetId: undefined, datasetName: undefined, datasetRows: undefined, datasetFields: undefined, useDataset: false }
  }),
  setPages: (p) => set({ pages: p, currentPage: 0, selectedPages: [] }),
  setCurrentPage: (p) => set({ currentPage: p }),
  setZoom: (z) => set({ zoom: Math.max(0.25, Math.min(3, z)) }),
  setSelection: (ids) => set({ selection: ids }),

  togglePageSelected: (i) => set((s) => {
    const setSel = new Set(s.selectedPages)
    setSel.has(i) ? setSel.delete(i) : setSel.add(i)
    return { selectedPages: [...setSel].sort((a, b) => a - b) }
  }),
  selectAllPages: () => set((s) => ({ selectedPages: s.pages.map(p => p.pageIndex) })),
  clearSelectedPages: () => set({ selectedPages: [] }),

  setDatasetMeta: (info) => set((s) => {
    if (!info) return { datasetId: undefined, datasetName: undefined, datasetRows: undefined, datasetFields: undefined, useDataset: false }
    const sameDataset = !!info.id && info.id === s.datasetId
    return {
      datasetId: info.id,
      datasetName: info.name,
      datasetRows: info.rows,
      // Dataset-backed export is explicit. Keep prior choice only when refreshing the same dataset.
      useDataset: sameDataset ? s.useDataset : false,
    }
  }),
  setDatasetFields: (fields) => set(() => ({ datasetFields: fields })),
  setUseDataset: (use) => set((s) => ({ useDataset: s.datasetId ? use : false })),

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
