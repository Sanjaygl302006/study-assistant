import React, { useEffect, useState } from 'react'
import {
  BookOpen,
  ClipboardCheck,
  Cpu,
  Database,
  FileText,
  GitBranch,
  Image as ImageIcon,
  Layers,
  MoreHorizontal,
  Search,
  Sparkles,
  Target,
} from 'lucide-react'
import { api } from '../api'
import DatasetDashboard from './DatasetDashboard'
import MindMapView from './MindMapView'
import PredictionPanel from './PredictionPanel'
import TrainingDashboard from './TrainingDashboard'

const TILES = [
  { id: 'notes', label: 'Notes', icon: FileText, color: 'text-slate-700' },
  { id: 'maps', label: 'Mind Maps', icon: GitBranch, color: 'text-emerald-600' },
  { id: 'quiz', label: 'Tests', icon: ClipboardCheck, color: 'text-slate-700' },
  { id: 'predict', label: 'Predict', icon: Target, color: 'text-purple-600' },
  { id: 'data', label: 'Data', icon: Database, color: 'text-emerald-700' },
  { id: 'train', label: 'Train', icon: Cpu, color: 'text-slate-700' },
  { id: 'media', label: 'Media', icon: ImageIcon, color: 'text-slate-600' },
  { id: 'more', label: 'More', icon: MoreHorizontal, color: 'text-slate-600' },
]

export default function StudioPanel({
  activeNotebook,
  allowExternalAi,
  notesRefreshKey,
  forcedTab,
  onTabChange,
}) {
  const [tab, setTab] = useState(forcedTab || 'data')
  const [notes, setNotes] = useState([])
  const [mindmaps, setMindmaps] = useState([])
  const [quizzes, setQuizzes] = useState([])
  const [images, setImages] = useState([])
  const [research, setResearch] = useState([])
  const [activeQuiz, setActiveQuiz] = useState(null)
  const [quizAnswers, setQuizAnswers] = useState({})
  const [quizResult, setQuizResult] = useState(null)
  const [imgPrompt, setImgPrompt] = useState('')
  const [researchQuery, setResearchQuery] = useState('')
  const [msg, setMsg] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    if (forcedTab) setTab(forcedTab)
  }, [forcedTab])

  function switchTab(id) {
    setTab(id)
    setMsg('')
    onTabChange?.(id)
  }

  async function refreshStudio() {
    if (!activeNotebook) return
    const [n, m, q, im, rh] = await Promise.all([
      api.get(`/api/studio/notes?notebook_id=${activeNotebook.id}`),
      api.get(`/api/studio/mindmaps?notebook_id=${activeNotebook.id}`),
      api.get(`/api/studio/quizzes?notebook_id=${activeNotebook.id}`),
      api.get(`/api/studio/images?notebook_id=${activeNotebook.id}`),
      api.get(`/api/studio/research?notebook_id=${activeNotebook.id}`),
    ])
    setNotes(n)
    setMindmaps(m)
    setQuizzes(q)
    setImages(im)
    setResearch(rh)
  }

  useEffect(() => {
    refreshStudio()
  }, [activeNotebook?.id, notesRefreshKey])

  async function genNote(noteType) {
    if (!activeNotebook) return
    setBusy(true)
    setMsg('')
    try {
      await api.post(`/api/studio/notes/generate?note_type=${noteType}`, {
        notebook_id: activeNotebook.id,
        allow_external_ai: allowExternalAi,
      })
      await refreshStudio()
    } catch (e) {
      setMsg(e.message)
    } finally {
      setBusy(false)
    }
  }

  async function genMap(mapType) {
    if (!activeNotebook) return
    setBusy(true)
    setMsg('')
    try {
      await api.post(`/api/studio/mindmaps/generate?map_type=${mapType}`, {
        notebook_id: activeNotebook.id,
        allow_external_ai: allowExternalAi,
      })
      await refreshStudio()
    } catch (e) {
      setMsg(e.message)
    } finally {
      setBusy(false)
    }
  }

  async function genQuiz(quizType) {
    if (!activeNotebook) return
    setBusy(true)
    setMsg('')
    setQuizResult(null)
    try {
      const q = await api.post(`/api/studio/quizzes/generate?quiz_type=${quizType}`, {
        notebook_id: activeNotebook.id,
        allow_external_ai: allowExternalAi,
      })
      setActiveQuiz(q)
      setQuizAnswers({})
      await refreshStudio()
    } catch (e) {
      setMsg(e.message)
    } finally {
      setBusy(false)
    }
  }

  async function submitQuiz() {
    if (!activeQuiz) return
    const res = await api.post(`/api/studio/quizzes/${activeQuiz.id}/submit`, {
      answers: quizAnswers,
    })
    setQuizResult(res)
  }

  async function genImage(e) {
    e.preventDefault()
    if (!imgPrompt.trim() || !activeNotebook) return
    setBusy(true)
    setMsg('')
    try {
      await api.post('/api/studio/images/generate', {
        notebook_id: activeNotebook.id,
        title: imgPrompt.slice(0, 40),
        prompt: imgPrompt,
        allow_external_ai: allowExternalAi,
      })
      setImgPrompt('')
      await refreshStudio()
    } catch (err) {
      setMsg(err.message)
    } finally {
      setBusy(false)
    }
  }

  async function runResearch(e) {
    e.preventDefault()
    if (!researchQuery.trim() || !activeNotebook) return
    setBusy(true)
    setMsg('')
    try {
      await api.post('/api/studio/research', {
        notebook_id: activeNotebook.id,
        topic: researchQuery,
        allow_external_ai: allowExternalAi,
      })
      setResearchQuery('')
      await refreshStudio()
    } catch (err) {
      setMsg(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <aside className="flex flex-col h-full bg-white dark:bg-slate-900 rounded-2xl border border-slate-200/80 dark:border-slate-800 shadow-sm overflow-hidden">
      {/* Mint gradient header */}
      <div className="studio-header-bg px-4 py-3 border-b border-emerald-100 dark:border-emerald-900/60 flex items-center gap-2.5">
        <Sparkles size={20} className="text-emerald-700 dark:text-emerald-400" />
        <div>
          <h2 className="text-sm font-bold text-slate-900 dark:text-white leading-tight">
            AI Studio
          </h2>
          <p className="text-[11px] text-emerald-800/80 dark:text-emerald-300/80">
            Generate, Learn, Predict &amp; Train
          </p>
        </div>
      </div>

      {/* 2x4 icon tile grid */}
      <div className="p-3 border-b border-slate-100 dark:border-slate-800">
        <div className="grid grid-cols-4 gap-2">
          {TILES.map((t) => {
            const Icon = t.icon
            const active = tab === t.id
            return (
              <button
                key={t.id}
                onClick={() => switchTab(t.id)}
                className={`flex flex-col items-center justify-center py-2.5 px-1 rounded-xl text-[11px] font-semibold transition border ${
                  active
                    ? 'bg-emerald-800 text-white border-emerald-800 shadow-sm'
                    : 'bg-slate-50 dark:bg-slate-800/70 text-slate-700 dark:text-slate-200 border-slate-200/70 dark:border-slate-700 hover:bg-emerald-50 dark:hover:bg-slate-800'
                }`}
              >
                <Icon
                  size={18}
                  className={active ? 'text-white' : `${t.color} dark:text-emerald-300`}
                />
                <span className="mt-1 truncate max-w-full">{t.label}</span>
              </button>
            )
          })}
        </div>
      </div>

      {/* Active tab body */}
      <div className="flex-1 overflow-y-auto p-3.5 space-y-3">
        {!activeNotebook ? (
          <div className="text-xs text-slate-400 text-center py-10">
            Select or create a notebook to unlock AI Studio tools.
          </div>
        ) : (
          <>
            {msg && (
              <div className="text-[11px] text-amber-800 dark:text-amber-300 bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-900 rounded-xl p-2.5">
                {msg}
              </div>
            )}

            {tab === 'notes' && (
              <div className="space-y-3">
                <div className="grid grid-cols-3 gap-1.5">
                  <button
                    disabled={busy}
                    onClick={() => genNote('short')}
                    className="text-[11px] py-2 rounded-xl bg-emerald-800 hover:bg-emerald-900 text-white font-semibold"
                  >
                    Short Notes
                  </button>
                  <button
                    disabled={busy}
                    onClick={() => genNote('detailed')}
                    className="text-[11px] py-2 rounded-xl bg-emerald-700 hover:bg-emerald-800 text-white font-semibold"
                  >
                    Detailed
                  </button>
                  <button
                    disabled={busy}
                    onClick={() => genNote('study_plan')}
                    className="text-[11px] py-2 rounded-xl bg-slate-800 dark:bg-slate-700 text-white font-semibold"
                  >
                    Study Plan
                  </button>
                </div>
                {notes.map((n) => (
                  <div
                    key={n.id}
                    className="p-3 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50/70 dark:bg-slate-950 space-y-1"
                  >
                    <div className="flex items-center justify-between text-xs font-bold">
                      <span className="flex items-center gap-1.5 text-slate-800 dark:text-white">
                        <BookOpen size={13} className="text-emerald-700" /> {n.title}
                      </span>
                      <span className="text-[10px] font-normal text-slate-400">{n.mode_used}</span>
                    </div>
                    <pre className="text-[11px] whitespace-pre-wrap font-sans text-slate-600 dark:text-slate-300 max-h-44 overflow-y-auto">
                      {n.content}
                    </pre>
                  </div>
                ))}
              </div>
            )}

            {tab === 'maps' && (
              <div className="space-y-3">
                <div className="grid grid-cols-2 gap-1.5">
                  <button
                    disabled={busy}
                    onClick={() => genMap('mindmap')}
                    className="text-xs py-2 rounded-xl bg-emerald-800 hover:bg-emerald-900 text-white font-semibold"
                  >
                    Generate Mind Map
                  </button>
                  <button
                    disabled={busy}
                    onClick={() => genMap('flowchart')}
                    className="text-xs py-2 rounded-xl bg-slate-800 dark:bg-slate-700 text-white font-semibold"
                  >
                    Generate Flowchart
                  </button>
                </div>
                {mindmaps.map((m) => (
                  <div key={m.id} className="space-y-1.5">
                    <div className="text-xs font-bold flex justify-between">
                      <span>{m.title}</span>
                      <span className="text-[10px] text-slate-400 font-normal">{m.mode_used}</span>
                    </div>
                    <MindMapView graph={m.graph} />
                  </div>
                ))}
              </div>
            )}

            {tab === 'quiz' && (
              <div className="space-y-3">
                <div className="grid grid-cols-3 gap-1.5">
                  <button
                    disabled={busy}
                    onClick={() => genQuiz('mcq')}
                    className="text-[11px] py-2 rounded-xl bg-emerald-800 text-white font-semibold"
                  >
                    MCQs
                  </button>
                  <button
                    disabled={busy}
                    onClick={() => genQuiz('descriptive')}
                    className="text-[11px] py-2 rounded-xl bg-emerald-700 text-white font-semibold"
                  >
                    Descriptive
                  </button>
                  <button
                    disabled={busy}
                    onClick={() => genQuiz('flashcards')}
                    className="text-[11px] py-2 rounded-xl bg-slate-800 dark:bg-slate-700 text-white font-semibold flex items-center justify-center gap-1"
                  >
                    <Layers size={11} /> Cards
                  </button>
                </div>

                {activeQuiz && activeQuiz.quiz_type === 'flashcards' && (
                  <div className="space-y-2">
                    {activeQuiz.questions.map((fc, i) => (
                      <details
                        key={i}
                        className="p-2.5 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950 text-xs"
                      >
                        <summary className="font-semibold cursor-pointer">{fc.front}</summary>
                        <p className="mt-1.5 text-slate-600 dark:text-slate-300">{fc.back}</p>
                      </details>
                    ))}
                  </div>
                )}

                {activeQuiz && activeQuiz.quiz_type === 'mcq' && (
                  <div className="space-y-2.5">
                    {activeQuiz.questions.map((q, i) => (
                      <div
                        key={i}
                        className="p-2.5 rounded-xl border border-slate-200 dark:border-slate-800 text-xs space-y-1.5"
                      >
                        <div className="font-semibold">
                          {i + 1}. {q.question}
                        </div>
                        {(q.options || []).map((opt, oi) => (
                          <label key={oi} className="flex items-center gap-2 text-[11px]">
                            <input
                              type="radio"
                              name={`q_${i}`}
                              checked={Number(quizAnswers[i]) === oi}
                              onChange={() => setQuizAnswers((p) => ({ ...p, [i]: oi }))}
                            />
                            {opt}
                          </label>
                        ))}
                      </div>
                    ))}
                    <button
                      onClick={submitQuiz}
                      className="w-full py-2 rounded-xl bg-emerald-700 hover:bg-emerald-800 text-white text-xs font-semibold"
                    >
                      Submit &amp; Evaluate
                    </button>
                    {quizResult && (
                      <div className="p-2.5 rounded-xl bg-emerald-50 dark:bg-emerald-950/30 text-xs text-emerald-800 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800">
                        Score: <b>{quizResult.score}/{quizResult.max_score}</b> ({quizResult.percentage}%)
                      </div>
                    )}
                  </div>
                )}

                {quizzes.length > 0 && !activeQuiz && (
                  <div className="space-y-1.5">
                    <div className="text-[11px] font-bold text-slate-500">Saved Quizzes</div>
                    {quizzes.map((q) => (
                      <button
                        key={q.id}
                        onClick={() => {
                          setActiveQuiz(q)
                          setQuizAnswers({})
                          setQuizResult(null)
                        }}
                        className="w-full text-left p-2.5 rounded-xl border border-slate-200 dark:border-slate-800 text-xs font-medium hover:bg-emerald-50 dark:hover:bg-slate-800"
                      >
                        {q.title} <span className="text-[10px] text-slate-400">({q.mode_used})</span>
                      </button>
                    ))}
                  </div>
                )}
              </div>
            )}

            {tab === 'predict' && <PredictionPanel activeNotebook={activeNotebook} />}
            {tab === 'data' && (
              <DatasetDashboard activeNotebook={activeNotebook} allowExternalAi={allowExternalAi} />
            )}
            {tab === 'train' && <TrainingDashboard activeNotebook={activeNotebook} />}

            {(tab === 'media' || tab === 'more') && (
              <div className="space-y-4">
                <form onSubmit={genImage} className="space-y-1.5">
                  <div className="text-xs font-bold flex items-center gap-1.5 text-slate-800 dark:text-white">
                    <ImageIcon size={14} className="text-emerald-700" /> Educational Image (Gemini)
                  </div>
                  <input
                    value={imgPrompt}
                    onChange={(e) => setImgPrompt(e.target.value)}
                    placeholder="Describe diagram (e.g., A* search tree)"
                    className="w-full text-xs px-2.5 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800"
                  />
                  <button
                    disabled={busy}
                    className="w-full text-xs py-2 rounded-xl bg-emerald-800 hover:bg-emerald-900 text-white font-semibold"
                  >
                    Generate Image
                  </button>
                </form>

                {images.map((im) => (
                  <div
                    key={im.id}
                    className="rounded-xl border border-slate-200 dark:border-slate-800 overflow-hidden"
                  >
                    <img src={im.url} alt={im.title} className="w-full" />
                    <div className="p-2 text-[11px] font-medium">{im.title}</div>
                  </div>
                ))}

                <form
                  onSubmit={runResearch}
                  className="space-y-1.5 pt-3 border-t border-slate-200 dark:border-slate-800"
                >
                  <div className="text-xs font-bold flex items-center gap-1.5 text-slate-800 dark:text-white">
                    <Search size={14} className="text-emerald-700" /> Google Search Research
                  </div>
                  <input
                    value={researchQuery}
                    onChange={(e) => setResearchQuery(e.target.value)}
                    placeholder="Topic to research online..."
                    className="w-full text-xs px-2.5 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800"
                  />
                  <button
                    disabled={busy}
                    className="w-full text-xs py-2 rounded-xl bg-slate-800 dark:bg-slate-700 text-white font-semibold"
                  >
                    Run Grounded Research
                  </button>
                </form>

                {research.map((r) => (
                  <div
                    key={r.id}
                    className="p-2.5 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950 text-[11px] space-y-1"
                  >
                    <div className="font-bold">{r.query_text}</div>
                    <p className="text-slate-600 dark:text-slate-300 whitespace-pre-wrap">
                      {r.summary_text}
                    </p>
                  </div>
                ))}
              </div>
            )}
          </>
        )}
      </div>
    </aside>
  )
}
