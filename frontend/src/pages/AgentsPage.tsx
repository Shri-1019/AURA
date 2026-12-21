
import { useState } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'

const API_BASE_URL = 'http://127.0.0.1:8000'

const agents = [
  {
    id: 'research',
    name: 'Research Agent',
    description: 'Research topics and gather useful information.',
    icon: '🔎',
  },
  {
    id: 'document',
    name: 'Document Agent',
    description: 'Understand and analyse your uploaded documents.',
    icon: '📄',
  },
  {
    id: 'task',
    name: 'Task Assistant',
    description: 'Help organise tasks and improve productivity.',
    icon: '⚡',
  },
]

function AgentsPage() {
  const [selectedAgent, setSelectedAgent] = useState('')
  const [message, setMessage] = useState('')
  const [action, setAction] = useState('create_plan')
  const [tasks, setTasks] = useState('')
  const [response, setResponse] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const currentAgent = agents.find(
    (agent) => agent.id === selectedAgent
  )

  // Remove unnecessary escaping from Markdown responses.
  const formattedResponse = response.replace(/\\(?=[#*|`>])/g, '')

  const runAgent = async () => {
    if (!selectedAgent || !message.trim()) {
      setError('Please select an agent and enter your request.')
      return
    }

    if (
      selectedAgent === 'task' &&
      action === 'prioritise' &&
      !tasks.trim()
    ) {
      setError('Please enter the tasks you want to prioritise.')
      return
    }

    setLoading(true)
    setError('')
    setResponse('')

    try {
      const requestBody: {
        message: string
        action: string
        tasks?: string[]
      } = {
        message: message.trim(),
        action: selectedAgent === 'document' ? 'question' : action,
      }

      if (selectedAgent === 'task' && action === 'prioritise') {
        requestBody.tasks = tasks
          .split('\n')
          .map((task) => task.trim())
          .filter(Boolean)
      }

      const result = await fetch(
        `${API_BASE_URL}/api/agents/${selectedAgent}/run`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify(requestBody),
        }
      )

      const data = await result.json()

      if (!result.ok) {
        throw new Error(
          data.detail || data.message || 'The agent request failed.'
        )
      }

      setResponse(
        data.response || 'The agent returned an empty response.'
      )
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Unable to connect to the AURA backend.'
      )
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="page-container">
      <div className="page-heading">
        <h1>AI Agents</h1>
        <p>Choose a specialised assistant for your tasks.</p>
      </div>

      <div className="agents-grid">
        {agents.map((agent) => (
          <div
            className="agent-card"
            key={agent.id}
            style={{
              border:
                selectedAgent === agent.id
                  ? '2px solid var(--primary-color, #6366f1)'
                  : undefined,
            }}
          >
            <span className="agent-icon">{agent.icon}</span>

            <h2>{agent.name}</h2>

            <p>{agent.description}</p>

            <button
              className="secondary-button"
              onClick={() => {
                setSelectedAgent(agent.id)
                setResponse('')
                setError('')
                setMessage('')
                setTasks('')
                setAction('create_plan')
              }}
            >
              {selectedAgent === agent.id ? 'Selected' : 'Use Agent'}
            </button>
          </div>
        ))}
      </div>

      {currentAgent && (
        <section style={{ marginTop: '30px' }}>
          <h2>
            {currentAgent.icon} {currentAgent.name}
          </h2>

          <p>Enter your request below.</p>

          {selectedAgent === 'task' && (
            <div style={{ marginBottom: '15px' }}>
              <label htmlFor="agent-action">
                <strong>Task action</strong>
              </label>

              <select
                id="agent-action"
                value={action}
                onChange={(e) => setAction(e.target.value)}
                style={{
                  display: 'block',
                  width: '100%',
                  padding: '10px',
                  marginTop: '8px',
                }}
              >
                <option value="create_plan">Create a Plan</option>
                <option value="break_down">Break Down a Task</option>
                <option value="prioritise">Prioritise Tasks</option>
              </select>
            </div>
          )}

          <textarea
            value={message}
            onChange={(e) => setMessage(e.target.value)}
            placeholder={
              selectedAgent === 'research'
                ? 'What topic would you like to research?'
                : selectedAgent === 'document'
                  ? 'Ask a question about your uploaded documents...'
                  : 'Describe what you want to organise or plan...'
            }
            rows={5}
            style={{
              width: '100%',
              padding: '12px',
              resize: 'vertical',
              boxSizing: 'border-box',
              marginTop: '10px',
            }}
          />

          {selectedAgent === 'task' && action === 'prioritise' && (
            <div style={{ marginTop: '15px' }}>
              <label htmlFor="agent-tasks">
                <strong>Tasks to prioritise (one per line)</strong>
              </label>

              <textarea
                id="agent-tasks"
                value={tasks}
                onChange={(e) => setTasks(e.target.value)}
                placeholder={'Complete assignment\nPrepare presentation\nStudy for exam'}
                rows={4}
                style={{
                  width: '100%',
                  padding: '12px',
                  marginTop: '8px',
                  boxSizing: 'border-box',
                }}
              />
            </div>
          )}

          <button
            className="secondary-button"
            onClick={runAgent}
            disabled={loading || !message.trim()}
            style={{ marginTop: '15px' }}
          >
            {loading ? 'Working...' : 'Run Agent'}
          </button>

          {error && (
            <div style={{ color: '#dc2626', marginTop: '15px' }}>
              {error}
            </div>
          )}

          {response && (
            <div
              style={{
                marginTop: '25px',
                padding: '20px',
                borderRadius: '10px',
                border: '1px solid var(--border-color, #ddd)',
                overflowWrap: 'anywhere',
                lineHeight: '1.7',
                textAlign: 'left',
              }}
            >
              <h3>Agent Response</h3>

              <ReactMarkdown
                remarkPlugins={[remarkGfm]}
                components={{
                  h1: ({ children }) => (
                    <h1 style={{ fontSize: '1.6rem', marginTop: '20px' }}>
                      {children}
                    </h1>
                  ),
                  h2: ({ children }) => (
                    <h2 style={{ fontSize: '1.3rem', marginTop: '18px' }}>
                      {children}
                    </h2>
                  ),
                  h3: ({ children }) => (
                    <h3 style={{ fontSize: '1.1rem', marginTop: '15px' }}>
                      {children}
                    </h3>
                  ),
                  p: ({ children }) => (
                    <p style={{ marginBottom: '12px' }}>
                      {children}
                    </p>
                  ),
                  table: ({ children }) => (
                    <div style={{ overflowX: 'auto', margin: '15px 0' }}>
                      <table
                        style={{
                          width: '100%',
                          borderCollapse: 'collapse',
                          textAlign: 'left',
                        }}
                      >
                        {children}
                      </table>
                    </div>
                  ),
                  th: ({ children }) => (
                    <th
                      style={{
                        padding: '10px',
                        borderBottom: '2px solid #777',
                      }}
                    >
                      {children}
                    </th>
                  ),
                  td: ({ children }) => (
                    <td
                      style={{
                        padding: '10px',
                        borderBottom: '1px solid #444',
                      }}
                    >
                      {children}
                    </td>
                  ),
                  code: ({ children }) => (
                    <code
                      style={{
                        background: '#292635',
                        padding: '3px 6px',
                        borderRadius: '4px',
                      }}
                    >
                      {children}
                    </code>
                  ),
                }}
              >
                {formattedResponse}
              </ReactMarkdown>
            </div>
          )}
        </section>
      )}
    </main>
  )
}

export default AgentsPage
