import { useCallback, useEffect, useMemo, useState } from 'react'
import { getSources, getWorkflowGraph } from '../services/api'

function formatTitle(title = '') {
  return title.length > 38 ? `${title.slice(0, 38)}...` : title
}

function nodeActiveClass(id, traceNodes, workflowResult) {
  const ran = traceNodes
  const ok = workflowResult && !workflowResult.error
  if (id === 'START') return 'lg-active'
  if (id === 'router') return ran.size > 0 ? 'lg-active' : ''
  if (id === 'analyze_video') return ran.has('analyze_video') ? 'lg-active' : ''
  if (id === 'search_research') return ran.has('search_research') ? 'lg-active' : ''
  if (id === 'create_report') return ran.has('create_report') ? 'lg-active' : ''
  if (id === 'create_podcast') return ran.has('create_podcast') ? 'lg-active' : ''
  if (id === 'END') return ok && ran.has('create_podcast') ? 'lg-active' : ''
  return ''
}

export default function KnowledgeGraph({ activities = [], onClearLog, workflowResult = null }) {
  const [sources, setSources] = useState([])
  const [totalChunks, setTotalChunks] = useState(0)
  const [wfMeta, setWfMeta] = useState(null)

  const trace = workflowResult?.workflow_trace || []
  const traceNodes = useMemo(() => new Set(trace.map((t) => t.node)), [trace])

  const load = useCallback(() => {
    getSources()
      .then((r) => {
        setSources(r.sources || [])
        setTotalChunks(r.total_chunks || 0)
      })
      .catch(() => {
        setSources([])
        setTotalChunks(0)
      })
  }, [])

  useEffect(() => {
    load()
  }, [load])

  useEffect(() => {
    getWorkflowGraph()
      .then(setWfMeta)
      .catch(() => setWfMeta(null))
  }, [])

  const graphStyle = useMemo(() => {
    const count = Math.max(sources.length, 1)
    const step = 360 / count
    return {
      '--source-count': count,
      '--angle-step': `${step}deg`,
    }
  }, [sources.length])

  return (
    <div className="panel graph-and-logs-panel">
      <section className="lg-workflow-section">
        <div className="graph-header">
          <h3>LangGraph control flow</h3>
        </div>
        {wfMeta?.description && (
          <p className="lg-workflow-desc">{wfMeta.description}</p>
        )}
        <div className="lg-workflow-diagram">
          <div className={`lg-node lg-start ${nodeActiveClass('START', traceNodes, workflowResult)}`}>START</div>
          <div className="lg-edge lg-edge-down" aria-hidden />
          <div className={`lg-node lg-router ${nodeActiveClass('router', traceNodes, workflowResult)}`}>
            <strong>Router</strong>
            <span>route_input()</span>
          </div>
          <div className="lg-branch-labels">
            <span>YouTube</span>
            <span>Web / topic</span>
          </div>
          <div className="lg-branch-row">
            <div className={`lg-node lg-branch ${nodeActiveClass('analyze_video', traceNodes, workflowResult)}`}>
              <strong>analyze_video</strong>
              <span>Transcript + summary</span>
            </div>
            <div className={`lg-node lg-branch ${nodeActiveClass('search_research', traceNodes, workflowResult)}`}>
              <strong>search_research</strong>
              <span>Fetch + search</span>
            </div>
          </div>
          <div className="lg-edge lg-edge-down" aria-hidden />
          <div className={`lg-node lg-merge ${nodeActiveClass('create_report', traceNodes, workflowResult)}`}>
            <strong>create_report</strong>
            <span>Markdown report</span>
          </div>
          <div className="lg-edge lg-edge-down" aria-hidden />
          <div className={`lg-node lg-merge ${nodeActiveClass('create_podcast', traceNodes, workflowResult)}`}>
            <strong>create_podcast</strong>
            <span>Script + TTS</span>
          </div>
          <div className="lg-edge lg-edge-down" aria-hidden />
          <div className={`lg-node lg-end ${nodeActiveClass('END', traceNodes, workflowResult)}`}>END</div>
        </div>
        {workflowResult?.input_type && (
          <p className="lg-last-run-meta">
            Last workflow run: input type <code>{workflowResult.input_type}</code>
            {workflowResult.error && (
              <span className="lg-run-error"> — error: {workflowResult.error}</span>
            )}
          </p>
        )}
      </section>

      <section className="lg-trace-section">
        <h3>Execution trace (last workflow run)</h3>
        <p className="graph-hint">Node order and short state deltas from LangGraph <code>stream(updates)</code>.</p>
        {!trace.length ? (
          <p className="placeholder">Run a workflow from the Workflow tab; steps will appear here.</p>
        ) : (
          <ol className="lg-trace-list">
            {trace.map((step, i) => (
              <li key={`${step.node}-${i}`}>
                <code className="lg-trace-node">{step.node}</code>
                {step.detail && <span className="lg-trace-detail">{step.detail}</span>}
              </li>
            ))}
          </ol>
        )}
      </section>

      <section className="graph-section">
        <div className="graph-header">
          <h3>Knowledge graph (RAG)</h3>
          <button type="button" className="graph-refresh" onClick={load}>Refresh</button>
        </div>
        <p className="graph-hint">Ingested sources in your vector store. Center = knowledge base; outer nodes = sources.</p>
        <div className="graph-canvas" style={graphStyle}>
          <div className="graph-center-node">
            <strong>Knowledge base</strong>
            <span>{totalChunks} chunks</span>
          </div>
          {sources.map((s, i) => (
            <div
              key={`${s.id || s.title}-${i}`}
              className="graph-source-wrapper"
              style={{ '--i': i }}
            >
              <div className="graph-source-node">
                <strong>{formatTitle(s.title || 'Untitled source')}</strong>
                <span>{s.type} - {s.chunk_count || 0} chunks</span>
              </div>
            </div>
          ))}
        </div>
      </section>

      <section className="logs-section">
        <div className="logs-header">
          <h3>Activity log</h3>
          {activities.length > 0 && (
            <button type="button" className="logs-clear" onClick={onClearLog}>Clear</button>
          )}
        </div>
        <div className="logs-list">
          {activities.length === 0 ? (
            <p className="placeholder">Activity will appear here (ingest, workflow, chat).</p>
          ) : (
            [...activities].reverse().map((a) => (
              <div key={a.id} className={`log-entry log-${a.type}`}>
                <span className="log-time">{new Date(a.time).toLocaleTimeString()}</span>
                <span className="log-type">{a.type}</span>
                <span className="log-msg">{a.message}</span>
              </div>
            ))
          )}
        </div>
      </section>
    </div>
  )
}
