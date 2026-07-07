import { useState, useRef, useEffect } from 'react'
import { chat, chatHistory } from '../services/api'

const SESSION_KEY = 'rag_chat_session_id'

export default function ChatPanel({ onActivity }) {
  const [sessionId, setSessionId] = useState(() => localStorage.getItem(SESSION_KEY))
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [historyLoaded, setHistoryLoaded] = useState(false)
  const bottomRef = useRef(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  useEffect(() => {
    if (sessionId && !historyLoaded) {
      chatHistory(sessionId)
        .then((r) => {
          if (r.messages && r.messages.length) setMessages(r.messages)
          setHistoryLoaded(true)
        })
        .catch(() => setHistoryLoaded(true))
    } else {
      setHistoryLoaded(true)
    }
  }, [sessionId])

  const sendMessage = async () => {
    const text = input.trim()
    if (!text || loading) return

    const userMsg = { role: 'user', content: text }
    const newMessages = [...messages, userMsg]
    setMessages(newMessages)
    setInput('')
    setLoading(true)
    setError(null)

    try {
      const chatMessages = newMessages.map((m) => ({ role: m.role, content: m.content }))
      const res = await chat(chatMessages, sessionId || undefined)
      setMessages((m) => [...m, { role: 'assistant', content: res.content }])
      if (res.session_id) {
        setSessionId(res.session_id)
        localStorage.setItem(SESSION_KEY, res.session_id)
      }
      if (onActivity) onActivity('chat', `You: ${text.slice(0, 40)}${text.length > 40 ? '…' : ''}`)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="panel chat-panel">
      <div className="messages">
        {messages.length === 0 && (
          <p className="placeholder">
            Ask anything. Uses Groq + RAG over your ingested sources (if any). Start by adding URLs/topics in the Knowledge tab.
          </p>
        )}
        {messages.map((m, i) => (
          <div key={i} className={`message ${m.role}`}>
            <strong>{m.role === 'user' ? 'You' : 'Assistant'}</strong>
            <p>{m.content}</p>
          </div>
        ))}
        {loading && <div className="message assistant"><p>…</p></div>}
        <div ref={bottomRef} />
      </div>
      {error && <p className="error">{error}</p>}
      <div className="input-row">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && sendMessage()}
          placeholder="Type a message..."
          disabled={loading}
        />
        <button onClick={sendMessage} disabled={loading}>
          Send
        </button>
      </div>
    </div>
  )
}
