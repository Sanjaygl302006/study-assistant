import React, { useState } from 'react'
import { GraduationCap, Lock, Mail, User } from 'lucide-react'
import { api, setToken } from '../api'

export default function AuthModal({ onAuthenticated }) {
  const [mode, setMode] = useState('login')
  const [email, setEmail] = useState('')
  const [fullName, setFullName] = useState('')
  const [password, setPassword] = useState('')
  const [allowAi, setAllowAi] = useState(false)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function submit(e) {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      const path = mode === 'login' ? '/api/auth/login' : '/api/auth/register'
      const payload =
        mode === 'login'
          ? { email, password }
          : { email, full_name: fullName, password, allow_external_ai: allowAi }
      const data = await api.post(path, payload)
      setToken(data.access_token)
      onAuthenticated(data.user)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center sidebar-glow p-4">
      <div className="w-full max-w-md rounded-2xl bg-white dark:bg-slate-900 border border-emerald-200/40 dark:border-emerald-900 shadow-2xl p-8">
        <div className="flex items-center gap-3 mb-6">
          <div className="h-12 w-12 rounded-xl bg-gradient-to-br from-emerald-500 to-green-700 text-white flex items-center justify-center shadow-lg">
            <GraduationCap size={26} />
          </div>
          <div>
            <h1 className="text-xl font-bold tracking-tight text-slate-900 dark:text-white">
              StudyMind AI
            </h1>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Intelligent Study &amp; Exam Prediction Platform
            </p>
          </div>
        </div>

        <div className="flex rounded-xl bg-emerald-50 dark:bg-slate-800 p-1 mb-5 text-sm font-semibold">
          <button
            type="button"
            onClick={() => setMode('login')}
            className={`flex-1 py-1.5 rounded-lg transition ${
              mode === 'login'
                ? 'bg-emerald-700 text-white shadow'
                : 'text-emerald-800 dark:text-slate-400'
            }`}
          >
            Sign In
          </button>
          <button
            type="button"
            onClick={() => setMode('register')}
            className={`flex-1 py-1.5 rounded-lg transition ${
              mode === 'register'
                ? 'bg-emerald-700 text-white shadow'
                : 'text-emerald-800 dark:text-slate-400'
            }`}
          >
            Create Account
          </button>
        </div>

        <form onSubmit={submit} className="space-y-4">
          {mode === 'register' && (
            <label className="block">
              <span className="text-xs font-medium text-slate-600 dark:text-slate-300">
                Full Name
              </span>
              <div className="mt-1 relative">
                <User size={16} className="absolute left-3 top-2.5 text-slate-400" />
                <input
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Aarav Sharma"
                  className="w-full pl-9 pr-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500"
                />
              </div>
            </label>
          )}

          <label className="block">
            <span className="text-xs font-medium text-slate-600 dark:text-slate-300">Email</span>
            <div className="mt-1 relative">
              <Mail size={16} className="absolute left-3 top-2.5 text-slate-400" />
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="demo@studymind.edu"
                className="w-full pl-9 pr-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500"
              />
            </div>
          </label>

          <label className="block">
            <span className="text-xs font-medium text-slate-600 dark:text-slate-300">Password</span>
            <div className="mt-1 relative">
              <Lock size={16} className="absolute left-3 top-2.5 text-slate-400" />
              <input
                type="password"
                required
                minLength={6}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Min 6 characters"
                className="w-full pl-9 pr-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500"
              />
            </div>
          </label>

          {mode === 'register' && (
            <label className="flex items-start gap-2 text-xs text-slate-600 dark:text-slate-400">
              <input
                type="checkbox"
                checked={allowAi}
                onChange={(e) => setAllowAi(e.target.checked)}
                className="mt-0.5 rounded border-slate-300 text-emerald-600"
              />
              <span>
                Allow sending selected uploaded document excerpts to Google Gemini API when online.
              </span>
            </label>
          )}

          {error && (
            <div className="text-xs text-rose-600 dark:text-rose-400 bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-900 rounded-lg p-2.5">
              {error}
            </div>
          )}

          <button
            disabled={loading}
            className="w-full py-2.5 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white font-semibold text-sm transition shadow-sm disabled:opacity-60"
          >
            {loading ? 'Please wait...' : mode === 'login' ? 'Sign In' : 'Create Account'}
          </button>
        </form>
      </div>
    </div>
  )
}
