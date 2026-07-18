import { useState } from 'react'
import { apiBase } from '../api'

export default function Developer() {
  const [key, setKey] = useState('')
  const [result, setResult] = useState(null)
  const [busy, setBusy] = useState(false)

  const curl = `curl -H "X-API-Key: ${key || 'YOUR_API_KEY'}" ${apiBase}/v1/whoami`

  const send = async () => {
    setBusy(true)
    setResult(null)
    try {
      const res = await fetch(`${apiBase}/v1/whoami`, { headers: { 'X-API-Key': key } })
      const body = await res.json().catch(() => ({}))
      setResult({ status: res.status, body })
    } catch (e) {
      setResult({ status: 'error', body: { error: e.message } })
    } finally {
      setBusy(false)
    }
  }

  return (
    <div>
      <h2 className="page-title">API</h2>
      <p className="hint">
        Call the API from your own backend with an API key — no login needed. Paste a key you
        created on the API Keys tab to build a ready-to-run request.
      </p>

      <div className="panel doc-panel">
        <div className="doc-row"><span className="method">GET</span><code>{apiBase}/v1/whoami</code></div>
        <div className="doc-label">Required header</div>
        <code className="doc-code">X-API-Key: YOUR_API_KEY</code>
      </div>

      <label className="doc-label">Your API key</label>
      <input
        className="key-input"
        placeholder="mp_live_..."
        value={key}
        onChange={(e) => setKey(e.target.value)}
      />

      <label className="doc-label">Copy into your terminal or Postman</label>
      <div className="curl-block">
        <pre>{curl}</pre>
        <button className="link" onClick={() => navigator.clipboard.writeText(curl)}>Copy</button>
      </div>

      <button className="btn-primary" disabled={!key || busy} onClick={send}>
        {busy ? 'Sending…' : 'Send test request'}
      </button>

      {result && (
        <div className="result-block">
          <div className="doc-label">Response · HTTP {result.status}</div>
          <pre>{JSON.stringify(result.body, null, 2)}</pre>
        </div>
      )}

      <div className="postman-note">
        <strong>In Postman:</strong> method <code>GET</code>, URL <code>{apiBase}/v1/whoami</code>,
        add a header <code>X-API-Key</code> set to your key, then Send.
      </div>
    </div>
  )
}
