
import { useState } from 'react'
import './App.css'

// Layout
import MainLayout from './layouts/MainLayout'

// Pages
import ChatPage from './pages/ChatPage'
import KnowledgeBasePage from './pages/KnowledgeBasePage'
import AgentsPage from './pages/AgentsPage'
import SettingsPage from './pages/SettingsPage'

// Custom hooks
import { useChat } from './hooks/useChat'

function App() {
  // Track which page is currently selected
  const [activePage, setActivePage] = useState('chat')

  // Get chat functionality
  const {
    messages,
    isLoading,
    error,
    sendMessage,
    clearMessages,
  } = useChat()

  // Define page titles
  const pageTitles: Record<string, string> = {
    chat: 'Conversations',
    knowledge: 'Knowledge Base',
    agents: 'AI Agents',
    settings: 'Settings',
  }

  // Handle New Chat button
  const handleNewChat = () => {
    clearMessages()
    setActivePage('chat')
  }

  // Decide which page to display
  const renderPage = () => {
    switch (activePage) {
      case 'chat':
        return (
          <ChatPage
            messages={messages}
            isLoading={isLoading}
            error={error}
            onSendMessage={sendMessage}
          />
        )

      case 'knowledge':
        return <KnowledgeBasePage />

      case 'agents':
        return <AgentsPage />

      case 'settings':
        return <SettingsPage />

      default:
        return <ChatPage
          messages={messages}
          isLoading={isLoading}
          error={error}
          onSendMessage={sendMessage}
        />
    }
  }

  return (
    <MainLayout
      activePage={activePage}
      pageTitle={pageTitles[activePage] || 'AURA'}
      onNavigate={setActivePage}
      onNewChat={handleNewChat}
    >
      {renderPage()}
    </MainLayout>
  )
}

export default App
