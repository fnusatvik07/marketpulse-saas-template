import { supabase } from './lib/supabase'

const BASE = import.meta.env.VITE_API_URL || 'http://localhost:8080'
export const apiBase = BASE

// Attach the logged-in user's Supabase JWT to every backend call.
async function authHeaders() {
  const { data } = await supabase.auth.getSession()
  const token = data.session?.access_token
  return token ? { Authorization: `Bearer ${token}` } : {}
}

async function req(path, opts = {}) {
  const headers = {
    'Content-Type': 'application/json',
    ...(await authHeaders()),
    ...(opts.headers || {}),
  }
  const res = await fetch(`${BASE}${path}`, { ...opts, headers })
  if (res.status === 204) return null
  const body = await res.json().catch(() => ({}))
  if (!res.ok) throw new Error(body.detail || `${res.status} on ${path}`)
  return body
}

export const api = {
  signup: (email, password) =>
    req('/auth/signup', { method: 'POST', body: JSON.stringify({ email, password }) }),
  me: () => req('/me'),
  adminStats: () => req('/admin/stats'),
  adminTenants: () => req('/admin/tenants'),
  adminSetPlan: (id, plan) =>
    req(`/admin/tenants/${id}/plan`, { method: 'POST', body: JSON.stringify({ plan }) }),
  tenant: () => req('/me/tenant'),
  usage: () => req('/me/usage'),
  usageSeries: () => req('/me/usage/series'),
  setPlan: (plan) => req('/me/plan', { method: 'POST', body: JSON.stringify({ plan }) }),
  listKeys: () => req('/api-keys'),
  createKey: (name) => req('/api-keys', { method: 'POST', body: JSON.stringify({ name }) }),
  revokeKey: (id) => req(`/api-keys/${id}`, { method: 'DELETE' }),
}

// The public API call — authenticated with an API KEY (not the JWT), so it
// consumes the tenant's daily quota just like a real customer request.
export async function runExtract(apiKey, query, marketplace) {
  const res = await fetch(`${BASE}/v1/extract`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-API-Key': apiKey },
    body: JSON.stringify({ query, marketplace }),
  })
  const body = await res.json().catch(() => ({}))
  return { status: res.status, body }
}
