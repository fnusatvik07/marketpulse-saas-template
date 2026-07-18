export default function Sidebar({ page, setPage, email, isAdmin, onSignOut }) {
  const items = [
    ['overview', 'Overview'],
    ['playground', 'Playground'],
    ['api-keys', 'API Keys'],
    ['developer', 'API'],
  ]
  if (isAdmin) items.push(['admin', 'Admin'])

  return (
    <aside className="sidebar">
      <div className="wordmark">
        <h1>Market<span className="tick">Pulse</span></h1>
        <div className="sub">{isAdmin ? 'Admin console' : 'Developer dashboard'}</div>
      </div>

      <nav className="nav">
        {items.map(([key, label]) => (
          <button
            key={key}
            className={`nav-item ${page === key ? 'active' : ''} ${key === 'admin' ? 'admin' : ''}`}
            onClick={() => setPage(key)}
          >
            {label}
          </button>
        ))}
      </nav>

      <div className="sidebar-foot">
        <div className="user-email" title={email}>{email}</div>
        <button className="link" onClick={onSignOut}>Sign out</button>
      </div>
    </aside>
  )
}
