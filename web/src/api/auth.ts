/**
 * ═══════════════════════════════════════════════════════════════════════
 * api/auth.ts — Authentication API Client
 * ═══════════════════════════════════════════════════════════════════════
 * Frontend API functions for user authentication (login, verify, password).
 *
 * Auth Flow:
 *   1. User enters credentials → login() returns JWT token
 *   2. Token stored in localStorage by App.tsx
 *   3. axios interceptor attaches "Authorization: Bearer <token>" to every request
 *   4. On page load, verifyAuth() checks if saved token is still valid
 *
 * These functions call the corresponding backend endpoints defined in:
 *   app/app/routers/auth.py
 *
 * OWNER: pranz.m(pranjalMedhi)
 * ═══════════════════════════════════════════════════════════════════════
 */

import axios from 'axios'

/** Response shape from the login endpoint */
export type LoginResponse = {
  token: string      // JWT token (8-hour expiry)
  username: string   // Authenticated username
}

/**
 * Exchange username + password for a JWT token.
 *
 * Calls: POST /api/auth/login
 * On success: returns { token, username }
 * On failure: throws with 401 status
 */
export async function login(username: string, password: string): Promise<LoginResponse> {
  const res = await axios.post('/api/auth/login', { username, password })
  return res.data
}

/**
 * Check if the current JWT token (from localStorage) is still valid.
 * Called on page load to decide whether to show login or main app.
 *
 * Calls: GET /api/auth/verify
 * On success: returns { ok: true, username }
 * On failure: throws with 401 (token expired or invalid)
 */
export async function verifyAuth(): Promise<{ ok: boolean; username: string }> {
  const res = await axios.get('/api/auth/verify')
  return res.data
}

/**
 * Change the authenticated user's password.
 *
 * Calls: POST /api/auth/change-password
 * Requires: current password for security verification
 */
export async function changePassword(currentPassword: string, newPassword: string): Promise<{ ok: boolean }> {
  const res = await axios.post('/api/auth/change-password', { currentPassword, newPassword })
  return res.data
}
