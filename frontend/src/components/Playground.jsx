import { useEffect, useState } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { api, runExtract } from '../api'
import ProductCard from './ProductCard.jsx'

const MARKETS = [
  ['in', 'India · amazon.in'],
  ['com', 'United States · amazon.com'],
  ['co.uk', 'UK · amazon.co.uk'],
  ['de', 'Germany · amazon.de'],
  ['ca', 'Canada · amazon.ca'],
  ['com.au', 'Australia · amazon.com.au'],
  ['ae', 'UAE · amazon.ae'],
  ['co.jp', 'Japan · amazon.co.jp'],
]
const EXAMPLES = [
  'Find wireless earbuds under 1500 and show the top 3 with prices',
  'Search for a mechanical keyboard and compare the top ratings',
  'Get full details for the best-selling power bank',
]

export default function Playground() {
  const [apiKey, setApiKey] = useState(localStorage.getItem('mp_key') || '')
  const [query, setQuery] = useState(EXAMPLES[0])
  const [market, setMarket] = useState('in')
  const [busy, setBusy] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [usage, setUsage] = useState(null)

  const loadUsage = () => api.usage().then(setUsage).catch(() => {})
  useEffect(() => { loadUsage() }, [])

  const saveKey = (v) => { setApiKey(v); localStorage.setItem('mp_key', v) }

  const run = async () => {
    if (!apiKey) { setError('Paste an API key first — create one on the API Keys tab.'); return }
    setBusy(true); setError(''); setResult(null)
    try {
      const { status, body } = await runExtract(apiKey, query, market)
      if (status >= 400) setError(body.detail || `Error ${status}`)
      else setResult(body)
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
      loadUsage() // watch the quota tick down
    }
  }

  const products = []
  if (result) {
    for (const s of result.steps || []) {
      if (s.result && s.result.products) products.push(...s.result.products)
      else if (s.result && s.result.product) products.push(s.result.product)
      else if (s.result && Array.isArray(s.result.competitors)) products.push(...s.result.competitors)
    }
  }

  return (
    <div>
      <h2 className="page-title">Playground</h2>
      <p className="hint">
        Ask a market-research question — it runs the live agent via <code>/v1/extract</code> using
        your API key, and <b>consumes your daily quota</b> each time.
      </p>

      <div className="pg-keyrow">
        <input className="key-input" placeholder="Paste your API key (mp_live_...)"
               value={apiKey} onChange={(e) => saveKey(e.target.value)} />
        {usage && (
          <span className={`usage-pill ${usage.used >= usage.limit ? 'over' : ''}`}>
            {usage.used} / {usage.limit} today · {usage.plan}
          </span>
        )}
      </div>

      <div className="pg-row">
        <select value={market} onChange={(e) => setMarket(e.target.value)} className="pg-select">
          {MARKETS.map(([k, l]) => <option key={k} value={k}>{l}</option>)}
        </select>
      </div>

      <textarea className="pg-query" rows={3} value={query}
                onChange={(e) => setQuery(e.target.value)} />

      <div className="pg-examples">
        {EXAMPLES.map((x) => (
          <button key={x} className="chip" onClick={() => setQuery(x)}>{x}</button>
        ))}
      </div>

      <button className="btn-primary" onClick={run} disabled={busy}>
        {busy ? 'Running the agent…' : 'Run query'}
      </button>

      {error && <div className="panel error" style={{ marginTop: 16 }}>{error}</div>}

      {result && (
        <div className="pg-result">
          <div className="pg-meta">
            {result.mock ? '⚠️ mock data' : '🟢 live Amazon data'} · {result.marketplace} ·
            tools: {(result.steps || []).map((s) => s.tool).join(', ') || 'none'}
          </div>
          {products.length > 0 && (
            <div className="card-grid">
              {products.slice(0, 12).map((p, i) => <ProductCard key={i} p={p} />)}
            </div>
          )}
          <div className="pg-answer">
            <ReactMarkdown remarkPlugins={[remarkGfm]}>{result.answer || ''}</ReactMarkdown>
          </div>
        </div>
      )}
    </div>
  )
}
