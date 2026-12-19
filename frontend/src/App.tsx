
import { useState } from 'react'
import './App.css'
import MainLayout from './layouts/MainLayout'
import ChatPage from './pages/ChatPage'
import KnowledgeBasePage from './pages/KnowledgeBasePage'
import AgentsPage from './pages/AgentsPage'
import SettingsPage from './pages/SettingsPage'
import { useChat } from './hooks/useChat'

function App() {
  const [activePage, setActivePage] = useState('chat')

  const {
    messages,
    isLoading,
    error,
    sendMessage,
    clearMessages,
    conversations,
    conversationId,
    openConversation,
  } = useChat()

  const pageTitles: Record<string, string> = {
    chat: 'Conversations',
    knowledge: 'Knowledge Base',
    agents: 'AI Agents',
    settings: 'Settings',
  }

  const handleNewChat = () => {
    clearMessages()
    setActivePage('chat')
  }

  const handleSelectConversation = (id: string) => {
    void openConversation(id)
  }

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
        return (
          <ChatPage
            messages={messages}
            isLoading={isLoading}
            error={error}
            onSendMessage={sendMessage}
          />
        )
    }
  }

  return (
    <MainLayout
      activePage={activePage}
      pageTitle={pageTitles[activePage] || 'AURA'}
      onNavigate={setActivePage}
      onNewChat={handleNewChat}
      conversations={conversations}
      activeConversationId={conversationId}
      onSelectConversation={handleSelectConversation}
    >
      {renderPage()}
    </MainLayout>
  )
}

export default App
