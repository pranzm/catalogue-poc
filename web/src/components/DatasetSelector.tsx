/**
 * ═══════════════════════════════════════════════════════════════════════
 * DatasetSelector.tsx — Row Selection Modal (Phase 2 of Import)
 * ═══════════════════════════════════════════════════════════════════════
 * Shown after the Excel preview step (POST /api/dataset/preview).
 * Displays a table of parsed rows so the user can select which ones
 * to import. Only selected rows are sent to the finalize endpoint,
 * which does the slower full parsing (with image extraction).
 *
 * Table columns:
 *   - Checkbox (select/deselect)
 *   - Row number
 *   - Product (fuzzy match: product_name, name, description, etc.)
 *   - SKU/Code (sap_code, final_code, etc.)
 *   - Price (mrp, price, etc.)
 *   - Image status (Has URL / Embedded?)
 *
 * Props:
 *   rows: any[]  — preview rows from the backend
 *   onCancel: () => void
 *   onConfirm: (selectedIndices: number[]) => void
 *   isFinalizing: boolean  — shows spinner while finalize is running
 *
 * OWNER: pranz.m(pranjalMedhi)
 * ═══════════════════════════════════════════════════════════════════════
 */
import { useState } from 'react'

type Props = {
    rows: any[]
    onCancel: () => void
    onConfirm: (selectedIndices: number[]) => void
    isFinalizing: boolean
}

export default function DatasetSelector({ rows, onCancel, onConfirm, isFinalizing }: Props) {
    // defaulting to all selected
    const [selected, setSelected] = useState<Set<number>>(new Set(rows.map((_, i) => i)))

    const allSelected = selected.size === rows.length

    function toggleRow(i: number) {
        const next = new Set(selected)
        if (next.has(i)) next.delete(i)
        else next.add(i)
        setSelected(next)
    }

    function toggleAll() {
        if (allSelected) {
            setSelected(new Set())
        } else {
            setSelected(new Set(rows.map((_, i) => i)))
        }
    }

    // DEBUG: Log first row keys to see what's available
    if (rows.length > 0) {
        console.log('[DatasetSelector] First row keys:', Object.keys(rows[0]))
        console.log('[DatasetSelector] First row data:', rows[0])
    }

    // Helper to find a field value by checking multiple possible key names (case-insensitive)
    function getField(row: any, candidates: string[]): string {
        const keys = Object.keys(row)
        for (const c of candidates) {
            const cLower = c.toLowerCase().replace(/[^a-z0-9]/g, '')
            for (const k of keys) {
                const kLower = k.toLowerCase().replace(/[^a-z0-9]/g, '')
                // More flexible matching: check if either contains the other
                if (kLower.includes(cLower) || cLower.includes(kLower) || kLower === cLower) {
                    const val = row[k]
                    if (val && String(val).trim()) return String(val).substring(0, 60)
                }
            }
        }
        // Fallback: Return first non-empty value for debugging
        return '-'
    }

    function getImageInfo(row: any): string {
        // Check for image_url first
        const urlCandidates = ['image_url', 'image', 'photo', 'picture', 'catalogue_location', 'image_in_catalogue']
        for (const c of urlCandidates) {
            for (const k of Object.keys(row)) {
                if (k.toLowerCase().replace(/[^a-z0-9]/g, '_').includes(c)) {
                    const val = row[k]
                    if (val && typeof val === 'string' && (val.startsWith('http') || val.includes('/'))) {
                        return 'Has URL'
                    }
                }
            }
        }
        return 'Embedded?'
    }

    return (
        <div style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.5)', display: 'grid', placeItems: 'center', zIndex: 9999 }}>
            <div style={{ background: '#1e293b', width: '950px', height: '80vh', borderRadius: 8, display: 'flex', flexDirection: 'column', overflow: 'hidden', border: '1px solid #334155' }}>
                <div style={{ padding: 16, borderBottom: '1px solid #334155', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <div>
                        <h2 style={{ color: '#fff', margin: 0, fontSize: 18 }}>Select Rows to Import</h2>
                        <div style={{ color: '#94a3b8', fontSize: 13, marginTop: 4 }}>
                            {selected.size} of {rows.length} selected. Uncheck rows you don't need to speed up import.
                        </div>
                    </div>
                    <button onClick={onCancel} disabled={isFinalizing} style={{ background: 'transparent', border: 'none', color: '#94a3b8', cursor: 'pointer', fontSize: 24 }}>&times;</button>
                </div>

                <div style={{ flex: 1, overflow: 'auto', padding: 16 }}>
                    <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 13, color: '#e2e8f0' }}>
                        <thead>
                            <tr style={{ background: '#0f172a', textAlign: 'left' }}>
                                <th style={{ padding: 8, width: 40 }}>
                                    <input type="checkbox" checked={allSelected} onChange={toggleAll} disabled={isFinalizing} />
                                </th>
                                <th style={{ padding: 8, width: 40 }}>#</th>
                                <th style={{ padding: 8 }}>Product</th>
                                <th style={{ padding: 8 }}>SKU/Code</th>
                                <th style={{ padding: 8 }}>Price</th>
                                <th style={{ padding: 8 }}>Image</th>
                            </tr>
                        </thead>
                        <tbody>
                            {rows.map((r, i) => {
                                const isSel = selected.has(i)
                                const product = getField(r, ['product_name', 'product', 'name', 'item_name', 'description', 'description_1', 'product_type'])
                                const sku = getField(r, ['sap_code', 'master_code', 'final_code', 'sku', 'code', 'model_no', 'model'])
                                const price = getField(r, ['mrp', 'price', 'mrp_roi', 'mrp_south', 'cost'])
                                const imageInfo = getImageInfo(r)
                                return (
                                    <tr key={i} style={{ borderBottom: '1px solid #334155', background: isSel ? 'transparent' : '#1e1b4b' }}>
                                        <td style={{ padding: 8 }}>
                                            <input type="checkbox" checked={isSel} onChange={() => toggleRow(i)} disabled={isFinalizing} />
                                        </td>
                                        <td style={{ padding: 8, color: '#94a3b8' }}>{i}</td>
                                        <td style={{ padding: 8, opacity: isSel ? 1 : 0.5 }}>{product}</td>
                                        <td style={{ padding: 8, opacity: isSel ? 1 : 0.5 }}>{sku}</td>
                                        <td style={{ padding: 8, opacity: isSel ? 1 : 0.5 }}>{price}</td>
                                        <td style={{ padding: 8, opacity: isSel ? 1 : 0.5, color: imageInfo === 'Has URL' ? '#22c55e' : '#94a3b8' }}>
                                            {imageInfo}
                                        </td>
                                    </tr>
                                )
                            })}
                        </tbody>
                    </table>
                </div>

                <div style={{ padding: 16, borderTop: '1px solid #334155', display: 'flex', justifyContent: 'flex-end', gap: 12, background: '#0f172a' }}>
                    <button onClick={onCancel} disabled={isFinalizing} style={{ padding: '8px 16px', background: 'transparent', color: '#94a3b8', border: '1px solid #334155', borderRadius: 4, cursor: 'pointer' }}>Cancel</button>
                    <button
                        onClick={() => onConfirm(Array.from(selected))}
                        disabled={isFinalizing || selected.size === 0}
                        style={{ padding: '8px 24px', background: '#3b82f6', color: '#fff', border: 'none', borderRadius: 4, cursor: 'pointer', opacity: (isFinalizing || selected.size === 0) ? 0.5 : 1 }}
                    >
                        {isFinalizing ? 'Finalizing Import...' : `Import ${selected.size} Rows`}
                    </button>
                </div>
            </div>
        </div>
    )
}
