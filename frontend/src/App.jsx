import React, { useEffect, useState } from 'react'
import { api, getToken, setToken } from './api'
import AuthModal from './components/AuthModal'
import ChatPanel from './components/ChatPanel'
import SideNav from './components/SideNav'
import SourcesPanel from './components/SourcesPanel'
import StudioPanel from './components/StudioPanel'
import TopBar from './components/TopBar'

export default function App() {
  const [user, setUser] = useState(null)
  const [checkingAuth, setCheckingAuth] = useState(true)
  const [status, setStatus] = useState(null)
  const [dark, setDark] = useState(false) // Light mint emerald theme matches mockup
  const [notebooks, setNotebooks] = useState([])
  const [activeNotebook, setActiveNotebook] = useState(null)
  const [documents, setDocuments] = useState([])
  const [selectedDocIds, setSelectedDocIds] = useState([])
  const [messages, setMessages] = useState([])
  const [notesRefreshKey, setNotesRefreshKey] = useState(0)
  const [activeNav, setActiveNav] = useState('notebook')
  const [studioTab, setStudioTab] = useState('data')
  const [searchQuery, setSearchQuery] = useState('')

  useEffect(() => {
    document.documentElement.classList.toggle('dark', dark)
  }, [dark])

  async function loadStatus() {
    try {
      const s = await api.get('/api/system/status')
      setStatus(s)
    } catch {
      // Backend might be starting up
    }
  }

  async function refreshNotebooks(selectId = null) {
    const list = await api.get('/api/notebooks')
    setNotebooks(list)
    if (selectId) {
      const found = list.find((n) => n.id === selectId)
      if (found) setActiveNotebook(found)
    } else if (!activeNotebook && list.length) {
      setActiveNotebook(list[0])
    } else if (activeNotebook) {
      const updated = list.find((n) => n.id === activeNotebook.id)
      setActiveNotebook(updated || list[0] || null)
    }
  }

  async function refreshDocuments(nbId = activeNotebook?.id) {
    if (!nbId) {
      setDocuments([])
      return
    }
    const docs = await api.get(`/api/documents?notebook_id=${nbId}`)
    setDocuments(docs)
  }

  async function loadChatHistory(nbId = activeNotebook?.id) {
    if (!nbId) {
      setMessages([])
      return
    }
    const hist = await api.get(`/api/chat/history?notebook_id=${nbId}`)
    setMessages(hist)
  }

  useEffect(() => {
    loadStatus()
    const token = getToken()
    if (!token) {
      setCheckingAuth(false)
      return
    }
    api
      .get('/api/auth/me')
      .then((u) => setUser(u))
      .catch(() => setToken(''))
      .finally(() => setCheckingAuth(false))
  }, [])

  useEffect(() => {
    if (user) refreshNotebooks()
  }, [user?.id])

  useEffect(() => {
    setSelectedDocIds([])
    if (activeNotebook) {
      refreshDocuments(activeNotebook.id)
      loadChatHistory(activeNotebook.id)
    }
  }, [activeNotebook?.id])

  async function handleChangeMode(mode) {
    const s = await api.post('/api/system/mode', { mode })
    setStatus(s)
  }

  async function handleToggleConsent() {
    const res = await api.patch('/api/auth/consent', {
      allow_external_ai: !user.allow_external_ai,
    })
    setUser((u) => ({ ...u, allow_external_ai: res.allow_external_ai }))
  }

  function handleLogout() {
    setToken('')
    setUser(null)
    setNotebooks([])
    setActiveNotebook(null)
    setDocuments([])
    setMessages([])
  }

  function toggleDoc(id) {
    setSelectedDocIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]
    )
  }

  function handleSelectNav(navId, nextStudioTab) {
    setActiveNav(navId)
    if (nextStudioTab) setStudioTab(nextStudioTab)
  }

  if (checkingAuth) {
    return (
      <div className="min-h-screen flex items-center justify-center sidebar-glow text-emerald-100 text-sm">
        Loading StudyMind AI...
      </div>
    )
  }

  if (!user) {
    return <AuthModal onAuthenticated={(u) => setUser(u)} />
  }

  return (
    <div className="h-screen flex flex-col overflow-hidden bg-[#eef6f1] dark:bg-slate-950 text-slate-900 dark:text-slate-100">
      <TopBar
        user={user}
        status={status}
        dark={dark}
        searchQuery={searchQuery}
        onSearchChange={setSearchQuery}
        onToggleDark={() => setDark((d) => !d)}
        onChangeMode={handleChangeMode}
        onToggleConsent={handleToggleConsent}
        onLogout={handleLogout}
      />

      <div className="flex-1 min-h-0 flex overflow-hidden">
        <SideNav
          activeNav={activeNav}
          onSelectNav={handleSelectNav}
          notebooks={notebooks}
          activeNotebook={activeNotebook}
          onSelectNotebook={setActiveNotebook}
          onRefreshNotebooks={refreshNotebooks}
        />

        <main className="flex-1 min-h-0 min-w-0 p-2.5 grid grid-cols-1 lg:grid-cols-[275px_1fr_365px] gap-2.5 overflow-hidden">
          <SourcesPanel
            activeNotebook={activeNotebook}
            documents={documents}
            selectedDocIds={selectedDocIds}
            searchQuery={searchQuery}
            onToggleDoc={toggleDoc}
            onRefreshNotebooks={refreshNotebooks}
            onRefreshDocuments={() => refreshDocuments()}
          />

          <ChatPanel
            activeNotebook={activeNotebook}
            documents={documents}
            messages={messages}
            selectedDocIds={selectedDocIds}
            allowExternalAi={Boolean(user.allow_external_ai)}
            onMessagesChange={setMessages}
            onNoteSaved={() => setNotesRefreshKey((k) => k + 1)}
          />

          <StudioPanel
            activeNotebook={activeNotebook}
            allowExternalAi={Boolean(user.allow_external_ai)}
            notesRefreshKey={notesRefreshKey}
            forcedTab={studioTab}
            onTabChange={(t) => setStudioTab(t)}
          />
        </main>
      </div>
    </div>
  )
}
