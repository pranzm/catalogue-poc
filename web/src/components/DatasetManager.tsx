/**
 * ═══════════════════════════════════════════════════════════════════════
 * DatasetManager.tsx — Dataset Row Management Modal
 * ═══════════════════════════════════════════════════════════════════════
 * Allows users to view and delete individual rows from an imported
 * dataset. Opened from the sidebar after a dataset has been linked.
 *
 * Displays a table of all rows with:
 *   - Product name, SKU/Code, Price, Image status
 *   - Delete button per row (calls DELETE /api/dataset/{id}/row/{idx})
 *
 * Changes are applied immediately to the backend. The parent component
 * is notified of the new row count via the onUpdate callback.
 *
 * Props:
 *   datasetId: number — the dataset ID in SQLite
 *   rows: any[]       — current dataset rows
 *   onClose: () => void
 *   onUpdate: (newRowsCount: number) => void
 *
 * OWNER: pranz.m(pranjalMedhi)
 * ═══════════════════════════════════════════════════════════════════════
 */
import { useState } from 'react'
import { deleteDatasetRow } from '../api/dataset'

type Props = {
    datasetId: number
    rows: any[]
    onClose: () => void
    onUpdate: (newRowsCount: number) => void
}

export default function DatasetManager({ datasetId, rows, onClose, onUpdate }: Props) {
    const [localRows, setLocalRows] = useState(rows)
    const [deleting, setDeleting] = useState<number | null>(null)

    async function handleDelete(index: number, e: React.MouseEvent) {
        e.stopPropagation()
        if (!confirm('Delete this row?')) return

        setDeleting(index)
        try {
            const res = await deleteDatasetRow(datasetId, index)
            // remove from local
            const next = [...localRows]
            next.splice(index, 1)
            setLocalRows(next)
            onUpdate(res.rows)
        } catch (err) {
            alert('Failed to delete row')
        } finally {
            setDeleting(null)
        }
    }

    return (
        <div style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.5)', display: 'grid', placeItems: 'center', zIndex: 9999 }}>
            <div style={{ background: '#1e293b', width: '900px', height: '80vh', borderRadius: 8, display: 'flex', flexDirection: 'column', overflow: 'hidden', border: '1px solid #334155' }}>
                <div style={{ padding: 16, borderBottom: '1px solid #334155', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <h2 style={{ color: '#fff', margin: 0, fontSize: 18 }}>Manage Dataset ({localRows.length} rows)</h2>
                    <button onClick={onClose} style={{ background: 'transparent', border: 'none', color: '#94a3b8', cursor: 'pointer', fontSize: 24 }}>&times;</button>
                </div>

                <div style={{ flex: 1, overflow: 'auto', padding: 16 }}>
                    <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 13, color: '#e2e8f0' }}>
                        <thead>
                            <tr style={{ background: '#0f172a', textAlign: 'left' }}>
                                <th style={{ padding: 8 }}>#</th>
                                <th style={{ padding: 8 }}>Product</th>
                                <th style={{ padding: 8 }}>SKU/Code</th>
                                <th style={{ padding: 8 }}>Price</th>
                                <th style={{ padding: 8 }}>Image</th>
                                <th style={{ padding: 8 }}>Action</th>
                            </tr>
                        </thead>
                        <tbody>
                            {localRows.map((r, i) => (
                                <tr key={i} style={{ borderBottom: '1px solid #334155' }}>
                                    <td style={{ padding: 8, color: '#94a3b8' }}>{i}</td>
                                    <td style={{ padding: 8 }}>{r.product_name || r.name || r.description || '-'}</td>
                                    <td style={{ padding: 8 }}>{r.sku || r.code || r.sap_code || '-'}</td>
                                    <td style={{ padding: 8 }}>{r.mrp || r.price || '-'}</td>
                                    <td style={{ padding: 8 }}>
                                        {(r.embedded_image || r.image || r.image_url) ? (
                                            <span style={{ color: '#4ade80', fontSize: 11 }}>Has Image</span>
                                        ) : (
                                            <span style={{ color: '#ef4444', fontSize: 11 }}>No Image</span>
                                        )}
                                    </td>
                                    <td style={{ padding: 8 }}>
                                        <button
                                            onClick={(e) => handleDelete(i, e)}
                                            disabled={deleting === i}
                                            style={{ padding: '4px 8px', background: '#dc2626', color: '#fff', border: 'none', borderRadius: 4, cursor: 'pointer' }}
                                        >
                                            {deleting === i ? '...' : 'Delete'}
                                        </button>
                                    </td>
                                </tr>
                            ))}
                            {localRows.length === 0 && (
                                <tr>
                                    <td colSpan={6} style={{ padding: 32, textAlign: 'center', color: '#64748b' }}>No rows found</td>
                                </tr>
                            )}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    )
}
