import { useEffect, useState } from 'react'
import { supabase } from './lib/supabase'
import Login from './components/Login.jsx'
import Sidebar from './components/Sidebar.jsx'
import Overview from './components/Overview.jsx'
import ApiKeys from './components/ApiKeys.jsx'
import Developer from './components/Developer.jsx'
import Playground from './components/Playground.jsx'

export default function App() {
  const [session, setSession] = useState(null)
  const [loading, setLoading] = useState(true)
  const [page, setPage] = useState('overview')

  useEffect(() => {
    supabase.auth.getSession().then(({ data }) => {
      setSession(data.session)
      setLoading(false)
    })
    const { data: sub } = supabase.auth.onAuthStateChange((_e, s) => setSession(s))
    return () => sub.subscription.unsubscribe()
  }, [])

  if (loading) return <div className="loading-screen">Loading…</div>
  if (!session) return <Login />

  return (
    <div className="app">
      <Sidebar
        page={page}
        setPage={setPage}
        email={session.user.email}
        onSignOut={() => supabase.auth.signOut()}
      />
      <main className="content">
        {page === 'overview' && <Overview />}
        {page === 'playground' && <Playground />}
        {page === 'api-keys' && <ApiKeys />}
        {page === 'developer' && <Developer />}
      </main>
    </div>
  )
}
