
import type { ReactNode } from 'react'
import type { Conversation } from '../services/api'
import Sidebar from '../components/Sidebar'
import Header from '../components/Header'

type MainLayoutProps = {
  children: ReactNode
  activePage: string
  pageTitle: string
  onNavigate: (page: string) => void
  onNewChat: () => void
  conversations: Conversation[]
  activeConversationId: string | null
  onSelectConversation: (id: string) => void
}

function MainLayout({
  children,
  activePage,
  pageTitle,
  onNavigate,
  onNewChat,
  conversations,
  activeConversationId,
  onSelectConversation,
}: MainLayoutProps) {
  return (
    <div className="app-container">
      <Sidebar
        activePage={activePage}
        onNavigate={onNavigate}
        onNewChat={onNewChat}
        conversations={conversations}
        activeConversationId={activeConversationId}
        onSelectConversation={onSelectConversation}
      />

      <div className="main-content">
        <Header title={pageTitle} />
        {children}
      </div>
    </div>
  )
}

export default MainLayout
