import { useState, useEffect } from 'react'
import { runWorkflow, ttsStatus } from '../services/api'
import ReportView from './ReportView'

export default function WorkflowPanel({ workflowResult, onWorkflowResult, onActivity }) {
  const [input, setInput] = useState('')
  const [useReact, setUseReact] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [tts, setTts] = useState({ engine: 'none', available: false })

  useEffect(() => {
    ttsStatus()
      .then(setTts)
      .catch(() => setTts({ engine: 'none', available: false }))
  }, [])

  const run = async () => {
    const text = input.trim()
    if (!text || loading) return

    setLoading(true)
    setError(null)
    onWorkflowResult(null)

    try {
      const res = await runWorkflow(text, useReact)
      onWorkflowResult(res)
      if (onActivity) {
        const short = text.slice(0, 50) + (text.length > 50 ? '...' : '')
        const run = res.workflow_run_id ? ` [run ${res.workflow_run_id.slice(0, 8)}]` : ''
        const mode = res.workflow_mode === 'react' ? ' ReAct' : ' Standard'
        onActivity('workflow', `Workflow${mode}: ${short}${run}`)
      }
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="panel workflow-panel">
      <div className="workflow-input">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="YouTube URL, web URL, or topic (e.g. 'climate change 2024')"
          disabled={loading}
        />
        <button onClick={run} disabled={loading}>
          {loading ? 'Running…' : 'Run Workflow'}
        </button>
      </div>
      <label className="react-toggle">
        <input
          type="checkbox"
          checked={useReact}
          onChange={(e) => setUseReact(e.target.checked)}
          disabled={loading}
        />
        Use ReAct research mode (web/topic branch)
      </label>
      <p className="tts-status">
        Podcast audio: {tts.available ? (
          <strong className="tts-on">{tts.engine}</strong>
        ) : (
          <span className="tts-off">Off (enable TTS in backend for audio)</span>
        )}
      </p>
      {error && <p className="error">{error}</p>}
      {workflowResult && <ReportView result={workflowResult} />}
    </div>
  )
}
