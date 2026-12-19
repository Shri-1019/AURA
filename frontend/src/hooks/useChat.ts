
import { useCallback, useEffect, useState } from 'react'
import {
  sendChatMessage,
  getConversations,
  getConversation,
  type Conversation,
} from '../services/api'
import type { ChatMessage } from '../types/chat'

export const useChat = () => {
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [conversationId, setConversationId] = useState<string | null>(null)
  const [conversations, setConversations] = useState<Conversation[]>([])
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const refreshConversations = useCallback(async () => {
    try {
      const data = await getConversations()
      setConversations(data)
    } catch (err) {
      console.error('Failed to load conversations:', err)
    }
  }, [])

  useEffect(() => {
    refreshConversations()
  }, [refreshConversations])

  const sendMessage = async (message: string) => {
    const trimmedMessage = message.trim()

    if (!trimmedMessage || isLoading) return

    const userMessage: ChatMessage = {
      id: Date.now(),
      message: trimmedMessage,
      role: 'user',
    }

    const updatedMessages = [...messages, userMessage]

    setMessages(updatedMessages)
    setIsLoading(true)
    setError(null)

    try {
      const data = await sendChatMessage(
        updatedMessages,
        conversationId
      )

      setConversationId(data.conversation_id)

      const auraMessage: ChatMessage = {
        id: Date.now() + 1,
        message: data.aura_reply,
        role: 'assistant',
      }

      setMessages((previous) => [...previous, auraMessage])

      await refreshConversations()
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

  const openConversation = async (id: string) => {
    if (isLoading) return

    setIsLoading(true)
    setError(null)

    try {
      const data = await getConversation(id)

      const restoredMessages: ChatMessage[] = data.messages.map(
        (item: {
          id: number
          role: 'user' | 'assistant'
          content: string
        }) => ({
          id: item.id,
          role: item.role,
          message: item.content,
        })
      )

      setMessages(restoredMessages)
      setConversationId(id)
    } catch (err) {
      console.error('Failed to open conversation:', err)

      setError(
        err instanceof Error
          ? err.message
          : 'Unable to load conversation.'
      )
    } finally {
      setIsLoading(false)
    }
  }

  const clearMessages = () => {
    setMessages([])
    setConversationId(null)
    setError(null)
  }

  return {
    messages,
    conversationId,
    conversations,
    isLoading,
    error,
    sendMessage,
    clearMessages,
    openConversation,
    refreshConversations,
  }
}
