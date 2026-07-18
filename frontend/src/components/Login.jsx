import { useState } from 'react'
import { supabase } from '../lib/supabase'
import { api } from '../api'

export default function Login() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [showPw, setShowPw] = useState(false)
  const [mode, setMode] = useState('signin')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const isSignup = mode === 'signup'

  const submit = async (e) => {
    e.preventDefault()
    setError('')
    if (isSignup && password !== confirm) {
      setError('Passwords do not match.')
      return
    }
    setBusy(true)
    try {
      if (isSignup) {
        // Create the user via our backend (auto-confirmed), then sign in.
        await api.signup(email, password)
      }
      const { error } = await supabase.auth.signInWithPassword({ email, password })
      if (error) throw error
      // success: the auth listener in App.jsx swaps to the dashboard.
    } catch (err) {
      setError(err.message || 'Something went wrong.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="auth-wrap">
      <div className="auth-card">
        <div className="wordmark">
          <h1>Market<span className="tick">Pulse</span></h1>
          <div className="sub">Developer dashboard</div>
        </div>
        <form onSubmit={submit} className="auth-form">
          <input type="email" placeholder="you@example.com" value={email}
                 onChange={(e) => setEmail(e.target.value)} required />

          <div className="pw-row">
            <input type={showPw ? 'text' : 'password'} placeholder="Password" value={password}
                   onChange={(e) => setPassword(e.target.value)} required minLength={6} />
            <button type="button" className="pw-toggle" onClick={() => setShowPw(!showPw)}>
              {showPw ? 'Hide' : 'Show'}
            </button>
          </div>

          {isSignup && (
            <input type={showPw ? 'text' : 'password'} placeholder="Confirm password"
                   value={confirm} onChange={(e) => setConfirm(e.target.value)} required minLength={6} />
          )}

          {error && <div className="auth-error">{error}</div>}
          <button className="btn-primary" disabled={busy}>
            {busy ? '…' : isSignup ? 'Create account' : 'Sign in'}
          </button>
        </form>
        <div className="auth-toggle">
          {isSignup ? 'Have an account? ' : 'New here? '}
          <button className="link" onClick={() => { setMode(isSignup ? 'signin' : 'signup'); setError('') }}>
            {isSignup ? 'Sign in' : 'Create an account'}
          </button>
        </div>
      </div>
    </div>
  )
}
