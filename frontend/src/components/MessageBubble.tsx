import './MessageBubble.css'

type MessageBubbleProps = {
  message: string
  role: 'user' | 'assistant'
}

function MessageBubble({ message, role }: MessageBubbleProps) {
  return (
    <div className={`message-bubble ${role}`}>
      {message}
    </div>
  )
}

export default MessageBubble