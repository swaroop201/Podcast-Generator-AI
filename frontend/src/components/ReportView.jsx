export default function ReportView({ result }) {
  const {
    input_type,
    workflow_mode,
    workflow_run_id,
    report_markdown,
    report_path,
    podcast_script,
    podcast_script_path,
    podcast_audio_path,
    rag_indexed,
    sources,
    error,
  } = result

  // Use backend origin for audio so Play works (avoids proxy/cors issues)
  const backendOrigin = import.meta.env.VITE_API_URL || ''
  const fileUrl = (path) =>
    path ? (backendOrigin ? `${backendOrigin.replace(/\/$/, '')}${path}` : path) : null
  const audioUrl = podcast_audio_path
    ? (backendOrigin ? `${backendOrigin.replace(/\/$/, '')}${podcast_audio_path}` : podcast_audio_path)
    : null
  const reportUrl = fileUrl(report_path)
  const scriptUrl = fileUrl(podcast_script_path)

  return (
    <div className="report-view">
      <p className="meta">
        Detected: <strong>{input_type}</strong>
        {workflow_mode ? <> | Mode: <strong>{workflow_mode}</strong></> : null}
        {workflow_run_id ? <> | Run ID: <code>{workflow_run_id}</code></> : null}
      </p>
      {error && <p className="error">{error}</p>}
      {!error && rag_indexed && Object.keys(rag_indexed).length > 0 && (
        <p className="meta">
          Indexed to RAG:
          {' '}
          {Object.entries(rag_indexed)
            .filter(([, count]) => count > 0)
            .map(([k, count]) => `${k}=${count}`)
            .join(', ') || 'none'}
        </p>
      )}

      {sources?.length > 0 && (
        <section className="section sources">
          <h3>Sources</h3>
          <ul>
            {sources.map((s, i) => (
              <li key={i}>
                <a href={s.url} target="_blank" rel="noopener noreferrer">
                  {s.title || s.url}
                </a>
              </li>
            ))}
          </ul>
        </section>
      )}

      {report_markdown && (
        <section className="section report">
          <h3>Report</h3>
          {reportUrl && <p className="meta"><a href={reportUrl} target="_blank" rel="noreferrer">Open saved report file</a></p>}
          <div
            className="markdown"
            dangerouslySetInnerHTML={{
              __html: simpleMarkdown(report_markdown),
            }}
          />
        </section>
      )}

      {podcast_script && (
        <section className="section podcast">
          <h3>Podcast Script</h3>
          {scriptUrl && <p className="meta"><a href={scriptUrl} target="_blank" rel="noreferrer">Open saved script file</a></p>}
          <pre className="podcast-script">{podcast_script}</pre>
          <div className="audio-section">
            <h4>Play podcast</h4>
            {audioUrl ? (
              <audio controls src={audioUrl} className="podcast-audio">
                Your browser does not support the audio element.
              </audio>
            ) : (
              <p className="audio-unavailable">Podcast audio could not be generated (TTS failed or not configured).</p>
            )}
          </div>
        </section>
      )}

      {!report_markdown && !podcast_script && !error && (
        <p className="placeholder">No report or script generated.</p>
      )}
    </div>
  )
}

function simpleMarkdown(text) {
  return text
    .replace(/^## (.*$)/gim, '<h3>$1</h3>')
    .replace(/^# (.*$)/gim, '<h2>$1</h2>')
    .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
    .replace(/\n/g, '<br/>')
}
