import { useEffect, useState } from 'react'
import { api, apiBase } from '../api'

export default function ApiKeys() {
  const [keys, setKeys] = useState([])
  const [error, setError] = useState('')
  const [name, setName] = useState('')
  const [newKey, setNewKey] = useState(null)
  const [busy, setBusy] = useState(false)

  const load = () => api.listKeys().then(setKeys).catch((e) => setError(e.message))
  useEffect(() => { load() }, [])

  const create = async (e) => {
    e.preventDefault()
    if (!name.trim()) return
    setBusy(true)
    setError('')
    try {
      const k = await api.createKey(name.trim())
      setNewKey(k)
      setName('')
      load()
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }

  const revoke = async (id) => {
    if (!confirm('Revoke this key? Any app using it stops working immediately.')) return
    await api.revokeKey(id)
    load()
  }

  return (
    <div>
      <h2 className="page-title">API Keys</h2>
      <p className="hint">
        Call the API from your own backend:{' '}
        <code>curl -H "X-API-Key: YOUR_KEY" {apiBase}/v1/whoami</code>
      </p>

      <form className="keyform" onSubmit={create}>
        <input
          placeholder="Key name (e.g. production)"
          value={name}
          onChange={(e) => setName(e.target.value)}
        />
        <button className="btn-primary" disabled={busy}>Create key</button>
      </form>

      {error && <div className="panel error">{error}</div>}

      {newKey && (
        <div className="reveal-card">
          <div className="reveal-title">Copy your key now — you won't see it again</div>
          <code className="reveal-key">{newKey.key}</code>
          <div className="reveal-actions">
            <button className="link" onClick={() => navigator.clipboard.writeText(newKey.key)}>Copy key</button>
            <button
              className="link"
              onClick={() => navigator.clipboard.writeText(`curl -H "X-API-Key: ${newKey.key}" ${apiBase}/v1/whoami`)}
            >Copy curl</button>
            <button className="link" onClick={() => setNewKey(null)}>Dismiss</button>
          </div>
        </div>
      )}

      <table className="keys-table">
        <thead>
          <tr><th>Name</th><th>Prefix</th><th>Used today</th><th>Created</th><th>Last used</th><th></th></tr>
        </thead>
        <tbody>
          {keys.length === 0 && (
            <tr><td colSpan="6" className="empty">No keys yet — create one above.</td></tr>
          )}
          {keys.map((k) => (
            <tr key={k.id} className={k.revoked ? 'revoked' : ''}>
              <td>{k.name}</td>
              <td><code>{k.key_prefix}…</code></td>
              <td><span className="key-usage">{k.used_today ?? 0}</span></td>
              <td>{new Date(k.created_at).toLocaleDateString()}</td>
              <td>{k.last_used_at ? new Date(k.last_used_at).toLocaleString() : '—'}</td>
              <td>
                {k.revoked
                  ? <span className="badge">revoked</span>
                  : <button className="link danger" onClick={() => revoke(k.id)}>Revoke</button>}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
