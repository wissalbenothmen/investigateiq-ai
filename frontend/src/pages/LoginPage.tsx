import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import axios from 'axios'
import { AlertCircle, Lock, Mail, ShieldCheck, Sparkles } from 'lucide-react'
import { Button } from '../design-system/Button'
import { useAuthStore } from '../store/authStore'

export const LoginPage: React.FC = () => {
  const [email, setEmail] = useState('admin@investigateiq.test')
  const [password, setPassword] = useState('Admin1234567!')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const setAuth = useAuthStore(s => s.setAuth)
  const navigate = useNavigate()

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    setError('')
    try {
      const form = new FormData()
      form.append('username', email)
      form.append('password', password)
      const res = await axios.post('/api/v1/auth/login', form)
      const me = await axios.get('/api/v1/auth/me', {
        headers: { Authorization: `Bearer ${res.data.access_token}` },
      })
      setAuth(res.data.access_token, me.data)
      navigate('/dashboard', { replace: true })
    } catch (err) {
      const status = (err as { response?: { status?: number } }).response?.status
      setError(status === 429 ? 'Too many login attempts — slow down.' : 'Invalid credentials')
    } finally { setLoading(false) }
  }

  return (
    <div className="min-h-screen flex items-center justify-center relative overflow-hidden bg-surface-50 text-zinc-100">
      <div className="absolute inset-0 bg-gradient-aurora" aria-hidden />
      <div className="absolute top-1/4 -left-32 w-96 h-96 bg-brand-600/20 rounded-full blur-3xl animate-pulse-slow pointer-events-none" aria-hidden />
      <div className="absolute bottom-1/4 -right-32 w-[28rem] h-[28rem] bg-accent-500/15 rounded-full blur-3xl animate-pulse-slow pointer-events-none" style={{ animationDelay: '1.5s' }} aria-hidden />
      <div className="absolute inset-0 iiq-grid-bg opacity-30 pointer-events-none" aria-hidden />

      <div className="relative z-10 w-full max-w-md mx-4 animate-slide-up">
        <div className="iiq-card shadow-glow-lg p-8">
          <div className="flex flex-col items-center mb-7">
            <div className="relative w-16 h-16 rounded-2xl bg-gradient-brand p-[1.5px] mb-4">
              <div className="w-full h-full rounded-2xl bg-surface-100 flex items-center justify-center">
                <ShieldCheck size={28} className="text-brand-300" aria-hidden />
              </div>
              <div className="absolute -inset-1 rounded-2xl bg-gradient-brand blur-lg opacity-40 animate-glow-pulse" aria-hidden />
            </div>
            <h1 className="text-2xl font-bold iiq-gradient-text tracking-tight">InvestigateIQ</h1>
            <p className="text-sm text-zinc-400 mt-1 flex items-center gap-1.5">
              <Sparkles size={12} className="text-brand-300" aria-hidden /> AI Investigative Intelligence
            </p>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label htmlFor="login-email" className="block text-2xs font-semibold text-zinc-400 mb-1.5 uppercase tracking-wider">Email</label>
              <div className="relative">
                <Mail size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-zinc-500" aria-hidden />
                <input
                  id="login-email"
                  type="email"
                  autoComplete="email"
                  value={email}
                  onChange={e => setEmail(e.target.value)}
                  required
                  className="w-full pl-9 pr-4 py-2.5 bg-surface-50/80 border border-surface-400/60 rounded-lg text-zinc-100 placeholder-zinc-500 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500 focus:border-transparent transition-all"
                  placeholder="investigator@agency.gov"
                />
              </div>
            </div>

            <div>
              <label htmlFor="login-password" className="block text-2xs font-semibold text-zinc-400 mb-1.5 uppercase tracking-wider">Password</label>
              <div className="relative">
                <Lock size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-zinc-500" aria-hidden />
                <input
                  id="login-password"
                  type="password"
                  autoComplete="current-password"
                  value={password}
                  onChange={e => setPassword(e.target.value)}
                  required
                  className="w-full pl-9 pr-4 py-2.5 bg-surface-50/80 border border-surface-400/60 rounded-lg text-zinc-100 placeholder-zinc-500 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500 focus:border-transparent transition-all"
                  placeholder="••••••••••••"
                />
              </div>
            </div>

            {error && (
              <div role="alert" aria-live="polite" className="flex items-center gap-2 text-danger-400 text-sm bg-danger-500/10 border border-danger-500/30 rounded-lg px-3 py-2">
                <AlertCircle size={14} aria-hidden />{error}
              </div>
            )}

            <Button type="submit" loading={loading} size="lg" className="w-full">
              {loading ? 'Authenticating…' : 'Sign In'}
            </Button>
          </form>

          <div className="mt-6 flex items-center justify-center gap-2 text-2xs uppercase tracking-wider text-zinc-500">
            <ShieldCheck size={10} className="text-success-500" aria-hidden />
            <span>End-to-end audit · TLS 1.3 · JWT HS256</span>
          </div>
        </div>

        <p className="text-center text-xs text-zinc-500 mt-6">
          Demo: <span className="font-mono text-zinc-400">admin@investigateiq.test / Admin1234567!</span>
        </p>
      </div>
    </div>
  )
}
