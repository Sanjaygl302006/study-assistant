import React, { useState } from 'react'
import {
  Bookmark,
  BookmarkPlus,
  BookOpen,
  CheckCircle2,
  FileText,
  Layers,
  Lightbulb,
  Paperclip,
  Quote,
  Send,
  Sparkles,
  User,
} from 'lucide-react'
import { api } from '../api'

const SUB_TABS = [
  { id: 'answer', label: 'AI Answer', icon: Sparkles },
  { id: 'notes', label: 'Notes', icon: FileText },
  { id: 'summary', label: 'Summary', icon: BookOpen },
  { id: 'keypoints', label: 'Key Points', icon: Lightbulb },
  { id: 'citations', label: 'Citations', icon: Quote },
]

export default function ChatPanel({
  activeNotebook,
  documents,
  messages,
  selectedDocIds,
  allowExternalAi,
  onMessagesChange,
  onNoteSaved,
}) {
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [subTab, setSubTab] = useState('answer')

  const uniqueUnits = new Set(documents.map((d) => d.unit || 'Unit 1')).size || 1
  const allCitations = messages
    .filter((m) => m.role === 'assistant' && m.citations?.length)
    .flatMap((m) => m.citations)

  async function send(e) {
    e.preventDefault()
    if (!input.trim() || !activeNotebook || loading) return
    const text = input.trim()
    setInput('')
    setSubTab('answer')
    setLoading(true)
    const optimistic = [...messages, { role: 'user', answer_text: text, citations: [] }]
    onMessagesChange(optimistic)
    try {
      const res = await api.post('/api/chat/ask', {
        notebook_id: activeNotebook.id,
        message: text,
        document_ids: selectedDocIds.length ? selectedDocIds : null,
        allow_external_ai: allowExternalAi,
      })
      onMessagesChange([...optimistic, res])
    } catch (err) {
      onMessagesChange([
        ...optimistic,
        {
          role: 'assistant',
          answer_text: `Error: ${err.message}`,
          citations: [],
          mode_used: 'error',
        },
      ])
    } finally {
      setLoading(false)
    }
  }

  async function saveAsNote(msg) {
    if (!activeNotebook) return
    await api.post('/api/studio/notes', {
      notebook_id: activeNotebook.id,
      title: `Saved Answer (${new Date().toLocaleDateString()})`,
      content: msg.answer_text,
      note_type: 'saved_answer',
    })
    onNoteSaved?.()
  }

  return (
    <section className="flex flex-col h-full bg-white dark:bg-slate-900 rounded-2xl border border-slate-200/80 dark:border-slate-800 shadow-sm overflow-hidden">
      {/* Notebook banner */}
      <div className="px-4 py-3 border-b border-slate-100 dark:border-slate-800 flex items-center justify-between gap-3 flex-wrap">
        <div className="flex items-center gap-3 min-w-0">
          <div className="h-10 w-10 rounded-xl bg-emerald-700 text-white flex items-center justify-center shrink-0 shadow-sm">
            <BookOpen size={20} />
          </div>
          <div className="min-w-0">
            <h2 className="text-base font-bold text-slate-900 dark:text-white truncate">
              {activeNotebook ? activeNotebook.title : 'Select a Notebook'}
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400 truncate">
              {activeNotebook?.subject || 'Intelligent Study Assistant'}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2 flex-wrap">
          <span className="inline-flex items-center gap-1.5 text-xs font-medium px-2.5 py-1 rounded-lg bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-200">
            <FileText size={13} className="text-slate-500" /> {documents.length} Sources
          </span>
          <span className="inline-flex items-center gap-1.5 text-xs font-medium px-2.5 py-1 rounded-lg bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-200">
            <Layers size={13} className="text-slate-500" /> {uniqueUnits} Units
          </span>
          <span className="inline-flex items-center gap-1.5 text-xs font-medium px-2.5 py-1 rounded-lg bg-emerald-50 dark:bg-emerald-950/50 text-emerald-700 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800">
            <CheckCircle2 size={13} /> Dataset Ready
          </span>
          <button
            onClick={() => setSubTab('citations')}
            className="inline-flex items-center gap-1.5 text-xs font-semibold px-2.5 py-1 rounded-lg bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 hover:bg-emerald-50 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-200"
          >
            <Quote size={12} /> Source Citations
          </button>
          <button
            onClick={() => {
              const last = [...messages].reverse().find((m) => m.role === 'assistant')
              if (last) saveAsNote(last)
            }}
            className="p-1.5 rounded-lg border border-slate-200 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-800 text-slate-500"
            title="Save latest answer to notes"
          >
            <Bookmark size={14} />
          </button>
        </div>
      </div>

      {/* Sub-navigation pills */}
      <div className="px-4 py-2 border-b border-slate-100 dark:border-slate-800 flex items-center gap-1.5 overflow-x-auto bg-slate-50/60 dark:bg-slate-900/60">
        {SUB_TABS.map((t) => {
          const Icon = t.icon
          const active = subTab === t.id
          return (
            <button
              key={t.id}
              onClick={() => setSubTab(t.id)}
              className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition shrink-0 ${
                active
                  ? 'bg-emerald-800 text-white shadow-sm'
                  : 'text-slate-600 dark:text-slate-300 hover:bg-emerald-50 dark:hover:bg-slate-800'
              }`}
            >
              <Icon size={13} /> {t.label}
            </button>
          )
        })}
      </div>

      {/* Main content body */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4 bg-white dark:bg-slate-950/50">
        {subTab === 'citations' ? (
          <div className="space-y-2.5">
            <h3 className="text-sm font-bold text-slate-800 dark:text-white">
              Cited Source Excerpts ({allCitations.length})
            </h3>
            {allCitations.length === 0 ? (
              <p className="text-xs text-slate-400">
                Ask a question in AI Answer to see source citations here.
              </p>
            ) : (
              allCitations.map((c, i) => (
                <div
                  key={i}
                  className="p-3 rounded-xl border border-slate-200 dark:border-slate-800 bg-emerald-50/40 dark:bg-slate-900 text-xs space-y-1"
                >
                  <div className="font-semibold text-emerald-800 dark:text-emerald-300">
                    [{c.source_num}] {c.doc_name} · {c.unit} (relevance: {c.relevance})
                  </div>
                  <p className="text-slate-600 dark:text-slate-300">{c.snippet}</p>
                </div>
              ))
            )}
          </div>
        ) : subTab === 'summary' || subTab === 'keypoints' || subTab === 'notes' ? (
          <div className="p-4 rounded-xl bg-emerald-50/50 dark:bg-slate-900 border border-emerald-200/80 dark:border-slate-800 space-y-2">
            <h3 className="text-sm font-bold text-emerald-900 dark:text-emerald-300">
              {subTab === 'summary'
                ? 'Notebook Summary'
                : subTab === 'keypoints'
                ? 'Key Exam Points'
                : 'Quick Notes Overview'}
            </h3>
            <p className="text-xs text-slate-600 dark:text-slate-300 leading-relaxed">
              This notebook contains <b>{documents.length}</b> indexed source(s) across{' '}
              <b>{uniqueUnits}</b> syllabus unit(s). Use the <b>AI Studio</b> panel on the right to
              generate Short Notes, Detailed Notes, Interactive Mind Maps, MCQs, and Exam Predictions.
            </p>
            <ul className="list-disc pl-5 text-xs text-slate-700 dark:text-slate-300 space-y-1 pt-1">
              {documents.slice(0, 6).map((d) => (
                <li key={d.id}>
                  <b>{d.display_name}</b> — {d.unit || 'Unit 1'} ({d.doc_category}, {d.chunk_count}{' '}
                  chunks)
                </li>
              ))}
            </ul>
          </div>
        ) : messages.length === 0 ? (
          <div className="h-full flex flex-col items-center justify-center text-center text-slate-400 max-w-md mx-auto py-12">
            <div className="h-14 w-14 rounded-2xl bg-emerald-50 dark:bg-emerald-950/60 border border-emerald-200 dark:border-emerald-800 flex items-center justify-center mb-4">
              <Sparkles size={26} className="text-emerald-700 dark:text-emerald-400" />
            </div>
            <p className="text-base font-bold text-slate-700 dark:text-slate-200">
              Ask StudyMind AI about your sources
            </p>
            <p className="text-xs mt-1.5 leading-relaxed">
              Enable <b>Consent: ON</b> in the top bar for grounded Google Gemini answers. Offline,
              StudyMind uses fast TF-IDF retrieval over your uploaded notes, slides, and question
              papers.
            </p>
          </div>
        ) : (
          messages.map((m, idx) =>
            m.role === 'user' ? (
              <div key={m.id || idx} className="flex justify-end">
                <div className="max-w-[82%] flex items-center gap-2.5 rounded-xl px-3.5 py-2.5 bg-amber-50 dark:bg-amber-950/40 border border-amber-200/80 dark:border-amber-800/60 text-slate-800 dark:text-amber-100 text-sm shadow-sm">
                  <span className="h-6 w-6 rounded-lg bg-amber-100 dark:bg-amber-900/60 text-amber-700 dark:text-amber-300 flex items-center justify-center shrink-0">
                    <User size={13} />
                  </span>
                  <span className="font-medium">{m.answer_text}</span>
                </div>
              </div>
            ) : (
              <div key={m.id || idx} className="space-y-2.5">
                <div className="flex items-center gap-2 flex-wrap">
                  <span className="h-6 w-6 rounded-lg bg-emerald-700 text-white flex items-center justify-center">
                    <Sparkles size={13} />
                  </span>
                  <span className="text-xs font-bold text-slate-800 dark:text-white">
                    StudyMind AI
                  </span>
                  <span className="inline-flex items-center gap-1 text-[11px] font-medium px-2 py-0.5 rounded-full bg-emerald-50 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800">
                    <CheckCircle2 size={11} /> Grounded in your sources
                  </span>
                  <span className="text-[10px] text-slate-400 ml-auto">
                    {m.mode_used === 'online'
                      ? `Gemini · ${m.model_used}`
                      : 'Offline TF-IDF retrieval'}
                  </span>
                </div>

                <div className="rounded-xl bg-slate-50/70 dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800 p-4 text-sm text-slate-800 dark:text-slate-100 whitespace-pre-wrap leading-relaxed">
                  {m.answer_text}
                </div>

                <div className="flex items-center justify-between gap-2 flex-wrap">
                  <div className="flex items-center gap-1.5 flex-wrap">
                    {m.citations?.length > 0 && (
                      <span className="text-[11px] font-semibold text-slate-500 mr-1">
                        Sources:
                      </span>
                    )}
                    {m.citations?.map((c, ci) => (
                      <span
                        key={ci}
                        title={c.snippet}
                        className="inline-flex items-center gap-1 text-[11px] px-2.5 py-1 rounded-lg bg-white dark:bg-slate-800 text-slate-700 dark:text-slate-200 border border-slate-200 dark:border-slate-700 shadow-sm"
                      >
                        <FileText size={11} className="text-emerald-600" />
                        {c.doc_name} ({c.unit})
                      </span>
                    ))}
                  </div>
                  <button
                    onClick={() => saveAsNote(m)}
                    className="inline-flex items-center gap-1 text-xs font-medium text-emerald-700 dark:text-emerald-400 hover:underline"
                  >
                    <BookmarkPlus size={13} /> Save note
                  </button>
                </div>
              </div>
            )
          )
        )}
      </div>

      {/* Bottom rounded prompt bar */}
      <form
        onSubmit={send}
        className="p-3 border-t border-slate-100 dark:border-slate-800 bg-white dark:bg-slate-900"
      >
        <div className="flex items-center gap-2 rounded-2xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-3 py-2 focus-within:ring-2 focus-within:ring-emerald-500/40 focus-within:border-emerald-500 transition">
          <Paperclip size={16} className="text-slate-400 shrink-0" />
          <input
            disabled={!activeNotebook || loading}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={
              activeNotebook
                ? 'Ask a question or request a 10-mark exam answer...'
                : 'Create or select a notebook first'
            }
            className="flex-1 bg-transparent text-sm text-slate-800 dark:text-slate-100 focus:outline-none"
          />
          <button
            disabled={!activeNotebook || loading || !input.trim()}
            className="h-9 w-9 rounded-xl bg-emerald-700 hover:bg-emerald-800 text-white flex items-center justify-center shadow-sm transition disabled:opacity-50"
          >
            <Send size={15} />
          </button>
        </div>
      </form>
    </section>
  )
}
