
import { useState } from 'react'

type ChatInputProps = {
  onSend: (message: string) => void
  isLoading: boolean
}

function ChatInput({ onSend, isLoading }: ChatInputProps) {
  const [message, setMessage] = useState('')

  const handleSend = () => {
    const trimmedMessage = message.trim()

    if (!trimmedMessage || isLoading) return

    onSend(trimmedMessage)
    setMessage('')
  }

  return (
    <div className="input-area">
      <div className="message-box">
        <input
          type="text"
          placeholder="Message AURA..."
          value={message}
          onChange={(event) => setMessage(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === 'Enter') {
              handleSend()
            }
          }}
          disabled={isLoading}
        />

        <button
          className="send-button"
          onClick={handleSend}
          disabled={isLoading || !message.trim()}
        >
          ↑
        </button>
      </div>

      <p className="input-footer">
        AURA can make mistakes. Verify important information.
      </p>
    </div>
  )
}

export default ChatInput
