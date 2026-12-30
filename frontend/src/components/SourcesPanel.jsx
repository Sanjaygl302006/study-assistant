import React, { useRef, useState } from 'react'
import {
  FilePlus2,
  FileText,
  FolderPlus,
  Globe,
  Pencil,
  Trash2,
  Upload,
} from 'lucide-react'
import { api } from '../api'

export default function SourcesPanel({
  notebooks,
  activeNotebook,
  documents,
  selectedDocIds,
  onSelectNotebook,
  onToggleDoc,
  onRefreshNotebooks,
  onRefreshDocuments,
}) {
  const fileRef = useRef(null)
  const [newNbTitle, setNewNbTitle] = useState('')
  const [newNbSubject, setNewNbSubject] = useState('Artificial Intelligence (BCS515B)')
  const [showNewNb, setShowNewNb] = useState(false)
  const [urlInput, setUrlInput] = useState('')
  const [showUrl, setShowUrl] = useState(false)
  const [uploadCategory, setUploadCategory] = useState('')
  const [isActualPaper, setIsActualPaper] = useState(false)
  const [examYear, setExamYear] = useState('')
  const [busy, setBusy] = useState(false)
  const [msg, setMsg] = useState('')
  const [previewDoc, setPreviewDoc] = useState(null)

  async function createNotebook(e) {
    e.preventDefault()
    if (!newNbTitle.trim()) return
    const nb = await api.post('/api/notebooks', {
      title: newNbTitle.trim(),
      subject: newNbSubject.trim() || 'General',
    })
    setNewNbTitle('')
    setShowNewNb(false)
    await onRefreshNotebooks(nb.id)
  }

  async function handleUpload(e) {
    const files = Array.from(e.target.files || [])
    if (!files.length || !activeNotebook) return
    setBusy(true)
    setMsg(`Processing ${files.length} file(s)...`)
    try {
      const fd = new FormData()
      fd.append('notebook_id', String(activeNotebook.id))
      if (uploadCategory) fd.append('doc_category', uploadCategory)
      if (examYear) fd.append('exam_year', examYear)
      fd.append('is_actual_exam_paper', String(isActualPaper))
      files.forEach((f) => fd.append('files', f))
      const res = await api.post('/api/documents/upload', fd)
      const dups = res.results.filter((r) => r.status === 'duplicate').length
      const errs = res.results.filter((r) => r.status === 'error').length
      setMsg(
        `Uploaded ${res.uploaded} file(s)` +
          (dups ? ` · ${dups} duplicate(s) skipped` : '') +
          (errs ? ` · ${errs} error(s)` : '')
      )
      await onRefreshDocuments()
      await onRefreshNotebooks(activeNotebook.id)
    } catch (err) {
      setMsg(`Error: ${err.message}`)
    } finally {
      setBusy(false)
      e.target.value = ''
    }
  }

  async function handleIngestUrl(e) {
    e.preventDefault()
    if (!urlInput.trim() || !activeNotebook) return
    setBusy(true)
    try {
      await api.post('/api/documents/ingest-url', {
        notebook_id: activeNotebook.id,
        url: urlInput.trim(),
      })
      setUrlInput('')
      setShowUrl(false)
      setMsg('URL ingested successfully.')
      await onRefreshDocuments()
    } catch (err) {
      setMsg(`URL error: ${err.message}`)
    } finally {
      setBusy(false)
    }
  }

  async function handleRename(doc) {
    const next = window.prompt('Rename source:', doc.display_name)
    if (!next || next.trim() === doc.display_name) return
    await api.patch(`/api/documents/${doc.id}`, { display_name: next.trim() })
    await onRefreshDocuments()
  }

  async function handleDelete(doc) {
    if (!window.confirm(`Delete "${doc.display_name}"?`)) return
    await api.del(`/api/documents/${doc.id}`)
    await onRefreshDocuments()
    if (previewDoc?.id === doc.id) setPreviewDoc(null)
  }

  async function openPreview(doc) {
    const full = await api.get(`/api/documents/${doc.id}`)
    setPreviewDoc(full)
  }

  return (
    <aside className="flex flex-col h-full bg-white dark:bg-slate-900 border-r border-slate-200 dark:border-slate-800 overflow-hidden">
      {/* Notebooks selector */}
      <div className="p-3 border-b border-slate-200 dark:border-slate-800 space-y-2">
        <div className="flex items-center justify-between">
          <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            Sources
          </h2>
          <button
            onClick={() => setShowNewNb((v) => !v)}
            className="text-xs flex items-center gap-1 text-indigo-600 dark:text-indigo-400 hover:underline"
          >
            <FolderPlus size={13} /> New
          </button>
        </div>

        <select
          value={activeNotebook?.id || ''}
          onChange={(e) => {
            const found = notebooks.find((n) => n.id === Number(e.target.value))
            if (found) onSelectNotebook(found)
          }}
          className="w-full text-sm rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-2.5 py-1.5"
        >
          {notebooks.length === 0 && <option value="">No notebooks yet</option>}
          {notebooks.map((nb) => (
            <option key={nb.id} value={nb.id}>
              {nb.title} ({nb.document_count}/{nb.source_capacity})
            </option>
          ))}
        </select>

        {showNewNb && (
          <form onSubmit={createNotebook} className="space-y-2 pt-1">
            <input
              value={newNbTitle}
              onChange={(e) => setNewNbTitle(e.target.value)}
              placeholder="Notebook title (e.g., BCS515B AI)"
              className="w-full text-xs px-2.5 py-1.5 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent"
            />
            <input
              value={newNbSubject}
              onChange={(e) => setNewNbSubject(e.target.value)}
              placeholder="Subject"
              className="w-full text-xs px-2.5 py-1.5 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent"
            />
            <button className="w-full text-xs py-1.5 rounded-lg bg-indigo-600 text-white font-medium hover:bg-indigo-700">
              Create Notebook
            </button>
          </form>
        )}
      </div>

      {/* Upload controls */}
      {activeNotebook && (
        <div className="p-3 border-b border-slate-200 dark:border-slate-800 space-y-2">
          <div className="flex gap-1.5">
            <button
              disabled={busy}
              onClick={() => fileRef.current?.click()}
              className="flex-1 flex items-center justify-center gap-1.5 text-xs py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white font-medium disabled:opacity-60"
            >
              <Upload size={13} /> Add Files (up to 50)
            </button>
            <button
              onClick={() => setShowUrl((v) => !v)}
              className="px-2.5 py-2 rounded-lg border border-slate-300 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 text-xs"
              title="Add website URL"
            >
              <Globe size={14} />
            </button>
          </div>
          <input
            ref={fileRef}
            type="file"
            multiple
            className="hidden"
            accept=".pdf,.docx,.doc,.pptx,.txt,.md,.csv,.xlsx,.xls,.json,.html,.htm,.png,.jpg,.jpeg,.webp,.bmp,.tiff"
            onChange={handleUpload}
          />

          <div className="grid grid-cols-2 gap-1.5">
            <select
              value={uploadCategory}
              onChange={(e) => setUploadCategory(e.target.value)}
              className="text-[11px] rounded border border-slate-200 dark:border-slate-700 bg-transparent px-1.5 py-1"
            >
              <option value="">Auto-classify</option>
              <option value="notes">Notes</option>
              <option value="syllabus">Syllabus</option>
              <option value="question_paper">Question Paper</option>
              <option value="textbook">Textbook</option>
              <option value="research_paper">Research Paper</option>
            </select>
            <input
              type="number"
              placeholder="Year (opt)"
              value={examYear}
              onChange={(e) => setExamYear(e.target.value)}
              className="text-[11px] rounded border border-slate-200 dark:border-slate-700 bg-transparent px-2 py-1"
            />
          </div>
          <label className="flex items-center gap-1.5 text-[11px] text-slate-600 dark:text-slate-400">
            <input
              type="checkbox"
              checked={isActualPaper}
              onChange={(e) => setIsActualPaper(e.target.checked)}
            />
            Mark as actual exam paper (for evaluation)
          </label>

          {showUrl && (
            <form onSubmit={handleIngestUrl} className="flex gap-1.5">
              <input
                value={urlInput}
                onChange={(e) => setUrlInput(e.target.value)}
                placeholder="https://..."
                className="flex-1 text-xs px-2 py-1 rounded border border-slate-300 dark:border-slate-700 bg-transparent"
              />
              <button className="text-xs px-2.5 py-1 rounded bg-slate-800 dark:bg-slate-700 text-white">
                Add
              </button>
            </form>
          )}

          {msg && (
            <div className="text-[11px] text-indigo-700 dark:text-indigo-300 bg-indigo-50 dark:bg-indigo-950/40 rounded p-1.5">
              {msg}
            </div>
          )}
        </div>
      )}

      {/* Documents list */}
      <div className="flex-1 overflow-y-auto p-2 space-y-1">
        {documents.length === 0 ? (
          <div className="text-center py-10 px-4 text-xs text-slate-400">
            <FilePlus2 size={28} className="mx-auto mb-2 opacity-50" />
            Upload PDFs, DOCX, PPTX, CSV, images, or question papers to start.
          </div>
        ) : (
          documents.map((doc) => (
            <div
              key={doc.id}
              className="group rounded-lg p-2 hover:bg-slate-100 dark:hover:bg-slate-800/70 transition border border-transparent hover:border-slate-200 dark:hover:border-slate-700"
            >
              <div className="flex items-start gap-2">
                <input
                  type="checkbox"
                  checked={selectedDocIds.includes(doc.id)}
                  onChange={() => onToggleDoc(doc.id)}
                  className="mt-1 shrink-0"
                />
                <div className="flex-1 min-w-0 cursor-pointer" onClick={() => openPreview(doc)}>
                  <div className="flex items-center gap-1.5">
                    <FileText size={13} className="text-indigo-500 shrink-0" />
                    <span className="text-xs font-medium truncate">{doc.display_name}</span>
                  </div>
                  <div className="text-[10px] text-slate-500 dark:text-slate-400 mt-0.5 truncate">
                    {doc.unit || 'Unit 1'} · {doc.doc_category}
                    {doc.exam_year ? ` · ${doc.exam_year}` : ''} · {doc.chunk_count} chunks
                  </div>
                </div>
                <div className="hidden group-hover:flex items-center gap-1 shrink-0">
                  <button onClick={() => handleRename(doc)} title="Rename" className="p-1 hover:text-indigo-600">
                    <Pencil size={12} />
                  </button>
                  <button onClick={() => handleDelete(doc)} title="Delete" className="p-1 hover:text-red-500">
                    <Trash2 size={12} />
                  </button>
                </div>
              </div>
            </div>
          ))
        )}
      </div>

      {/* Preview drawer */}
      {previewDoc && (
        <div className="border-t border-slate-200 dark:border-slate-800 p-3 bg-slate-50 dark:bg-slate-950 max-h-48 overflow-y-auto">
          <div className="flex items-center justify-between mb-1">
            <span className="text-xs font-semibold truncate">{previewDoc.display_name}</span>
            <button onClick={() => setPreviewDoc(null)} className="text-[11px] text-slate-500 hover:underline">
              Close
            </button>
          </div>
          <pre className="text-[11px] whitespace-pre-wrap text-slate-600 dark:text-slate-300 font-sans">
            {previewDoc.extracted_text?.slice(0, 1200) || '(No text extracted)'}
          </pre>
        </div>
      )}
    </aside>
  )
}
