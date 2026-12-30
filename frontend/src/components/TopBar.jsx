import React from 'react'
import { Brain, LogOut, Moon, ShieldCheck, Sun, Wifi, WifiOff } from 'lucide-react'

export default function TopBar({
  user,
  status,
  dark,
  onToggleDark,
  onChangeMode,
  onToggleConsent,
  onLogout,
}) {
  const isOnline = status?.effective_mode === 'online'

  return (
    <header className="h-14 shrink-0 px-4 border-b border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 flex items-center justify-between gap-4">
      <div className="flex items-center gap-2.5 min-w-0">
        <div className="h-8 w-8 rounded-lg bg-indigo-600 text-white flex items-center justify-center shrink-0">
          <Brain size={18} />
        </div>
        <div className="truncate">
          <div className="font-semibold text-sm leading-tight truncate">StudyMind AI</div>
          <div className="text-[11px] text-slate-500 dark:text-slate-400 truncate">
            DB: {status?.database_backend || 'sqlite'} · No Local LLM
          </div>
        </div>
      </div>

      <div className="flex items-center gap-2.5 flex-wrap">
        <div
          className={`flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium border ${
            isOnline
              ? 'bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-950/40 dark:text-emerald-300 dark:border-emerald-800'
              : 'bg-amber-50 text-amber-700 border-amber-200 dark:bg-amber-950/40 dark:text-amber-300 dark:border-amber-800'
          }`}
        >
          {isOnline ? <Wifi size={13} /> : <WifiOff size={13} />}
          <span>{isOnline ? 'Online (Gemini)' : 'Offline (ML/NLP)'}</span>
        </div>

        <select
          value={status?.mode_preference || 'auto'}
          onChange={(e) => onChangeMode(e.target.value)}
          className="text-xs rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-2 py-1"
          title="Operating mode"
        >
          <option value="auto">Mode: Auto</option>
          <option value="online">Mode: Online</option>
          <option value="offline">Mode: Offline</option>
        </select>

        <button
          onClick={onToggleConsent}
          title="Toggle permission to send uploaded document excerpts to Google Gemini API"
          className={`flex items-center gap-1 text-xs px-2.5 py-1 rounded-lg border transition ${
            user?.allow_external_ai
              ? 'bg-indigo-50 text-indigo-700 border-indigo-200 dark:bg-indigo-950/40 dark:text-indigo-300 dark:border-indigo-800'
              : 'bg-slate-100 text-slate-600 border-slate-200 dark:bg-slate-800 dark:text-slate-400 dark:border-slate-700'
          }`}
        >
          <ShieldCheck size={13} />
          <span className="hidden sm:inline">
            Gemini Consent: {user?.allow_external_ai ? 'ON' : 'OFF'}
          </span>
        </button>

        <button
          onClick={onToggleDark}
          className="p-1.5 rounded-lg border border-slate-200 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800"
          title="Toggle theme"
        >
          {dark ? <Sun size={15} /> : <Moon size={15} />}
        </button>

        <button
          onClick={onLogout}
          className="flex items-center gap-1 text-xs px-2 py-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-600 dark:text-slate-300"
          title="Sign out"
        >
          <LogOut size={14} />
          <span className="hidden md:inline">{user?.full_name?.split(' ')[0]}</span>
        </button>
      </div>
    </header>
  )
}
