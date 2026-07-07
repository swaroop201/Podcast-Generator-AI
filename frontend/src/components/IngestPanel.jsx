import { useState, useEffect } from 'react'
import { ingest, getSources } from '../services/api'

export default function IngestPanel({ onActivity }) {
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [sources, setSources] = useState([])
  const [totalChunks, setTotalChunks] = useState(0)

  const loadSources = () => {
    getSources()
      .then((r) => {
        setSources(r.sources || [])
        setTotalChunks(r.total_chunks || 0)
      })
      .catch(() => { setSources([]); setTotalChunks(0) })
  }

  useEffect(() => { loadSources() }, [])

  const runIngest = async () => {
    const text = input.trim()
    if (!text || loading) return
    setLoading(true)
    setError(null)
    try {
      const res = await ingest(text)
      if (res.ok) {
        setInput('')
        loadSources()
        if (onActivity) onActivity('ingest', `Ingested: ${res.title || text.slice(0, 40)} (${res.chunks_added} chunks)`)
      } else {
        setError(res.error || 'Ingest failed')
      }
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="panel ingest-panel">
      <p className="ingest-desc">
        Add YouTube URLs, web URLs, or topics to the knowledge base. Chat will use this content (RAG).
      </p>
      <div className="workflow-input">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="YouTube URL, web URL, or topic (e.g. LangGraph docs)"
          disabled={loading}
        />
        <button onClick={runIngest} disabled={loading}>
          {loading ? 'Ingesting…' : 'Add to knowledge base'}
        </button>
      </div>
      {error && <p className="error">{error}</p>}
      <section className="section sources-list">
        <h3>Knowledge base ({totalChunks} chunks)</h3>
        {sources.length === 0 ? (
          <p className="placeholder">No sources yet. Ingest a URL or topic above.</p>
        ) : (
          <ul>
            {sources.map((s, i) => (
              <li key={i}>
                <strong>{s.title}</strong>
                {s.url && (
                  <a href={s.url} target="_blank" rel="noopener noreferrer"> Open</a>
                )}
                <span className="source-type"> ({s.type})</span>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  )
}
