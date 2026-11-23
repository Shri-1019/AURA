
const agents = [
  {
    name: 'Research Agent',
    description: 'Research topics and gather useful information.',
    icon: '🔎',
  },
  {
    name: 'Document Agent',
    description: 'Understand and analyse your documents.',
    icon: '📄',
  },
  {
    name: 'Task Assistant',
    description: 'Help organise tasks and improve productivity.',
    icon: '⚡',
  },
]

function AgentsPage() {
  return (
    <main className="page-container">

      <div className="page-heading">
        <h1>AI Agents</h1>
        <p>Choose a specialised assistant for your tasks.</p>
      </div>

      <div className="agents-grid">
        {agents.map((agent) => (
          <div className="agent-card" key={agent.name}>
            <span className="agent-icon">{agent.icon}</span>

            <h2>{agent.name}</h2>

            <p>{agent.description}</p>

            <button className="secondary-button" disabled>
              Coming Soon
            </button>
          </div>
        ))}
      </div>

    </main>
  )
}

export default AgentsPage
