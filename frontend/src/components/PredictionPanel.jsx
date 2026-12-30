import React, { useEffect, useState } from 'react'
import { Target, TrendingUp } from 'lucide-react'
import { api } from '../api'

export default function PredictionPanel({ activeNotebook }) {
  const [predictions, setPredictions] = useState([])
  const [papers, setPapers] = useState([])
  const [evaluations, setEvaluations] = useState([])
  const [topK, setTopK] = useState(20)
  const [targetYear, setTargetYear] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [activePred, setActivePred] = useState(null)
  const [evalPaperId, setEvalPaperId] = useState('')

  async function refresh() {
    if (!activeNotebook) return
    const [p, qp, ev] = await Promise.all([
      api.get(`/api/predictions?notebook_id=${activeNotebook.id}`),
      api.get(`/api/documents/papers?notebook_id=${activeNotebook.id}`),
      api.get(`/api/predictions/evaluations?notebook_id=${activeNotebook.id}`),
    ])
    setPredictions(p)
    setPapers(qp)
    setEvaluations(ev)
    if (p.length) setActivePred(p[0])
    if (qp.length && !evalPaperId) setEvalPaperId(String(qp[0].id))
  }

  useEffect(() => {
    refresh()
  }, [activeNotebook?.id])

  async function generate() {
    if (!activeNotebook) return
    setBusy(true)
    setError('')
    try {
      const pred = await api.post('/api/predictions/generate', {
        notebook_id: activeNotebook.id,
        top_k: Number(topK),
        target_year: targetYear ? Number(targetYear) : null,
        generate_model_paper: true,
      })
      setActivePred(pred)
      await refresh()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  async function evaluate() {
    if (!activePred || !evalPaperId) return
    setBusy(true)
    setError('')
    try {
      await api.post('/api/predictions/evaluate', {
        prediction_id: activePred.id,
        actual_paper_id: Number(evalPaperId),
        top_k: Number(topK),
      })
      await refresh()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="space-y-3">
      <div className="text-[10px] text-amber-800 dark:text-amber-300 bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-900 rounded-xl p-2.5">
        Scores represent <b>study priority indices</b> derived from historical frequency, NLP
        similarity, and trained ML/DL models — never guarantees of future exam questions.
      </div>

      <div className="grid grid-cols-2 gap-1.5">
        <select
          value={topK}
          onChange={(e) => setTopK(Number(e.target.value))}
          className="text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-2 py-1.5"
        >
          <option value={10}>Top 10 Questions</option>
          <option value={20}>Top 20 Questions</option>
          <option value={50}>Top 50 Questions</option>
        </select>
        <input
          type="number"
          placeholder="Cutoff year (2025)"
          value={targetYear}
          onChange={(e) => setTargetYear(e.target.value)}
          className="text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-2 py-1.5"
        />
      </div>

      <button
        disabled={busy || !activeNotebook}
        onClick={generate}
        className="w-full flex items-center justify-center gap-1.5 text-xs py-2.5 rounded-xl bg-emerald-800 hover:bg-emerald-900 text-white font-semibold shadow-sm disabled:opacity-50"
      >
        <Target size={13} /> Generate Priority Predictions
      </button>

      {error && (
        <div className="text-[11px] text-rose-600 bg-rose-50 dark:bg-rose-950/40 p-2 rounded-xl">
          {error}
        </div>
      )}

      {papers.length > 0 && activePred && (
        <div className="p-2.5 rounded-xl border border-emerald-200 dark:border-emerald-900 bg-emerald-50/50 dark:bg-emerald-950/20 space-y-1.5">
          <div className="text-[11px] font-bold flex items-center gap-1 text-emerald-900 dark:text-emerald-300">
            <TrendingUp size={13} /> Evaluate vs Actual Exam Paper
          </div>
          <div className="flex gap-1.5">
            <select
              value={evalPaperId}
              onChange={(e) => setEvalPaperId(e.target.value)}
              className="flex-1 text-[11px] rounded-lg border border-emerald-200 dark:border-emerald-800 bg-white dark:bg-slate-800 px-2 py-1"
            >
              {papers.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.title} ({p.exam_year})
                </option>
              ))}
            </select>
            <button
              onClick={evaluate}
              disabled={busy}
              className="text-[11px] px-3 py-1 rounded-lg bg-emerald-700 text-white font-semibold hover:bg-emerald-800"
            >
              Score
            </button>
          </div>
          {evaluations[0] && (
            <div className="text-[10px] text-emerald-800 dark:text-emerald-300 grid grid-cols-2 gap-1 pt-1">
              <span>Precision@K: <b>{(evaluations[0].precision_at_k * 100).toFixed(1)}%</b></span>
              <span>Recall@K: <b>{(evaluations[0].recall_at_k * 100).toFixed(1)}%</b></span>
              <span>F1 Score: <b>{(evaluations[0].f1_score * 100).toFixed(1)}%</b></span>
              <span>Marks Cov: <b>{(evaluations[0].marks_weighted_coverage * 100).toFixed(1)}%</b></span>
            </div>
          )}
        </div>
      )}

      {activePred && (
        <div className="max-h-72 overflow-y-auto space-y-2 pr-0.5">
          {activePred.predicted_items?.map((item, idx) => (
            <div
              key={idx}
              className="p-2.5 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-950 text-[11px] space-y-1 shadow-sm"
            >
              <div className="flex items-start justify-between gap-2">
                <span className="font-semibold text-slate-800 dark:text-slate-100 leading-snug">
                  #{idx + 1} {item.question}
                </span>
                <span className="shrink-0 px-1.5 py-0.5 rounded-lg bg-emerald-100 dark:bg-emerald-950 text-emerald-800 dark:text-emerald-300 font-bold text-[10px]">
                  {item.study_priority_score}
                </span>
              </div>
              <div className="text-[10px] text-slate-500">
                {item.unit} · {item.expected_marks}M · seen {item.historical_occurrences}x
              </div>
              <div className="text-[10px] text-slate-400">
                {item.reasons?.join(' • ')}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
