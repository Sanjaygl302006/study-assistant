import React, { useEffect, useState } from 'react'
import {
  BookOpen,
  Cpu,
  Database,
  FileText,
  GitBranch,
  Image as ImageIcon,
  Layers,
  ListChecks,
  Search,
  Target,
} from 'lucide-react'
import { api } from '../api'
import DatasetDashboard from './DatasetDashboard'
import MindMapView from './MindMapView'
import PredictionPanel from './PredictionPanel'
import TrainingDashboard from './TrainingDashboard'

const TABS = [
  { id: 'notes', label: 'Notes', icon: FileText },
  { id: 'maps', label: 'Maps', icon: GitBranch },
  { id: 'quiz', label: 'Tests', icon: ListChecks },
  { id: 'predict', label: 'Predict', icon: Target },
  { id: 'data', label: 'Data', icon: Database },
  { id: 'train', label: 'Train', icon: Cpu },
  { id: 'more', label: 'Media', icon: ImageIcon },
]

export default function StudioPanel({ activeNotebook, allowExternalAi, notesRefreshKey }) {
  const [tab, setTab] = useState('notes')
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
    <aside className="flex flex-col h-full bg-white dark:bg-slate-900 border-l border-slate-200 dark:border-slate-800 overflow-hidden">
      <div className="p-2 border-b border-slate-200 dark:border-slate-800">
        <div className="text-xs font-semibold uppercase tracking-wider text-slate-500 px-1 mb-2">
          AI Studio
        </div>
        <div className="grid grid-cols-7 gap-1">
          {TABS.map((t) => {
            const Icon = t.icon
            const active = tab === t.id
            return (
              <button
                key={t.id}
                onClick={() => {
                  setTab(t.id)
                  setMsg('')
                }}
                title={t.label}
                className={`flex flex-col items-center justify-center py-1.5 rounded-lg text-[10px] font-medium transition ${
                  active
                    ? 'bg-indigo-600 text-white'
                    : 'text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800'
                }`}
              >
                <Icon size={14} />
                <span className="mt-0.5 truncate max-w-full">{t.label}</span>
              </button>
            )
          })}
        </div>
      </div>

      <div className="flex-1 overflow-y-auto p-3 space-y-3">
        {!activeNotebook ? (
          <div className="text-xs text-slate-400 text-center py-10">
            Select or create a notebook to unlock AI Studio tools.
          </div>
        ) : (
          <>
            {msg && (
              <div className="text-[11px] text-amber-700 dark:text-amber-300 bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-900 rounded-lg p-2">
                {msg}
              </div>
            )}

            {tab === 'notes' && (
              <div className="space-y-3">
                <div className="grid grid-cols-3 gap-1.5">
                  <button disabled={busy} onClick={() => genNote('short')} className="text-[11px] py-2 rounded-lg bg-indigo-600 text-white font-medium hover:bg-indigo-700">
                    Short Notes
                  </button>
                  <button disabled={busy} onClick={() => genNote('detailed')} className="text-[11px] py-2 rounded-lg bg-indigo-600 text-white font-medium hover:bg-indigo-700">
                    Detailed
                  </button>
                  <button disabled={busy} onClick={() => genNote('study_plan')} className="text-[11px] py-2 rounded-lg bg-slate-800 dark:bg-slate-700 text-white font-medium">
                    Study Plan
                  </button>
                </div>
                {notes.map((n) => (
                  <div key={n.id} className="p-2.5 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950 space-y-1">
                    <div className="flex items-center justify-between text-xs font-semibold">
                      <span className="flex items-center gap-1"><BookOpen size={12} /> {n.title}</span>
                      <span className="text-[10px] font-normal text-slate-400">{n.mode_used}</span>
                    </div>
                    <pre className="text-[11px] whitespace-pre-wrap font-sans text-slate-600 dark:text-slate-300 max-h-40 overflow-y-auto">
                      {n.content}
                    </pre>
                  </div>
                ))}
              </div>
            )}

            {tab === 'maps' && (
              <div className="space-y-3">
                <div className="grid grid-cols-2 gap-1.5">
                  <button disabled={busy} onClick={() => genMap('mindmap')} className="text-xs py-2 rounded-lg bg-indigo-600 text-white font-medium">
                    Generate Mind Map
                  </button>
                  <button disabled={busy} onClick={() => genMap('flowchart')} className="text-xs py-2 rounded-lg bg-slate-800 dark:bg-slate-700 text-white font-medium">
                    Generate Flowchart
                  </button>
                </div>
                {mindmaps.map((m) => (
                  <div key={m.id} className="space-y-1.5">
                    <div className="text-xs font-semibold flex justify-between">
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
                  <button disabled={busy} onClick={() => genQuiz('mcq')} className="text-[11px] py-2 rounded-lg bg-indigo-600 text-white font-medium">
                    MCQs
                  </button>
                  <button disabled={busy} onClick={() => genQuiz('descriptive')} className="text-[11px] py-2 rounded-lg bg-indigo-600 text-white font-medium">
                    Descriptive
                  </button>
                  <button disabled={busy} onClick={() => genQuiz('flashcards')} className="text-[11px] py-2 rounded-lg bg-slate-800 dark:bg-slate-700 text-white font-medium flex items-center justify-center gap-1">
                    <Layers size={11} /> Cards
                  </button>
                </div>

                {activeQuiz && activeQuiz.quiz_type === 'flashcards' && (
                  <div className="space-y-2">
                    {activeQuiz.questions.map((fc, i) => (
                      <details key={i} className="p-2.5 rounded-lg border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950 text-xs">
                        <summary className="font-medium cursor-pointer">{fc.front}</summary>
                        <p className="mt-1.5 text-slate-600 dark:text-slate-300">{fc.back}</p>
                      </details>
                    ))}
                  </div>
                )}

                {activeQuiz && activeQuiz.quiz_type === 'mcq' && (
                  <div className="space-y-2.5">
                    {activeQuiz.questions.map((q, i) => (
                      <div key={i} className="p-2.5 rounded-lg border border-slate-200 dark:border-slate-800 text-xs space-y-1.5">
                        <div className="font-medium">{i + 1}. {q.question}</div>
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
                    <button onClick={submitQuiz} className="w-full py-2 rounded-lg bg-emerald-600 text-white text-xs font-medium">
                      Submit & Evaluate
                    </button>
                    {quizResult && (
                      <div className="p-2 rounded-lg bg-emerald-50 dark:bg-emerald-950/30 text-xs text-emerald-700 dark:text-emerald-300">
                        Score: <b>{quizResult.score}/{quizResult.max_score}</b> ({quizResult.percentage}%)
                      </div>
                    )}
                  </div>
                )}

                {quizzes.length > 0 && !activeQuiz && (
                  <div className="space-y-1">
                    <div className="text-[11px] font-semibold text-slate-500">Saved Quizzes</div>
                    {quizzes.map((q) => (
                      <button
                        key={q.id}
                        onClick={() => { setActiveQuiz(q); setQuizAnswers({}); setQuizResult(null) }}
                        className="w-full text-left p-2 rounded-lg border border-slate-200 dark:border-slate-800 text-xs hover:bg-slate-50 dark:hover:bg-slate-800"
                      >
                        {q.title} <span className="text-[10px] text-slate-400">({q.mode_used})</span>
                      </button>
                    ))}
                  </div>
                )}
              </div>
            )}

            {tab === 'predict' && <PredictionPanel activeNotebook={activeNotebook} />}
            {tab === 'data' && <DatasetDashboard activeNotebook={activeNotebook} allowExternalAi={allowExternalAi} />}
            {tab === 'train' && <TrainingDashboard activeNotebook={activeNotebook} />}

            {tab === 'more' && (
              <div className="space-y-4">
                <form onSubmit={genImage} className="space-y-1.5">
                  <div className="text-xs font-semibold flex items-center gap-1">
                    <ImageIcon size={13} /> Educational Image (Gemini Online Only)
                  </div>
                  <input
                    value={imgPrompt}
                    onChange={(e) => setImgPrompt(e.target.value)}
                    placeholder="Describe diagram (e.g., A* search tree)"
                    className="w-full text-xs px-2.5 py-1.5 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent"
                  />
                  <button disabled={busy} className="w-full text-xs py-1.5 rounded-lg bg-indigo-600 text-white">
                    Generate Image
                  </button>
                </form>

                {images.map((im) => (
                  <div key={im.id} className="rounded-lg border border-slate-200 dark:border-slate-800 overflow-hidden">
                    <img src={im.url} alt={im.title} className="w-full" />
                    <div className="p-2 text-[11px] font-medium">{im.title}</div>
                  </div>
                ))}

                <form onSubmit={runResearch} className="space-y-1.5 pt-2 border-t border-slate-200 dark:border-slate-800">
                  <div className="text-xs font-semibold flex items-center gap-1">
                    <Search size={13} /> Google Search Research (Gemini Online Only)
                  </div>
                  <input
                    value={researchQuery}
                    onChange={(e) => setResearchQuery(e.target.value)}
                    placeholder="Topic to research online..."
                    className="w-full text-xs px-2.5 py-1.5 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent"
                  />
                  <button disabled={busy} className="w-full text-xs py-1.5 rounded-lg bg-slate-800 dark:bg-slate-700 text-white">
                    Run Grounded Research
                  </button>
                </form>

                {research.map((r) => (
                  <div key={r.id} className="p-2 rounded-lg border border-slate-200 dark:border-slate-800 text-[11px] space-y-1">
                    <div className="font-semibold">{r.query_text}</div>
                    <p className="text-slate-600 dark:text-slate-300 whitespace-pre-wrap">{r.summary_text}</p>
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
