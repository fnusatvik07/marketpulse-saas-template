import { useEffect, useState } from 'react'
import { api } from '../api'

export default function Admin() {
  const [stats, setStats] = useState(null)
  const [tenants, setTenants] = useState([])
  const [error, setError] = useState('')
  const [busyId, setBusyId] = useState(null)

  const load = async () => {
    try {
      const [s, t] = await Promise.all([api.adminStats(), api.adminTenants()])
      setStats(s)
      setTenants(t)
    } catch (e) {
      setError(e.message)
    }
  }
  useEffect(() => { load() }, [])

  const setPlan = async (id, plan) => {
    setBusyId(id)
    try {
      await api.adminSetPlan(id, plan)
      await load()
    } catch (e) {
      setError(e.message)
    } finally {
      setBusyId(null)
    }
  }

  if (error) return <div className="panel error">{error}</div>
  if (!stats) return <div className="panel">Loading…</div>

  const cards = [
    ['Tenants', stats.tenants],
    ['Paid', stats.paid],
    ['Active keys', stats.active_keys],
    ['Calls today', stats.calls_today],
    ['Calls total', stats.calls_total],
  ]

  return (
    <div>
      <h2 className="page-title">Admin</h2>
      <p className="hint">Operator view — every customer, and the power to change any plan.</p>

      <div className="stat-grid admin-stats">
        {cards.map(([label, val]) => (
          <div className="stat-card" key={label}>
            <div className="stat-label">{label}</div>
            <div className="stat-value">{val}</div>
          </div>
        ))}
      </div>

      <table className="keys-table admin-table">
        <thead>
          <tr>
            <th>Owner</th><th>Workspace</th><th>Plan</th><th>Quota</th>
            <th>Used today</th><th>Keys</th><th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {tenants.map((t) => (
            <tr key={t.id}>
              <td>{t.owner_email}</td>
              <td>{t.name}</td>
              <td><span className={`plan-badge ${t.plan === 'pro' ? 'pro' : 'free'}`}>{t.plan}</span></td>
              <td>{t.daily_quota}</td>
              <td>{t.used_today}</td>
              <td>{t.active_keys}</td>
              <td>
                {t.plan === 'free' ? (
                  <button className="link" disabled={busyId === t.id} onClick={() => setPlan(t.id, 'pro')}>
                    {busyId === t.id ? '…' : 'Upgrade → Pro'}
                  </button>
                ) : (
                  <button className="link danger" disabled={busyId === t.id} onClick={() => setPlan(t.id, 'free')}>
                    {busyId === t.id ? '…' : 'Downgrade → Free'}
                  </button>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
