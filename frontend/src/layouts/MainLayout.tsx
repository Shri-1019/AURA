
import type { ReactNode } from 'react'
import Sidebar from '../components/Sidebar'
import Header from '../components/Header'

type MainLayoutProps = {
  children: ReactNode
  activePage: string
  pageTitle: string
  onNavigate: (page: string) => void
  onNewChat: () => void
}

function MainLayout({
  children,
  activePage,
  pageTitle,
  onNavigate,
  onNewChat,
}: MainLayoutProps) {
  return (
    <div className="app-container">

      <Sidebar
        activePage={activePage}
        onNavigate={onNavigate}
        onNewChat={onNewChat}
      />

      <div className="main-content">
        <Header title={pageTitle} />

        {children}
      </div>

    </div>
  )
}

export default MainLayout
