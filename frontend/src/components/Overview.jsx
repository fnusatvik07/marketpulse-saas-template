import { useEffect, useState } from 'react'
import { api } from '../api'

export default function Overview() {
  const [tenant, setTenant] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    api.tenant().then(setTenant).catch((e) => setError(e.message))
  }, [])

  if (error) return <div className="panel error">{error}</div>
  if (!tenant) return <div className="panel">Loading…</div>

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
          <div className="stat-value">{tenant.plan}</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Daily quota</div>
          <div className="stat-value">{tenant.daily_quota}</div>
        </div>
      </div>
      <p className="hint">Live usage metering arrives in the next level (rate limiting).</p>
    </div>
  )
}
