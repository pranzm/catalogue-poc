/**
 * ═══════════════════════════════════════════════════════════════════════
 * ChangePasswordModal.tsx — Admin Password Change Form
 * ═══════════════════════════════════════════════════════════════════════
 * Modal overlay that allows the authenticated admin to change their
 * password. Requires the current password for security verification.
 *
 * Validation:
 *   - New password must be at least 8 characters
 *   - New password and confirmation must match
 *
 * Calls POST /api/auth/change-password via the onSubmit callback
 * (which is implemented in App.tsx).
 *
 * Props:
 *   onClose: () => void
 *   onSubmit: (currentPassword, newPassword) => Promise<void>
 *
 * OWNER: pranz.m(pranjalMedhi)
 * ═══════════════════════════════════════════════════════════════════════
 */
import { useState, type FormEvent } from 'react'

type Props = {
  onClose: () => void
  onSubmit: (currentPassword: string, newPassword: string) => Promise<void>
}

export default function ChangePasswordModal({ onClose, onSubmit }: Props) {
  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string>()
  const [done, setDone] = useState(false)

  async function handleSubmit(e: FormEvent) {
    e.preventDefault()
    setError(undefined)
    setDone(false)
    if (newPassword.length < 8) {
      setError('New password must be at least 8 characters')
      return
    }
    if (newPassword !== confirmPassword) {
      setError('New password and confirm password do not match')
      return
    }
    setSaving(true)
    try {
      await onSubmit(currentPassword, newPassword)
      setCurrentPassword('')
      setNewPassword('')
      setConfirmPassword('')
      setDone(true)
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to change password')
    } finally {
      setSaving(false)
    }
  }

  return (
    <div style={{ position: 'fixed', inset: 0, background: 'rgba(2,6,23,0.55)', display: 'grid', placeItems: 'center', zIndex: 1000 }}>
      <div style={{ width: 460, maxWidth: '92vw', background: '#fff', borderRadius: 12, border: '1px solid #e2e8f0', boxShadow: '0 20px 50px rgba(2,6,23,0.25)' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '16px 18px', borderBottom: '1px solid #e2e8f0' }}>
          <div style={{ fontSize: 18, fontWeight: 700, color: '#0f172a' }}>Change Admin Password</div>
          <button onClick={onClose} style={{ border: 'none', background: 'transparent', fontSize: 20, cursor: 'pointer', color: '#64748b' }}>×</button>
        </div>
        <form onSubmit={handleSubmit} style={{ padding: 18 }}>
          <label style={{ display: 'block', fontSize: 12, fontWeight: 600, color: '#334155', marginBottom: 6 }}>Current Password</label>
          <input type="password" value={currentPassword} onChange={(e) => setCurrentPassword(e.target.value)} style={{ width: '100%', marginBottom: 12, padding: 10, borderRadius: 8, border: '1px solid #cbd5e1' }} />

          <label style={{ display: 'block', fontSize: 12, fontWeight: 600, color: '#334155', marginBottom: 6 }}>New Password</label>
          <input type="password" value={newPassword} onChange={(e) => setNewPassword(e.target.value)} style={{ width: '100%', marginBottom: 12, padding: 10, borderRadius: 8, border: '1px solid #cbd5e1' }} />

          <label style={{ display: 'block', fontSize: 12, fontWeight: 600, color: '#334155', marginBottom: 6 }}>Confirm New Password</label>
          <input type="password" value={confirmPassword} onChange={(e) => setConfirmPassword(e.target.value)} style={{ width: '100%', marginBottom: 12, padding: 10, borderRadius: 8, border: '1px solid #cbd5e1' }} />

          {error && <div style={{ color: '#dc2626', fontSize: 13, marginBottom: 10 }}>{error}</div>}
          {done && <div style={{ color: '#059669', fontSize: 13, marginBottom: 10 }}>Password updated. The new password is stored as a bcrypt hash.</div>}

          <div style={{ display: 'flex', gap: 8, justifyContent: 'flex-end' }}>
            <button type="button" onClick={onClose} style={{ padding: '8px 12px', borderRadius: 8, border: '1px solid #cbd5e1', background: '#fff', cursor: 'pointer' }}>Close</button>
            <button type="submit" disabled={saving} style={{ padding: '8px 12px', borderRadius: 8, border: '1px solid #4f46e5', background: '#4f46e5', color: '#fff', cursor: 'pointer', fontWeight: 600 }}>
              {saving ? 'Saving…' : 'Update Password'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
