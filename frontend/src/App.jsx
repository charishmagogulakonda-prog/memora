import { useEffect, useState } from 'react'
import { apiRequest, API_BASE_URL } from './api/client'
import AuthPage from './pages/AuthPage'

function App() {
  const [authToken, setAuthToken] = useState(() => window.localStorage.getItem('memora.authToken') || '')
  const [authChecked, setAuthChecked] = useState(() => !window.localStorage.getItem('memora.authToken'))
  const [health, setHealth] = useState({ state: 'checking', message: 'Connecting to the API…' })
  const [customers, setCustomers] = useState([])
  const [selectedCustomerId, setSelectedCustomerId] = useState(null)
  const [conversations, setConversations] = useState([])
  const [selectedConversationId, setSelectedConversationId] = useState(null)
  const [messages, setMessages] = useState([])
  const [customerForm, setCustomerForm] = useState({ name: '', email: '' })
  const [messageDraft, setMessageDraft] = useState('')
  const [busy, setBusy] = useState(false)
  const [aiGenerating, setAiGenerating] = useState(false)
  const [error, setError] = useState('')

  const selectedCustomer = customers.find((customer) => customer.id === selectedCustomerId)
  const selectedConversation = conversations.find((conversation) => conversation.id === selectedConversationId)

  async function selectCustomer(customerId) {
    setConversations([])
    setSelectedConversationId(null)
    setMessages([])
    setError('')
    setSelectedCustomerId(customerId)
    window.localStorage.setItem('memora.selectedCustomerId', String(customerId))

    try {
      const items = await apiRequest(`/customers/${customerId}/conversations`)
      setConversations(items)
      const firstConversation = items[0] ?? null
      setSelectedConversationId(firstConversation?.id ?? null)
      if (firstConversation) {
        window.localStorage.setItem('memora.selectedConversationId', String(firstConversation.id))
        const history = await apiRequest(`/conversations/${firstConversation.id}/messages`)
        setMessages(history)
      } else {
        window.localStorage.removeItem('memora.selectedConversationId')
      }
    } catch (requestError) {
      setError(requestError.message)
    }
  }

  async function selectConversation(conversationId) {
    setMessages([])
    setSelectedConversationId(conversationId)
    window.localStorage.setItem('memora.selectedConversationId', String(conversationId))
    setError('')
    try {
      const history = await apiRequest(`/conversations/${conversationId}/messages`)
      setMessages(history)
    } catch (requestError) {
      setError(requestError.message)
    }
  }

  useEffect(() => {
    if (!authToken) {
      return undefined
    }

    const controller = new AbortController()

    async function checkApi() {
      try {
        const response = await fetch(`${API_BASE_URL}/api/v1/health`, {
          signal: controller.signal,
        })
        if (!response.ok) throw new Error(`API returned ${response.status}`)

        const result = await response.json()
        if (controller.signal.aborted) return
        setHealth({ state: 'online', message: `${result.service} is healthy` })
      } catch (error) {
        if (error.name === 'AbortError') return
        setHealth({ state: 'offline', message: error.message || 'Could not reach the API. Check that the backend is running.' })
        setAuthChecked(true)
        return
      }

      try {
        await apiRequest('/auth/me', { signal: controller.signal })
        if (controller.signal.aborted) return
        setAuthChecked(true)

        const customerList = await apiRequest('/customers', { signal: controller.signal })
        if (controller.signal.aborted) return
        setCustomers(customerList)

        // Restore the last selected customer, or choose the newest one on first visit.
        const savedCustomerId = Number(window.localStorage.getItem('memora.selectedCustomerId'))
        const customer = customerList.find((item) => item.id === savedCustomerId) ?? customerList[0]
        if (!customer) return

        setSelectedCustomerId(customer.id)
        const customerConversations = await apiRequest(`/customers/${customer.id}/conversations`, {
          signal: controller.signal,
        })
        if (controller.signal.aborted) return
        setConversations(customerConversations)

        const savedConversationId = Number(window.localStorage.getItem('memora.selectedConversationId'))
        const conversation = customerConversations.find((item) => item.id === savedConversationId)
          ?? customerConversations[0]
        if (!conversation) {
          setSelectedConversationId(null)
          setMessages([])
          window.localStorage.removeItem('memora.selectedConversationId')
          return
        }

        setSelectedConversationId(conversation.id)
        window.localStorage.setItem('memora.selectedCustomerId', String(customer.id))
        window.localStorage.setItem('memora.selectedConversationId', String(conversation.id))
        const history = await apiRequest(`/conversations/${conversation.id}/messages`, {
          signal: controller.signal,
        })
        if (!controller.signal.aborted) setMessages(history)
      } catch (error) {
        if (error.name === 'AbortError' || controller.signal.aborted) return
        if (error.status === 401) {
          window.localStorage.removeItem('memora.authToken')
          setAuthToken('')
          setAuthChecked(true)
        } else {
          setAuthChecked(true)
          setError(`Could not load your workspace: ${error.message}`)
        }
      }
    }

    checkApi()
    return () => controller.abort()
  }, [authToken])

  function handleAuthenticated(token) {
    window.localStorage.setItem('memora.authToken', token)
    setAuthToken(token)
  }

  async function signOut() {
    try {
      await apiRequest('/auth/logout', { method: 'POST' })
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      window.localStorage.removeItem('memora.authToken')
      setAuthToken('')
      setCustomers([])
      setConversations([])
      setMessages([])
      setSelectedCustomerId(null)
      setSelectedConversationId(null)
      setAuthChecked(true)
    }
  }

  async function registerCustomer(event) {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      const customer = await apiRequest('/customers', {
        method: 'POST',
        body: JSON.stringify(customerForm),
      })
      setCustomers((current) => [customer, ...current])
      setCustomerForm({ name: '', email: '' })
      await selectCustomer(customer.id)
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setBusy(false)
    }
  }

  async function startConversation() {
    if (!selectedCustomer) return
    setBusy(true)
    setError('')
    try {
      const conversation = await apiRequest('/conversations', {
        method: 'POST',
        body: JSON.stringify({ customer_id: selectedCustomer.id }),
      })
      setConversations((current) => [conversation, ...current])
      setMessages([])
      setSelectedConversationId(conversation.id)
      window.localStorage.setItem('memora.selectedConversationId', String(conversation.id))
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setBusy(false)
    }
  }

  async function sendMessage(event) {
    event.preventDefault()
    if (busy || !selectedConversation || !messageDraft.trim()) return
    setBusy(true)
    setAiGenerating(true)
    setError('')
    try {
      const turn = await apiRequest(`/conversations/${selectedConversation.id}/messages`, {
        method: 'POST',
        body: JSON.stringify({ sender: 'customer', content: messageDraft }),
      })
      setMessages((current) => [
        ...current,
        turn.customer_message,
        ...(turn.assistant_message ? [turn.assistant_message] : []),
      ])
      setMessageDraft('')
      if (turn.ai_error) setError(turn.ai_error)
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setAiGenerating(false)
      setBusy(false)
    }
  }

  if (!authChecked) {
    return <main className="grid min-h-screen place-items-center bg-[#f7f8fc] text-sm font-medium text-slate-500">Checking your session…</main>
  }

  if (!authToken) {
    return <AuthPage onAuthenticated={handleAuthenticated} />
  }

  return (
    <main className="min-h-screen bg-[#f7f8fc] px-4 py-6 text-slate-900 sm:px-8 sm:py-9">
      <div className="mx-auto max-w-6xl">
        <header className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="grid size-11 place-items-center rounded-2xl bg-indigo-600 text-lg font-bold text-white shadow-lg shadow-indigo-200">M</div>
            <div>
              <p className="text-lg font-bold tracking-tight">Memora</p>
              <p className="text-xs text-slate-500">Customer conversation workspace</p>
            </div>
          </div>
          <div className="flex items-center gap-2 rounded-full border border-slate-200 bg-white px-3 py-2 text-xs text-slate-600" aria-live="polite">
            <span className={`size-2 rounded-full ${health.state === 'online' ? 'bg-emerald-500' : health.state === 'offline' ? 'bg-rose-500' : 'bg-amber-500'}`} />
            API {health.state === 'online' ? 'connected' : health.state === 'offline' ? 'unavailable' : 'checking'}
          </div>
          <button type="button" onClick={signOut} className="rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-600 transition hover:border-indigo-200 hover:text-indigo-700">
            Sign out
          </button>
        </header>

        <section className="mt-9">
          <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.18em] text-indigo-600">Phase 3 · Groq AI</p>
              <h1 className="mt-2 text-3xl font-semibold tracking-tight sm:text-4xl">Customer support history</h1>
              <p className="mt-2 text-sm text-slate-600">Register a customer, chat with the AI support assistant, and keep every message in SQLite.</p>
            </div>
            <p className="rounded-xl bg-white px-3 py-2 text-xs text-slate-500 shadow-sm">{customers.length} {customers.length === 1 ? 'customer' : 'customers'}</p>
          </div>

          {error && <div role="alert" className="mb-4 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</div>}
          {health.state === 'offline' && <div role="alert" className="mb-4 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-800">Backend unavailable: {health.message}</div>}

          <div className="grid gap-5 lg:grid-cols-[310px_minmax(0,1fr)]">
            <aside className="space-y-5">
              <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                <h2 className="text-base font-semibold">Register customer</h2>
                <p className="mt-1 text-xs leading-5 text-slate-500">Customer email addresses must be unique.</p>
                <form className="mt-4 space-y-3" onSubmit={registerCustomer}>
                  <label className="block text-xs font-medium text-slate-600">
                    Name
                    <input required maxLength={120} value={customerForm.name} onChange={(event) => setCustomerForm({ ...customerForm, name: event.target.value })} className="mt-1.5 w-full rounded-xl border border-slate-200 px-3 py-2.5 text-sm outline-none transition focus:border-indigo-400 focus:ring-4 focus:ring-indigo-50" placeholder="Alex Morgan" />
                  </label>
                  <label className="block text-xs font-medium text-slate-600">
                    Email
                    <input required type="email" maxLength={254} value={customerForm.email} onChange={(event) => setCustomerForm({ ...customerForm, email: event.target.value })} className="mt-1.5 w-full rounded-xl border border-slate-200 px-3 py-2.5 text-sm outline-none transition focus:border-indigo-400 focus:ring-4 focus:ring-indigo-50" placeholder="alex@example.com" />
                  </label>
                  <button disabled={busy || health.state !== 'online'} className="w-full rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-50">
                    {busy ? 'Saving…' : 'Add customer'}
                  </button>
                </form>
              </section>

              <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                <div className="mb-3 flex items-center justify-between">
                  <h2 className="text-base font-semibold">Customers</h2>
                  <span className="text-xs text-slate-400">{customers.length}</span>
                </div>
                <div className="max-h-80 space-y-1 overflow-y-auto">
                  {customers.length === 0 ? (
                    <p className="rounded-xl bg-slate-50 px-3 py-4 text-sm text-slate-500">No customers yet. Add one above to get started.</p>
                  ) : customers.map((customer) => (
                    <button key={customer.id} onClick={() => selectCustomer(customer.id)} className={`w-full rounded-xl px-3 py-3 text-left transition ${selectedCustomerId === customer.id ? 'bg-indigo-50 ring-1 ring-indigo-100' : 'hover:bg-slate-50'}`}>
                      <span className="block truncate text-sm font-semibold text-slate-800">{customer.name}</span>
                      <span className="mt-0.5 block truncate text-xs text-slate-500">{customer.email}</span>
                    </button>
                  ))}
                </div>
              </section>
            </aside>

            <section className="flex min-h-[620px] flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 px-5 py-4 sm:px-6">
                <div className="min-w-0">
                  <p className="text-xs font-medium uppercase tracking-wide text-slate-400">Conversation</p>
                  <h2 className="mt-1 truncate text-base font-semibold">{selectedCustomer ? selectedCustomer.name : 'Select a customer'}</h2>
                  {selectedCustomer && <p className="truncate text-xs text-slate-500">{selectedCustomer.email}</p>}
                </div>
                <button onClick={startConversation} disabled={!selectedCustomer || busy || health.state !== 'online'} className="rounded-xl border border-indigo-200 bg-indigo-50 px-3.5 py-2 text-xs font-semibold text-indigo-700 transition hover:bg-indigo-100 disabled:cursor-not-allowed disabled:opacity-50">
                  + New conversation
                </button>
              </div>

              {selectedCustomer && conversations.length > 0 && (
                <div className="flex gap-2 overflow-x-auto border-b border-slate-100 px-5 py-3 sm:px-6">
                  {conversations.map((conversation, index) => (
                    <button key={conversation.id} onClick={() => selectConversation(conversation.id)} className={`shrink-0 rounded-lg px-3 py-2 text-xs font-medium ${selectedConversationId === conversation.id ? 'bg-slate-900 text-white' : 'bg-slate-100 text-slate-600 hover:bg-slate-200'}`}>
                      Conversation {conversations.length - index}
                    </button>
                  ))}
                </div>
              )}

              <div className="flex flex-1 flex-col gap-3 overflow-y-auto bg-slate-50/60 p-5 sm:p-6" aria-live="polite">
                {!selectedCustomer ? (
                  <div className="m-auto max-w-sm text-center">
                    <div className="mx-auto grid size-12 place-items-center rounded-2xl bg-indigo-50 text-xl text-indigo-600">✦</div>
                    <h3 className="mt-4 text-sm font-semibold">Choose a customer to begin</h3>
                    <p className="mt-1 text-sm leading-6 text-slate-500">Select someone from the list or register a new customer.</p>
                  </div>
                ) : !selectedConversation ? (
                  <div className="m-auto max-w-sm text-center">
                    <h3 className="text-sm font-semibold">No conversation selected</h3>
                    <p className="mt-1 text-sm leading-6 text-slate-500">Start a conversation to begin storing support messages.</p>
                  </div>
                ) : messages.length === 0 ? (
                  <div className="m-auto max-w-sm text-center">
                    <h3 className="text-sm font-semibold">Conversation is ready</h3>
                    <p className="mt-1 text-sm leading-6 text-slate-500">Messages you send here will be saved in SQLite, and Memora will respond using Groq AI.</p>
                  </div>
                ) : messages.map((message) => (
                  <article key={message.id} className={`max-w-[85%] rounded-2xl px-4 py-3 shadow-sm ${message.sender === 'customer' ? 'self-end rounded-br-md bg-indigo-600 text-white' : 'self-start rounded-bl-md border border-slate-200 bg-white text-slate-800'}`}>
                    <p className={`mb-1 text-[10px] font-semibold uppercase tracking-wide ${message.sender === 'customer' ? 'text-indigo-100' : 'text-slate-400'}`}>{message.sender}</p>
                    <p className="whitespace-pre-wrap break-words text-sm leading-6">{message.content}</p>
                    <time className={`mt-1 block text-right text-[10px] ${message.sender === 'customer' ? 'text-indigo-100' : 'text-slate-400'}`} dateTime={message.created_at}>{new Date(message.created_at).toLocaleString()}</time>
                  </article>
                ))}
                {aiGenerating && selectedConversation && (
                  <p className="self-start rounded-2xl rounded-bl-md border border-slate-200 bg-white px-4 py-3 text-sm text-slate-500 shadow-sm" role="status">
                    Memora is thinking…
                  </p>
                )}
              </div>

              <form onSubmit={sendMessage} className="flex gap-2 border-t border-slate-100 bg-white p-4 sm:p-5">
                <input value={messageDraft} onChange={(event) => setMessageDraft(event.target.value)} disabled={!selectedConversation || selectedConversation.status !== 'open' || busy} maxLength={10000} className="min-w-0 flex-1 rounded-xl border border-slate-200 px-4 py-3 text-sm outline-none transition focus:border-indigo-400 focus:ring-4 focus:ring-indigo-50 disabled:bg-slate-50" placeholder={selectedConversation ? 'Write a message…' : 'Start or select a conversation first'} />
                <button type="submit" disabled={!selectedConversation || !messageDraft.trim() || busy || health.state !== 'online'} className="rounded-xl bg-slate-900 px-4 py-3 text-sm font-semibold text-white transition hover:bg-slate-700 disabled:cursor-not-allowed disabled:opacity-40">{aiGenerating ? 'Thinking…' : 'Send'}</button>
              </form>
            </section>
          </div>
        </section>

        <footer className="mt-6 flex flex-wrap justify-between gap-2 border-t border-slate-200 pt-4 text-xs text-slate-500">
          <span>Phase 3 saves customer and AI messages to SQLite.</span>
          <span>API: {API_BASE_URL}</span>
        </footer>
      </div>
    </main>
  )
}

export default App
