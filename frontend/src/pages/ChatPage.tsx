
import MessageBubble from '../components/MessageBubble'
import ChatInput from '../components/ChatInput'
import LoadingIndicator from '../components/LoadingIndicator'
import type { ChatMessage } from '../types/chat'

type ChatPageProps = {
  messages: ChatMessage[]
  isLoading: boolean
  error: string | null
  onSendMessage: (message: string) => void
}

function ChatPage({
  messages,
  isLoading,
  error,
  onSendMessage,
}: ChatPageProps) {
  return (
    <main className="chat-area">

      {messages.length === 0 ? (
        <section className="welcome-area">
          <div className="aura-symbol">✦</div>

          <h1>Hello, Abishek.</h1>

          <h2>How can I help you today?</h2>

          <p>
            Your intelligent companion for thinking,
            creating, learning and getting things done.
          </p>

          <div className="suggestion-cards">
            <div className="suggestion-card">
              <span>✧</span>
              <strong>Learn something</strong>
              <small>Explore a new topic or concept</small>
            </div>

            <div className="suggestion-card">
              <span>⌘</span>
              <strong>Write something</strong>
              <small>Create, improve and organise ideas</small>
            </div>

            <div className="suggestion-card">
              <span>⌕</span>
              <strong>Research something</strong>
              <small>Find answers and explore information</small>
            </div>
          </div>
        </section>
      ) : (
        <div className="conversation-messages">
          {messages.map((chatMessage) => (
            <MessageBubble
              key={chatMessage.id}
              message={chatMessage.message}
              role={chatMessage.role}
            />
          ))}

          {isLoading && <LoadingIndicator />}
        </div>
      )}

      {error && (
        <p className="chat-error">{error}</p>
      )}

      <ChatInput
        onSend={onSendMessage}
        isLoading={isLoading}
      />

    </main>
  )
}

export default ChatPage
