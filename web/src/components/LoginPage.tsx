/**
 * ═══════════════════════════════════════════════════════════════════════
 * LoginPage.tsx — Authentication Gate
 * ═══════════════════════════════════════════════════════════════════════
 * Full-page login form shown when the user is not authenticated.
 * Collects username and password, calls POST /api/auth/login,
 * and passes the JWT token up to App.tsx via onSuccess callback.
 *
 * Default credentials are pre-filled for development convenience.
 * The password is bcrypt-hashed on the backend.
 *
 * Props:
 *   onSuccess: ({ token, username }) => void — called with JWT on success
 *
 * OWNER: pranz.m(pranjalMedhi)
 * ═══════════════════════════════════════════════════════════════════════
 */
import { useState, type FormEvent } from 'react'
import { login } from '../api/auth'

type Props = {
  onSuccess: (data: { token: string; username: string }) => void
}

export default function LoginPage({ onSuccess }: Props) {
  const [username, setUsername] = useState('admin')
  const [password, setPassword] = useState('Admin123@()')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string>()

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    setLoading(true)
    setError(undefined)
    try {
      const res = await login(username.trim(), password)
      onSuccess(res)
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Login failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div style={{ minHeight: '100vh', display: 'grid', placeItems: 'center', background: 'linear-gradient(180deg, #e2e8f0, #f8fafc)' }}>
      <form onSubmit={onSubmit} style={{ width: 420, maxWidth: '92vw', background: '#fff', border: '1px solid #e2e8f0', borderRadius: 12, padding: 24, boxShadow: '0 20px 40px rgba(15,23,42,0.08)' }}>
        <div style={{ fontSize: 24, fontWeight: 700, color: '#0f172a', marginBottom: 6 }}>Catalogue Editor Login</div>
        <div style={{ fontSize: 13, color: '#64748b', marginBottom: 20 }}>
          Default admin password is bcrypt-hashed in the backend and can be changed after login.
        </div>

        <label style={{ display: 'block', fontSize: 12, fontWeight: 600, color: '#334155', marginBottom: 6 }}>Username</label>
        <input
          value={username}
          onChange={(e) => setUsername(e.target.value)}
          autoComplete="username"
          style={{ width: '100%', marginBottom: 14, padding: 10, borderRadius: 8, border: '1px solid #cbd5e1' }}
        />

        <label style={{ display: 'block', fontSize: 12, fontWeight: 600, color: '#334155', marginBottom: 6 }}>Password</label>
        <input
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          autoComplete="current-password"
          style={{ width: '100%', marginBottom: 14, padding: 10, borderRadius: 8, border: '1px solid #cbd5e1' }}
        />

        {error && <div style={{ marginBottom: 12, color: '#dc2626', fontSize: 13 }}>{error}</div>}

        <button
          type="submit"
          disabled={loading}
          style={{ width: '100%', padding: '10px 12px', borderRadius: 8, border: '1px solid #4f46e5', background: '#4f46e5', color: '#fff', fontWeight: 600, cursor: 'pointer' }}
        >
          {loading ? 'Signing in…' : 'Sign In'}
        </button>
      </form>
    </div>
  )
}
