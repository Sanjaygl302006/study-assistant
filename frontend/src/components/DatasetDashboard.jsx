import React, { useEffect, useState } from 'react'
import { CheckCircle2, Database, Download, RefreshCw } from 'lucide-react'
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
    const res = await fetch(`/api/datasets/${selectedDs.id}/export?fmt=${fmt}&origin=${originFilter}`, {
      headers: { Authorization: `Bearer ${getToken()}` },
    })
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
      <div className="flex flex-col gap-2">
        <button
          disabled={busy || !activeNotebook}
          onClick={generate}
          className="w-full flex items-center justify-center gap-1.5 text-xs py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white font-medium disabled:opacity-50"
        >
          {busy ? <RefreshCw size={13} className="animate-spin" /> : <Database size={13} />}
          Auto-Generate Dataset from Sources
        </button>
        <label className="flex items-center gap-1.5 text-[11px] text-slate-500">
          <input
            type="checkbox"
            checked={includeSynthetic}
            onChange={(e) => setIncludeSynthetic(e.target.checked)}
          />
          Include synthetic Gemini records (kept separate from real data)
        </label>
      </div>

      {datasets.length > 0 && (
        <div className="space-y-2">
          <select
            value={selectedDs?.id || ''}
            onChange={(e) => setSelectedDs(datasets.find((d) => d.id === Number(e.target.value)))}
            className="w-full text-xs rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-2 py-1.5"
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
              className="text-[11px] rounded border border-slate-300 dark:border-slate-700 bg-transparent px-2 py-1"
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
                  className="text-[10px] px-2 py-1 rounded border border-slate-300 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 flex items-center gap-1 uppercase"
                >
                  <Download size={10} /> {fmt}
                </button>
              ))}
            </div>
          </div>

          <div className="max-h-72 overflow-y-auto space-y-1.5 pr-1">
            {records.map((r) => (
              <div
                key={r.id}
                className="p-2 rounded-lg border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950 text-[11px] space-y-1"
              >
                <div className="flex items-start justify-between gap-2">
                  <span className="font-medium leading-snug">{r.question}</span>
                  <button
                    onClick={() => toggleValidated(r)}
                    title={r.is_validated ? 'Validated' : 'Mark validated'}
                    className={r.is_validated ? 'text-emerald-600' : 'text-slate-400'}
                  >
                    <CheckCircle2 size={14} />
                  </button>
                </div>
                <div className="text-[10px] text-slate-500 flex flex-wrap gap-1.5">
                  <span>{r.unit}</span>
                  <span>· {r.marks}M</span>
                  {r.exam_year && <span>· {r.exam_year}</span>}
                  <span>· freq:{r.frequency}</span>
                  <span className={r.is_synthetic ? 'text-purple-500' : 'text-emerald-600'}>
                    · {r.is_synthetic ? 'synthetic' : 'real'}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
