import { useState } from 'react'
import ChatPanel from './components/ChatPanel'
import WorkflowPanel from './components/WorkflowPanel'
import IngestPanel from './components/IngestPanel'
import KnowledgeGraph from './components/KnowledgeGraph'
import './App.css'

export default function App() {
  const [activeTab, setActiveTab] = useState('workflow')
  const [workflowResult, setWorkflowResult] = useState(null)
  const [activities, setActivities] = useState([])

  const addActivity = (type, message) => {
    setActivities((a) => [...a, { id: Date.now(), time: new Date().toISOString(), type, message }])
  }
  const clearLog = () => setActivities([])

  return (
    <div className="app">
      <header className="header">
        <h1>Agentic AI Research Assistant</h1>
        <nav>
          <button
            className={activeTab === 'workflow' ? 'active' : ''}
            onClick={() => setActiveTab('workflow')}
          >
            Workflow
          </button>
          <button
            className={activeTab === 'knowledge' ? 'active' : ''}
            onClick={() => setActiveTab('knowledge')}
          >
            Knowledge
          </button>
          <button
            className={activeTab === 'chat' ? 'active' : ''}
            onClick={() => setActiveTab('chat')}
          >
            Chat (RAG)
          </button>
          <button
            className={activeTab === 'graph' ? 'active' : ''}
            onClick={() => setActiveTab('graph')}
          >
            Graph & logs
          </button>
        </nav>
      </header>
      <main>
        {activeTab === 'workflow' && (
          <WorkflowPanel
            workflowResult={workflowResult}
            onWorkflowResult={setWorkflowResult}
            onActivity={addActivity}
          />
        )}
        {activeTab === 'knowledge' && <IngestPanel onActivity={addActivity} />}
        {activeTab === 'chat' && <ChatPanel onActivity={addActivity} />}
        {activeTab === 'graph' && (
          <KnowledgeGraph
            activities={activities}
            onClearLog={clearLog}
            workflowResult={workflowResult}
          />
        )}
      </main>
    </div>
  )
}
