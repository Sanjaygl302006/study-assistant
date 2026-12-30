import React, { useState } from 'react'
import {
  BarChart3,
  BookOpen,
  Cpu,
  Database,
  Globe,
  Plus,
  Sparkles,
  Target,
} from 'lucide-react'
import { api } from '../api'

const NAV_ITEMS = [
  { id: 'notebook', label: 'Notebook', icon: BookOpen, studioTab: 'notes' },
  { id: 'research', label: 'Research', icon: Globe, studioTab: 'more' },
  { id: 'studio', label: 'AI Studio', icon: Sparkles, studioTab: 'maps' },
  { id: 'dataset', label: 'Dataset', icon: Database, studioTab: 'data' },
  { id: 'training', label: 'Training', icon: Cpu, studioTab: 'train' },
  { id: 'prediction', label: 'Prediction', icon: Target, studioTab: 'predict' },
  { id: 'analytics', label: 'Analytics', icon: BarChart3, studioTab: 'train' },
]

export default function SideNav({
  activeNav,
  onSelectNav,
  notebooks,
  activeNotebook,
  onSelectNotebook,
  onRefreshNotebooks,
}) {
  const [showNew, setShowNew] = useState(false)
  const [title, setTitle] = useState('')
  const [subject, setSubject] = useState('Artificial Intelligence (BCS515B)')

  async function createNb(e) {
    e.preventDefault()
    if (!title.trim()) return
    const nb = await api.post('/api/notebooks', {
      title: title.trim(),
      subject: subject.trim() || 'General',
    })
    setTitle('')
    setShowNew(false)
    await onRefreshNotebooks(nb.id)
  }

  return (
    <nav className="hidden lg:flex flex-col w-[225px] shrink-0 sidebar-glow text-emerald-50 p-3 justify-between overflow-hidden border-r border-emerald-950/60">
      <div className="space-y-5 overflow-y-auto pr-0.5">
        {/* Main menu */}
        <div className="space-y-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon
            const active = activeNav === item.id
            return (
              <button
                key={item.id}
                onClick={() => onSelectNav(item.id, item.studioTab)}
                className={`w-full flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition ${
                  active
                    ? 'bg-emerald-200 text-[#063222] font-bold shadow-sm'
                    : 'text-emerald-100/85 hover:bg-emerald-900/50 hover:text-white'
                }`}
              >
                <Icon size={17} />
                <span>{item.label}</span>
              </button>
            )
          })}
        </div>

        {/* Notebooks list */}
        <div className="pt-2 border-t border-emerald-800/60 space-y-2">
          <div className="px-2 text-[11px] font-semibold uppercase tracking-wider text-emerald-300/70">
            My Notebooks
          </div>

          <div className="space-y-1.5">
            {notebooks.map((nb) => {
              const isAct = activeNotebook?.id === nb.id
              return (
                <button
                  key={nb.id}
                  onClick={() => onSelectNotebook(nb)}
                  className={`w-full flex items-center gap-2.5 px-2.5 py-2 rounded-xl text-left transition border ${
                    isAct
                      ? 'bg-emerald-900/80 border-emerald-500/50 text-white'
                      : 'border-transparent hover:bg-emerald-900/40 text-emerald-100/80'
                  }`}
                >
                  <span className="h-7 w-7 rounded-lg bg-emerald-700/80 text-emerald-100 flex items-center justify-center shrink-0">
                    <BookOpen size={14} />
                  </span>
                  <div className="min-w-0 flex-1">
                    <div className="text-xs font-bold truncate">{nb.title}</div>
                    <div className="text-[10px] text-emerald-300/80 truncate">
                      {nb.document_count} / {nb.source_capacity} sources
                    </div>
                  </div>
                </button>
              )
            })}
          </div>

          {!showNew ? (
            <button
              onClick={() => setShowNew(true)}
              className="w-full flex items-center gap-2 px-3 py-2 rounded-xl text-xs font-medium text-emerald-200 hover:bg-emerald-900/50 hover:text-white transition"
            >
              <Plus size={14} /> New Notebook
            </button>
          ) : (
            <form onSubmit={createNb} className="space-y-1.5 p-2 rounded-xl bg-emerald-950/70 border border-emerald-800/70">
              <input
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="Notebook title"
                className="w-full text-xs px-2 py-1.5 rounded-lg bg-emerald-900/60 border border-emerald-700 text-white placeholder:text-emerald-300/50 focus:outline-none"
              />
              <input
                value={subject}
                onChange={(e) => setSubject(e.target.value)}
                placeholder="Subject"
                className="w-full text-xs px-2 py-1.5 rounded-lg bg-emerald-900/60 border border-emerald-700 text-white placeholder:text-emerald-300/50 focus:outline-none"
              />
              <div className="flex gap-1">
                <button className="flex-1 text-xs py-1 rounded-lg bg-emerald-500 text-[#052319] font-bold">
                  Create
                </button>
                <button
                  type="button"
                  onClick={() => setShowNew(false)}
                  className="text-xs px-2 py-1 rounded-lg bg-emerald-900 text-emerald-200"
                >
                  Cancel
                </button>
              </div>
            </form>
          )}
        </div>
      </div>

      {/* Decorative AI Study badge */}
      <div className="mt-3 rounded-2xl bg-gradient-to-br from-emerald-800/50 to-emerald-950/80 border border-emerald-600/30 p-3 flex items-center gap-2.5">
        <div className="h-9 w-9 rounded-xl bg-gradient-to-br from-emerald-400 to-teal-500 text-[#052319] flex items-center justify-center font-extrabold text-xs shrink-0 shadow">
          AI
        </div>
        <div className="min-w-0">
          <div className="text-[11px] font-bold text-emerald-100 truncate">Hybrid Engine</div>
          <div className="text-[10px] text-emerald-300/80 truncate">Gemini + Offline ML/ANN</div>
        </div>
      </div>
    </nav>
  )
}
