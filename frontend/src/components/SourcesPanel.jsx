import React, { useRef, useState } from 'react'
import {
  CheckSquare,
  CloudUpload,
  FileSpreadsheet,
  FileText,
  Filter,
  Globe,
  ListFilter,
  MoreHorizontal,
  Pencil,
  Square,
  Trash2,
} from 'lucide-react'
import { api } from '../api'

function FileBadge({ fileType }) {
  const t = (fileType || '').toLowerCase()
  const isSheet = t === 'csv' || t === 'xlsx' || t === 'xls'
  const isPpt = t === 'pptx' || t === 'ppt'
  const isTxt = t === 'txt' || t === 'md'
  if (isSheet) return <FileSpreadsheet size={16} className="text-emerald-600 shrink-0" />
  if (isPpt) return <FileText size={16} className="text-orange-500 shrink-0" />
  if (isTxt) return <FileText size={16} className="text-blue-500 shrink-0" />
  return <FileText size={16} className="text-rose-500 shrink-0" />
}

export default function SourcesPanel({
  activeNotebook,
  documents,
  selectedDocIds,
  searchQuery,
  onToggleDoc,
  onRefreshNotebooks,
  onRefreshDocuments,
}) {
  const fileRef = useRef(null)
  const [urlInput, setUrlInput] = useState('')
  const [showUrl, setShowUrl] = useState(false)
  const [uploadCategory, setUploadCategory] = useState('')
  const [isActualPaper, setIsActualPaper] = useState(false)
  const [examYear, setExamYear] = useState('')
  const [busy, setBusy] = useState(false)
  const [msg, setMsg] = useState('')
  const [menuDocId, setMenuDocId] = useState(null)
  const [previewDoc, setPreviewDoc] = useState(null)

  const filteredDocs = documents.filter((d) => {
    if (!searchQuery?.trim()) return true
    const q = searchQuery.toLowerCase()
    return (
      d.display_name.toLowerCase().includes(q) ||
      (d.unit || '').toLowerCase().includes(q) ||
      (d.doc_category || '').toLowerCase().includes(q)
    )
  })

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
          (dups ? ` · ${dups} duplicate(s)` : '') +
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
      await onRefreshNotebooks(activeNotebook.id)
    } catch (err) {
      setMsg(`URL error: ${err.message}`)
    } finally {
      setBusy(false)
    }
  }

  async function handleRename(doc) {
    setMenuDocId(null)
    const next = window.prompt('Rename source:', doc.display_name)
    if (!next || next.trim() === doc.display_name) return
    await api.patch(`/api/documents/${doc.id}`, { display_name: next.trim() })
    await onRefreshDocuments()
  }

  async function handleDelete(doc) {
    setMenuDocId(null)
    if (!window.confirm(`Delete "${doc.display_name}"?`)) return
    await api.del(`/api/documents/${doc.id}`)
    await onRefreshDocuments()
    await onRefreshNotebooks(activeNotebook.id)
    if (previewDoc?.id === doc.id) setPreviewDoc(null)
  }

  async function openPreview(doc) {
    const full = await api.get(`/api/documents/${doc.id}`)
    setPreviewDoc(full)
  }

  return (
    <aside className="flex flex-col h-full bg-white dark:bg-slate-900 rounded-2xl border border-slate-200/80 dark:border-slate-800 shadow-sm overflow-hidden">
      {/* Header */}
      <div className="px-4 pt-3.5 pb-2.5 flex items-center justify-between">
        <h2 className="text-sm font-bold text-slate-900 dark:text-white">
          Sources{' '}
          <span className="text-slate-500 font-semibold">
            ({documents.length} / {activeNotebook?.source_capacity || 1250})
          </span>
        </h2>
        <div className="flex items-center gap-1.5 text-slate-500">
          <button
            onClick={() => setShowUrl((v) => !v)}
            className="p-1.5 rounded-lg hover:bg-emerald-50 dark:hover:bg-slate-800 hover:text-emerald-700"
            title="Ingest website URL"
          >
            <Globe size={15} />
          </button>
          <button className="p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800" title="Filter">
            <Filter size={15} />
          </button>
          <button className="p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800" title="Sort">
            <ListFilter size={15} />
          </button>
        </div>
      </div>

      {/* Dropzone upload card */}
      {activeNotebook && (
        <div className="px-3.5 pb-3 space-y-2.5 border-b border-slate-100 dark:border-slate-800">
          <button
            disabled={busy}
            onClick={() => fileRef.current?.click()}
            className="w-full rounded-xl border-2 border-dashed border-emerald-400/70 bg-emerald-50/60 dark:bg-emerald-950/30 hover:bg-emerald-50 dark:hover:bg-emerald-950/50 py-3.5 px-3 flex flex-col items-center justify-center transition disabled:opacity-60"
          >
            <CloudUpload size={24} className="text-emerald-700 dark:text-emerald-400 mb-1" />
            <span className="text-xs font-bold text-slate-800 dark:text-emerald-100">
              {busy ? 'Processing files...' : 'Add Files (up to 50)'}
            </span>
            <span className="text-[11px] text-slate-500 dark:text-slate-400">
              PDF, DOCX, PPTX, TXT, Images...
            </span>
          </button>
          <input
            ref={fileRef}
            type="file"
            multiple
            className="hidden"
            accept=".pdf,.docx,.doc,.pptx,.txt,.md,.csv,.xlsx,.xls,.json,.html,.htm,.png,.jpg,.jpeg,.webp,.bmp,.tiff"
            onChange={handleUpload}
          />

          <div className="grid grid-cols-2 gap-2">
            <select
              value={uploadCategory}
              onChange={(e) => setUploadCategory(e.target.value)}
              className="text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-2 py-1.5 text-slate-700 dark:text-slate-200 focus:outline-none focus:ring-2 focus:ring-emerald-500/40"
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
              placeholder="Year"
              value={examYear}
              onChange={(e) => setExamYear(e.target.value)}
              className="text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-2.5 py-1.5 focus:outline-none focus:ring-2 focus:ring-emerald-500/40"
            />
          </div>

          <label className="flex items-center gap-2 text-xs text-slate-600 dark:text-slate-400 cursor-pointer">
            <input
              type="checkbox"
              checked={isActualPaper}
              onChange={(e) => setIsActualPaper(e.target.checked)}
              className="rounded border-slate-300 text-emerald-600 focus:ring-emerald-500"
            />
            <span>Mark as actual exam paper</span>
          </label>

          {showUrl && (
            <form onSubmit={handleIngestUrl} className="flex gap-1.5">
              <input
                value={urlInput}
                onChange={(e) => setUrlInput(e.target.value)}
                placeholder="https://example.edu/notes"
                className="flex-1 text-xs px-2.5 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800"
              />
              <button className="text-xs px-3 py-1.5 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white font-medium">
                Add
              </button>
            </form>
          )}

          {msg && (
            <div className="text-[11px] text-emerald-800 dark:text-emerald-200 bg-emerald-50 dark:bg-emerald-950/50 border border-emerald-200 dark:border-emerald-800 rounded-lg px-2.5 py-1.5">
              {msg}
            </div>
          )}
        </div>
      )}

      {/* Sources list */}
      <div className="flex-1 overflow-y-auto px-2 py-2 space-y-1">
        {filteredDocs.length === 0 ? (
          <div className="text-center py-10 px-4 text-xs text-slate-400">
            No matching sources yet. Upload PDFs, PPTX, DOCX, CSV, or images to begin.
          </div>
        ) : (
          filteredDocs.map((doc) => {
            const selected = selectedDocIds.includes(doc.id)
            return (
              <div
                key={doc.id}
                className={`relative rounded-xl px-2.5 py-2 transition flex items-center gap-2.5 border ${
                  selected
                    ? 'bg-emerald-50/70 dark:bg-emerald-950/30 border-emerald-200 dark:border-emerald-800/70'
                    : 'border-transparent hover:bg-slate-50 dark:hover:bg-slate-800/60'
                }`}
              >
                <button
                  onClick={() => onToggleDoc(doc.id)}
                  className="shrink-0 text-emerald-700 dark:text-emerald-400"
                  title="Select source for chat grounding"
                >
                  {selected ? (
                    <CheckSquare size={16} className="fill-emerald-700 text-white dark:fill-emerald-500" />
                  ) : (
                    <Square size={16} className="text-slate-300 dark:text-slate-600" />
                  )}
                </button>

                <FileBadge fileType={doc.file_type} />

                <div className="flex-1 min-w-0 cursor-pointer" onClick={() => openPreview(doc)}>
                  <div className="text-xs font-semibold text-slate-800 dark:text-slate-100 truncate">
                    {doc.display_name}
                  </div>
                  <div className="text-[11px] text-slate-500 dark:text-slate-400 truncate">
                    {doc.unit || 'Unit 1'} · {doc.doc_category} · {doc.chunk_count} chunks
                  </div>
                </div>

                <button
                  onClick={() => setMenuDocId(menuDocId === doc.id ? null : doc.id)}
                  className="p-1 rounded-md text-slate-400 hover:text-slate-700 dark:hover:text-slate-200 hover:bg-slate-200/60 dark:hover:bg-slate-700"
                >
                  <MoreHorizontal size={14} />
                </button>

                {menuDocId === doc.id && (
                  <div className="absolute right-2 top-9 z-20 w-32 rounded-lg bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 shadow-lg py-1 text-xs">
                    <button
                      onClick={() => handleRename(doc)}
                      className="w-full px-3 py-1.5 flex items-center gap-2 hover:bg-slate-100 dark:hover:bg-slate-700"
                    >
                      <Pencil size={12} /> Rename
                    </button>
                    <button
                      onClick={() => handleDelete(doc)}
                      className="w-full px-3 py-1.5 flex items-center gap-2 text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-950/40"
                    >
                      <Trash2 size={12} /> Delete
                    </button>
                  </div>
                )}
              </div>
            )
          })
        )}
      </div>

      {/* Preview drawer */}
      {previewDoc && (
        <div className="border-t border-slate-200 dark:border-slate-800 p-3 bg-emerald-50/40 dark:bg-slate-950 max-h-44 overflow-y-auto">
          <div className="flex items-center justify-between mb-1">
            <span className="text-xs font-semibold truncate">{previewDoc.display_name}</span>
            <button
              onClick={() => setPreviewDoc(null)}
              className="text-[11px] text-emerald-700 dark:text-emerald-400 hover:underline font-medium"
            >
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
