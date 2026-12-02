import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'

import './MessageBubble.css'

type MessageBubbleProps = {
  message: string
  role: 'user' | 'assistant'
}

function MessageBubble({ message, role }: MessageBubbleProps) {
  return (
    <div className={`message-bubble ${role}`}>
      {role === 'assistant' ? (
        <ReactMarkdown remarkPlugins={[remarkGfm]}>
          {message}
        </ReactMarkdown>
      ) : (
        message
      )}
    </div>
  )
}

export default MessageBubble