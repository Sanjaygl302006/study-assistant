import React from 'react'
import {
  Bell,
  GraduationCap,
  LogOut,
  Moon,
  Search,
  ShieldCheck,
  Sun,
  Wifi,
  WifiOff,
} from 'lucide-react'

export default function TopBar({
  user,
  status,
  dark,
  searchQuery,
  onSearchChange,
  onToggleDark,
  onChangeMode,
  onToggleConsent,
  onLogout,
}) {
  const isOnline = status?.effective_mode === 'online'

  return (
    <header className="h-16 shrink-0 px-4 bg-[#06291d] border-b border-emerald-950/60 text-white flex items-center justify-between gap-4 shadow-md z-20">
      {/* Brand */}
      <div className="flex items-center gap-3 min-w-[210px] shrink-0">
        <div className="h-10 w-10 rounded-xl bg-gradient-to-br from-emerald-400 to-green-600 text-white flex items-center justify-center shadow-lg shadow-emerald-900/50">
          <GraduationCap size={22} strokeWidth={2.2} />
        </div>
        <div className="leading-tight">
          <div className="font-bold text-base tracking-tight text-white">StudyMind AI</div>
          <div className="text-[11px] text-emerald-200/80">
            Intelligent Study &amp; Exam Prediction Platform
          </div>
        </div>
      </div>

      {/* Global Search */}
      <div className="hidden md:flex flex-1 max-w-xl items-center gap-2 bg-white text-slate-800 rounded-xl px-3.5 py-2 shadow-inner">
        <Search size={16} className="text-slate-400 shrink-0" />
        <input
          value={searchQuery}
          onChange={(e) => onSearchChange(e.target.value)}
          placeholder="Search notebooks, notes, topics or questions..."
          className="flex-1 bg-transparent text-sm text-slate-800 placeholder:text-slate-400 focus:outline-none"
        />
        <span className="text-[10px] font-semibold px-1.5 py-0.5 rounded bg-slate-100 text-slate-500 border border-slate-200 shrink-0">
          Ctrl + K
        </span>
      </div>

      {/* Controls */}
      <div className="flex items-center gap-2 shrink-0">
        <div
          className={`flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-medium border ${
            isOnline
              ? 'bg-emerald-900/70 text-emerald-200 border-emerald-500/50'
              : 'bg-amber-900/60 text-amber-200 border-amber-500/50'
          }`}
        >
          {isOnline ? <Wifi size={13} /> : <WifiOff size={13} />}
          <span>{isOnline ? 'Online (Gemini)' : 'Offline (ML/NLP)'}</span>
        </div>

        <select
          value={status?.mode_preference || 'auto'}
          onChange={(e) => onChangeMode(e.target.value)}
          className="text-xs rounded-full border border-emerald-700/70 bg-emerald-950/70 text-emerald-100 px-3 py-1.5 focus:outline-none focus:ring-2 focus:ring-emerald-400"
          title="Operating mode"
        >
          <option value="auto">Mode: Auto</option>
          <option value="online">Mode: Online</option>
          <option value="offline">Mode: Offline</option>
        </select>

        <button
          onClick={onToggleConsent}
          title="Toggle permission to send uploaded document excerpts to Google Gemini API"
          className={`hidden sm:flex items-center gap-1 text-xs px-2.5 py-1.5 rounded-full border transition ${
            user?.allow_external_ai
              ? 'bg-emerald-500 text-[#052319] border-emerald-300 font-semibold'
              : 'bg-emerald-950/70 text-emerald-200/80 border-emerald-700/70 hover:bg-emerald-900/70'
          }`}
        >
          <ShieldCheck size={13} />
          <span>Consent: {user?.allow_external_ai ? 'ON' : 'OFF'}</span>
        </button>

        <button
          className="relative p-2 rounded-full hover:bg-emerald-900/60 text-emerald-100 transition"
          title="Notifications"
        >
          <Bell size={16} />
          <span className="absolute top-1.5 right-1.5 h-2 w-2 rounded-full bg-amber-400" />
        </button>

        <button
          onClick={onToggleDark}
          className="p-2 rounded-full bg-emerald-950/60 border border-emerald-800/70 hover:bg-emerald-900/70 text-emerald-100 transition"
          title="Toggle light/dark theme"
        >
          {dark ? <Sun size={15} /> : <Moon size={15} />}
        </button>

        <button
          onClick={onLogout}
          className="flex items-center gap-2 pl-1.5 pr-2.5 py-1 rounded-full hover:bg-emerald-900/70 transition"
          title="Click to sign out"
        >
          <span className="h-7 w-7 rounded-full bg-gradient-to-br from-emerald-300 to-teal-500 text-[#052319] font-bold text-xs flex items-center justify-center uppercase">
            {(user?.full_name || 'U')[0]}
          </span>
          <span className="hidden lg:inline text-xs font-medium text-emerald-50">
            {user?.full_name?.split(' ')[0] || 'Demo'}
          </span>
          <LogOut size={13} className="text-emerald-300/80" />
        </button>
      </div>
    </header>
  )
}
