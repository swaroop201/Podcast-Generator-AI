const API_BASE = import.meta.env.VITE_API_URL || '/api'

async function fetchApi(path, options = {}) {
  const url = path.startsWith('http') ? path : `${API_BASE}${path}`
  const res = await fetch(url, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...options.headers,
    },
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }))
    throw new Error(err.detail || res.statusText)
  }
  return res.json()
}

export async function healthCheck() {
  return fetchApi('/health')
}

export async function ttsStatus() {
  return fetchApi('/tts/status')
}

export async function chat(messages, sessionId = null) {
  const body = { messages }
  if (sessionId) body.session_id = sessionId
  return fetchApi('/chat', {
    method: 'POST',
    body: JSON.stringify(body),
  })
}

export async function chatHistory(sessionId) {
  if (!sessionId) return { messages: [] }
  return fetchApi(`/chat/history?session_id=${encodeURIComponent(sessionId)}`)
}

export async function ingest(input) {
  return fetchApi('/ingest', {
    method: 'POST',
    body: JSON.stringify({ input }),
  })
}

export async function getSources() {
  return fetchApi('/sources')
}

export async function getWorkflowGraph() {
  return fetchApi('/workflow/graph')
}

export async function runWorkflow(input, useReact = false) {
  return fetchApi('/workflow/run', {
    method: 'POST',
    body: JSON.stringify({ input, use_react: useReact }),
  })
}
