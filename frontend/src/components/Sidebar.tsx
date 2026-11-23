
type SidebarProps = {
  activePage: string
  onNavigate: (page: string) => void
  onNewChat: () => void
}

function Sidebar({
  activePage,
  onNavigate,
  onNewChat,
}: SidebarProps) {
  const navigationItems = [
    { id: 'chat', label: 'Conversations', icon: '💬' },
    { id: 'knowledge', label: 'Knowledge Base', icon: '📁' },
    { id: 'agents', label: 'AI Agents', icon: '🤖' },
    { id: 'settings', label: 'Settings', icon: '⚙️' },
  ]

  return (
    <aside className="sidebar">

      <div className="logo">
        <span className="logo-icon">✦</span>
        <h2>AURA</h2>
      </div>

      <button
        className="new-chat-button"
        onClick={onNewChat}
      >
        + New Chat
      </button>

      <div className="sidebar-section">
        <p className="sidebar-label">WORKSPACE</p>

        {navigationItems.map((item) => (
          <button
            key={item.id}
            className={`sidebar-item ${
              activePage === item.id ? 'active' : ''
            }`}
            onClick={() => onNavigate(item.id)}
          >
            <span>{item.icon}</span>
            {item.label}
          </button>
        ))}
      </div>

      <div className="sidebar-bottom">
        <div className="user-profile">
          <div className="avatar">A</div>

          <div>
            <strong>Abishek</strong>
            <small>Personal Workspace</small>
          </div>
        </div>
      </div>

    </aside>
  )
}

export default Sidebar
