import { useEffect, useState } from 'react'
import { api } from '../api'

export default function Overview() {
  const [tenant, setTenant] = useState(null)
  const [usage, setUsage] = useState(null)
  const [error, setError] = useState('')
  const [showPay, setShowPay] = useState(false)
  const [busy, setBusy] = useState(false)

  const load = async () => {
    try {
      const [t, u] = await Promise.all([api.tenant(), api.usage()])
      setTenant(t)
      setUsage(u)
    } catch (e) {
      setError(e.message)
    }
  }
  useEffect(() => { load() }, [])

  const pay = async () => {
    setBusy(true)
    try {
      await api.setPlan('pro')
      setShowPay(false)
      await load()
    } finally {
      setBusy(false)
    }
  }
  const downgrade = async () => {
    await api.setPlan('free')
    await load()
  }

  if (error) return <div className="panel error">{error}</div>
  if (!tenant || !usage) return <div className="panel">Loading…</div>

  const pct = Math.min(100, Math.round((usage.used / usage.limit) * 100))
  const over = usage.used >= usage.limit
  const isPro = tenant.plan === 'pro'

  return (
    <div>
      <h2 className="page-title">Overview</h2>

      <div className="stat-grid">
        <div className="stat-card">
          <div className="stat-label">Workspace</div>
          <div className="stat-value">{tenant.name}</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Plan</div>
          <div className="stat-value">
            <span className={`plan-badge ${isPro ? 'pro' : 'free'}`}>{tenant.plan}</span>
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Today’s usage</div>
          <div className="stat-value">{usage.used} / {usage.limit}</div>
          <div className="usage-bar"><span className={over ? 'over' : ''} style={{ width: pct + '%' }} /></div>
        </div>
      </div>

      {!isPro ? (
        <div className="upsell">
          <div>
            <div className="upsell-title">You’re on the Free plan — {usage.limit} requests/day</div>
            <div className="upsell-sub">Upgrade to Pro for 1,000 requests/day.</div>
          </div>
          <button className="btn-primary" onClick={() => setShowPay(true)}>Upgrade to Pro</button>
        </div>
      ) : (
        <div className="upsell pro">
          <div>
            <div className="upsell-title">You’re on Pro 🎉 — 1,000 requests/day</div>
            <div className="upsell-sub">(Demo) reset to Free to run the limit demo again.</div>
          </div>
          <button className="link" onClick={downgrade}>Downgrade to Free</button>
        </div>
      )}

      {showPay && (
        <div className="modal-overlay" onClick={() => setShowPay(false)}>
          <div className="modal" onClick={(e) => e.stopPropagation()}>
            <h3>Upgrade to Pro</h3>
            <div className="price">$49<span>/mo</span></div>
            <ul className="plan-feats">
              <li>1,000 requests / day</li>
              <li>Priority extraction</li>
              <li>Email support</li>
            </ul>
            <input className="key-input" placeholder="Card number (demo — not charged)" disabled />
            <button className="btn-primary pay-btn" onClick={pay} disabled={busy}>
              {busy ? 'Processing…' : 'Pay $49'}
            </button>
            <button className="link" onClick={() => setShowPay(false)}>Cancel</button>
            <div className="demo-note">
              Demo only — no real charge. Clicking <b>Pay</b> just flips your plan in the database.
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
