import React, { useEffect, useState } from 'react'
import { CheckCircle2, Database, Download, FileText, RefreshCw } from 'lucide-react'
import { api, getToken } from '../api'

export default function DatasetDashboard({ activeNotebook, allowExternalAi }) {
  const [datasets, setDatasets] = useState([])
  const [selectedDs, setSelectedDs] = useState(null)
  const [records, setRecords] = useState([])
  const [originFilter, setOriginFilter] = useState('all')
  const [includeSynthetic, setIncludeSynthetic] = useState(false)
  const [busy, setBusy] = useState(false)

  async function loadDatasets() {
    if (!activeNotebook) return
    const list = await api.get(`/api/datasets?notebook_id=${activeNotebook.id}`)
    setDatasets(list)
    if (list.length && !selectedDs) setSelectedDs(list[0])
    else if (list.length && selectedDs) {
      const updated = list.find((d) => d.id === selectedDs.id) || list[0]
      setSelectedDs(updated)
    }
  }

  async function loadRecords(dsId, origin = originFilter) {
    if (!dsId) return
    const recs = await api.get(`/api/datasets/${dsId}/records?origin=${origin}&limit=100`)
    setRecords(recs)
  }

  useEffect(() => {
    setSelectedDs(null)
    setRecords([])
    loadDatasets()
  }, [activeNotebook?.id])

  useEffect(() => {
    if (selectedDs) loadRecords(selectedDs.id, originFilter)
  }, [selectedDs?.id, originFilter])

  async function generate() {
    if (!activeNotebook) return
    setBusy(true)
    try {
      const ds = await api.post('/api/datasets/generate', {
        notebook_id: activeNotebook.id,
        include_synthetic: includeSynthetic,
        allow_external_ai: allowExternalAi,
      })
      await loadDatasets()
      setSelectedDs(ds)
      await loadRecords(ds.id, originFilter)
    } finally {
      setBusy(false)
    }
  }

  async function toggleValidated(rec) {
    await api.patch(`/api/datasets/records/${rec.id}`, { is_validated: !rec.is_validated })
    loadRecords(selectedDs.id, originFilter)
    loadDatasets()
  }

  async function download(fmt) {
    if (!selectedDs) return
    const res = await fetch(
      `/api/datasets/${selectedDs.id}/export?fmt=${fmt}&origin=${originFilter}`,
      { headers: { Authorization: `Bearer ${getToken()}` } }
    )
    const blob = await res.blob()
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `dataset_${selectedDs.id}.${fmt}`
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <div className="space-y-3">
      <div className="space-y-2">
        <button
          disabled={busy || !activeNotebook}
          onClick={generate}
          className="w-full flex items-center justify-center gap-2 text-xs py-2.5 rounded-xl bg-emerald-800 hover:bg-emerald-900 text-white font-semibold shadow-sm transition disabled:opacity-50"
        >
          {busy ? <RefreshCw size={14} className="animate-spin" /> : <Database size={14} />}
          Auto-Generate Dataset from Sources
        </button>
        <label className="flex items-center gap-2 text-[11px] text-slate-500 dark:text-slate-400">
          <input
            type="checkbox"
            checked={includeSynthetic}
            onChange={(e) => setIncludeSynthetic(e.target.checked)}
            className="rounded border-slate-300 text-emerald-600 focus:ring-emerald-500"
          />
          Include synthetic Gemini records (kept separate from real data)
        </label>
      </div>

      {datasets.length > 0 && (
        <div className="space-y-2.5">
          <select
            value={selectedDs?.id || ''}
            onChange={(e) => setSelectedDs(datasets.find((d) => d.id === Number(e.target.value)))}
            className="w-full text-xs rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-2.5 py-2 font-medium"
          >
            {datasets.map((d) => (
              <option key={d.id} value={d.id}>
                {d.name} ({d.validated_count}/{d.record_count} validated · {d.origin_type})
              </option>
            ))}
          </select>

          <div className="flex items-center justify-between gap-2">
            <select
              value={originFilter}
              onChange={(e) => setOriginFilter(e.target.value)}
              className="text-[11px] rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-2 py-1.5"
            >
              <option value="all">All records</option>
              <option value="real">Real historical only</option>
              <option value="synthetic">Synthetic only</option>
            </select>
            <div className="flex gap-1">
              {['csv', 'json', 'jsonl'].map((fmt) => (
                <button
                  key={fmt}
                  onClick={() => download(fmt)}
                  className="text-[10px] px-2 py-1 rounded-lg border border-slate-200 dark:border-slate-700 hover:bg-emerald-50 dark:hover:bg-slate-800 flex items-center gap-1 uppercase font-semibold text-slate-700 dark:text-slate-200"
                >
                  <Download size={10} /> {fmt}
                </button>
              ))}
            </div>
          </div>

          <div className="pt-1 text-xs font-bold text-slate-800 dark:text-white border-t border-slate-100 dark:border-slate-800">
            Generated / Retrieved Questions
          </div>

          <div className="space-y-2 max-h-[380px] overflow-y-auto pr-0.5">
            {records.map((r) => (
              <div
                key={r.id}
                className="p-2.5 rounded-xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-950 hover:border-emerald-300 dark:hover:border-emerald-800 transition flex items-start gap-2.5 shadow-sm"
              >
                <span className="h-7 w-7 rounded-lg bg-emerald-50 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-400 flex items-center justify-center shrink-0 mt-0.5">
                  <FileText size={13} />
                </span>
                <div className="flex-1 min-w-0">
                  <div className="text-[12px] font-semibold text-slate-800 dark:text-slate-100 leading-snug">
                    {r.question}
                  </div>
                  <div className="text-[10px] text-slate-500 mt-1 flex flex-wrap gap-1.5">
                    <span>{r.unit}</span>
                    <span>· {r.marks}M</span>
                    {r.exam_year && <span>· {r.exam_year}</span>}
                    <span>· freq:{r.frequency}</span>
                    <span
                      className={
                        r.is_synthetic
                          ? 'text-purple-600 font-semibold'
                          : 'text-emerald-700 font-semibold'
                      }
                    >
                      · {r.is_synthetic ? 'synthetic' : 'real'}
                    </span>
                  </div>
                </div>
                <button
                  onClick={() => toggleValidated(r)}
                  title={r.is_validated ? 'Validated' : 'Mark validated'}
                  className={
                    r.is_validated ? 'text-emerald-600 shrink-0' : 'text-slate-300 shrink-0'
                  }
                >
                  <CheckCircle2 size={16} />
                </button>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
