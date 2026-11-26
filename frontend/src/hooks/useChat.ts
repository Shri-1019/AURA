
import { useState } from 'react'
import { sendChatMessage } from '../services/api'
import type { ChatMessage } from '../types/chat'

export const useChat = () => {
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const sendMessage = async (message: string) => {
    const trimmedMessage = message.trim()

    if (!trimmedMessage || isLoading) return

    const userMessage: ChatMessage = {
      id: Date.now(),
      message: trimmedMessage,
      role: 'user',
    }

    // Build the conversation history including the new user message
    const updatedMessages = [...messages, userMessage]

    setMessages(updatedMessages)
    setIsLoading(true)
    setError(null)

    try {
      // Send the complete conversation history to the backend
      const data = await sendChatMessage(updatedMessages)

      const auraMessage: ChatMessage = {
        id: Date.now() + 1,
        message: data.aura_reply,
        role: 'assistant',
      }

      setMessages((previous) => [...previous, auraMessage])
    } catch (err) {
      console.error('Chat error:', err)

      setError(
        err instanceof Error
          ? err.message
          : 'Unable to connect to AURA.'
      )
    } finally {
      setIsLoading(false)
    }
  }

  // Clear the current conversation
  const clearMessages = () => {
    setMessages([])
    setError(null)
  }

  return {
    messages,
    isLoading,
    error,
    sendMessage,
    clearMessages,
  }
}
