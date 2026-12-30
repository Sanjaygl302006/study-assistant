import React, { useState } from 'react'
import { BookmarkPlus, Send, Sparkles } from 'lucide-react'
import { api } from '../api'

export default function ChatPanel({
  activeNotebook,
  messages,
  selectedDocIds,
  allowExternalAi,
  onMessagesChange,
  onNoteSaved,
}) {
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)

  async function send(e) {
    e.preventDefault()
    if (!input.trim() || !activeNotebook || loading) return
    const text = input.trim()
    setInput('')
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
        { role: 'assistant', answer_text: `Error: ${err.message}`, citations: [], mode_used: 'error' },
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
    <section className="flex flex-col h-full bg-slate-50 dark:bg-slate-950 overflow-hidden">
      <div className="px-4 py-2.5 border-b border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 flex items-center justify-between">
        <div>
          <h2 className="text-sm font-semibold">
            {activeNotebook ? activeNotebook.title : 'AI Study Chat'}
          </h2>
          <p className="text-[11px] text-slate-500 dark:text-slate-400">
            {selectedDocIds.length
              ? `Grounded in ${selectedDocIds.length} selected source(s)`
              : 'Grounded in all notebook sources'}
          </p>
        </div>
        <span className="text-[11px] flex items-center gap-1 text-indigo-600 dark:text-indigo-400 font-medium">
          <Sparkles size={13} /> Source Citations
        </span>
      </div>

      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {messages.length === 0 ? (
          <div className="h-full flex flex-col items-center justify-center text-center text-slate-400 max-w-md mx-auto">
            <Sparkles size={32} className="mb-3 text-indigo-500 opacity-70" />
            <p className="text-sm font-medium text-slate-600 dark:text-slate-300">
              Ask anything about your uploaded notes or exam papers
            </p>
            <p className="text-xs mt-1">
              In Online Mode with Gemini consent enabled, StudyMind generates exam-ready answers with citations. Offline, it performs fast TF-IDF retrieval over your sources.
            </p>
          </div>
        ) : (
          messages.map((m, idx) => (
            <div
              key={m.id || idx}
              className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}
            >
              <div
                className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm shadow-sm ${
                  m.role === 'user'
                    ? 'bg-indigo-600 text-white'
                    : 'bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-slate-800 dark:text-slate-100'
                }`}
              >
                <div className="whitespace-pre-wrap leading-relaxed">{m.answer_text}</div>

                {m.role === 'assistant' && m.citations?.length > 0 && (
                  <div className="mt-3 pt-2 border-t border-slate-200 dark:border-slate-800 flex flex-wrap gap-1.5">
                    {m.citations.map((c, ci) => (
                      <span
                        key={ci}
                        title={c.snippet}
                        className="text-[10px] px-2 py-0.5 rounded-full bg-indigo-50 dark:bg-indigo-950/60 text-indigo-700 dark:text-indigo-300 border border-indigo-200 dark:border-indigo-800"
                      >
                        [{c.source_num}] {c.doc_name} ({c.unit})
                      </span>
                    ))}
                  </div>
                )}

                {m.role === 'assistant' && (
                  <div className="mt-2 flex items-center justify-between text-[10px] text-slate-400">
                    <span>
                      {m.mode_used === 'online' ? `Gemini · ${m.model_used}` : 'Offline TF-IDF retrieval'}
                    </span>
                    <button
                      onClick={() => saveAsNote(m)}
                      className="flex items-center gap-1 hover:text-indigo-600 dark:hover:text-indigo-400"
                    >
                      <BookmarkPlus size={12} /> Save note
                    </button>
                  </div>
                )}
              </div>
            </div>
          ))
        )}
      </div>

      <form onSubmit={send} className="p-3 border-t border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900">
        <div className="flex items-center gap-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-3 py-2 focus-within:ring-2 focus-within:ring-indigo-500">
          <input
            disabled={!activeNotebook || loading}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={
              activeNotebook
                ? 'Ask a question or request a 10-mark exam answer...'
                : 'Create or select a notebook first'
            }
            className="flex-1 bg-transparent text-sm focus:outline-none"
          />
          <button
            disabled={!activeNotebook || loading || !input.trim()}
            className="p-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white disabled:opacity-50"
          >
            <Send size={15} />
          </button>
        </div>
      </form>
    </section>
  )
}
