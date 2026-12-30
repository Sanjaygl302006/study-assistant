import React, { useEffect, useState } from 'react'
import { Activity, CheckCircle, Cpu } from 'lucide-react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { api } from '../api'

export default function TrainingDashboard({ activeNotebook }) {
  const [models, setModels] = useState([])
  const [retrainInfo, setRetrainInfo] = useState(null)
  const [epochs, setEpochs] = useState(25)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function refresh() {
    if (!activeNotebook) return
    const [m, rc] = await Promise.all([
      api.get(`/api/training/models?notebook_id=${activeNotebook.id}`),
      api.get(`/api/training/retrain-check?notebook_id=${activeNotebook.id}`),
    ])
    setModels(m)
    setRetrainInfo(rc)
  }

  useEffect(() => {
    refresh()
  }, [activeNotebook?.id])

  async function startTrain() {
    if (!activeNotebook) return
    setBusy(true)
    setError('')
    try {
      const res = await api.post('/api/training/start', {
        notebook_id: activeNotebook.id,
        epochs: Number(epochs),
      })
      if (res.status === 'failed') setError(res.error_message || 'Training failed')
      await refresh()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  async function activate(id) {
    await api.post(`/api/training/models/${id}/activate`)
    refresh()
  }

  const annModel = models.find((m) => m.history && m.history.length > 0)
  const chartData = models.slice(0, 6).map((m) => ({
    name: m.algorithm.replace('_numpy', ''),
    valF1: Number((m.val_f1 * 100).toFixed(1)),
    valAcc: Number((m.val_accuracy * 100).toFixed(1)),
  }))

  return (
    <div className="space-y-3">
      {retrainInfo && (
        <div className="text-[11px] rounded-lg p-2 bg-slate-100 dark:bg-slate-800/70 flex items-center justify-between">
          <span>
            Validated: <b>{retrainInfo.validated_records}</b> · New:{' '}
            <b>{retrainInfo.new_records_since_last_train}</b>
          </span>
          {retrainInfo.should_retrain && (
            <span className="text-amber-600 dark:text-amber-400 font-semibold">Retrain ready</span>
          )}
        </div>
      )}

      <div className="flex gap-2 items-center">
        <label className="text-[11px] text-slate-500 flex items-center gap-1">
          Epochs:
          <input
            type="number"
            min={5}
            max={200}
            value={epochs}
            onChange={(e) => setEpochs(e.target.value)}
            className="w-14 text-xs px-1.5 py-1 rounded border border-slate-300 dark:border-slate-700 bg-transparent"
          />
        </label>
        <button
          disabled={busy || !activeNotebook}
          onClick={startTrain}
          className="flex-1 flex items-center justify-center gap-1.5 text-xs py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white font-medium disabled:opacity-50"
        >
          {busy ? <Activity size={13} className="animate-pulse" /> : <Cpu size={13} />}
          {busy ? 'Training ML & ANN...' : 'Train Offline Models'}
        </button>
      </div>

      {error && (
        <div className="text-[11px] text-red-600 bg-red-50 dark:bg-red-950/40 p-2 rounded-lg">
          {error}
        </div>
      )}

      {chartData.length > 0 && (
        <div className="space-y-1">
          <div className="text-[11px] font-semibold text-slate-500">Model Comparison (Val % )</div>
          <div className="h-36 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                <XAxis dataKey="name" tick={{ fontSize: 9 }} />
                <YAxis tick={{ fontSize: 9 }} domain={[0, 100]} />
                <Tooltip />
                <Bar dataKey="valAcc" name="Val Acc %" fill="#6366f1" radius={[4, 4, 0, 0]} />
                <Bar dataKey="valF1" name="Val F1 %" fill="#10b981" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {annModel && (
        <div className="space-y-1">
          <div className="text-[11px] font-semibold text-slate-500">
            ANN / MLP Loss & Accuracy ({annModel.model_name})
          </div>
          <div className="h-36 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={annModel.history}>
                <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                <XAxis dataKey="epoch" tick={{ fontSize: 9 }} />
                <YAxis tick={{ fontSize: 9 }} />
                <Tooltip />
                <Line type="monotone" dataKey="loss" name="Loss" stroke="#ef4444" dot={false} strokeWidth={2} />
                <Line type="monotone" dataKey="val_acc" name="Val Acc" stroke="#10b981" dot={false} strokeWidth={2} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      <div className="space-y-1.5 max-h-48 overflow-y-auto">
        {models.map((m) => (
          <div
            key={m.id}
            className={`p-2 rounded-lg border text-[11px] flex items-center justify-between ${
              m.is_active
                ? 'border-emerald-400 bg-emerald-50/50 dark:bg-emerald-950/20'
                : 'border-slate-200 dark:border-slate-800'
            }`}
          >
            <div>
              <div className="font-semibold flex items-center gap-1">
                {m.model_name}
                {m.is_active && <CheckCircle size={12} className="text-emerald-600" />}
              </div>
              <div className="text-[10px] text-slate-500">
                Val F1: {m.val_f1} · Acc: {m.val_accuracy} · P: {m.val_precision} · R: {m.val_recall}
              </div>
            </div>
            {!m.is_active && (
              <button
                onClick={() => activate(m.id)}
                className="text-[10px] px-2 py-1 rounded bg-slate-200 dark:bg-slate-800 hover:bg-indigo-600 hover:text-white"
              >
                Use
              </button>
            )}
          </div>
        ))}
      </div>
    </div>
  )
}
