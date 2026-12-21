
import type { ChatMessage } from '../types/chat'

const API_BASE_URL = 'http://127.0.0.1:8000'

export type Conversation = {
  id: string
  user_id: string
  title: string
  created_at: string
  updated_at: string
}

export type ChatResponse = {
  success: boolean
  conversation_id: string
  agent: string | null
  agent_name: string | null
  aura_reply: string
}

export type Document = {
  document_id: number
  file_name: string
  created_at: string | null
  [key: string]: unknown
}

type DocumentsResponse = {
  success: boolean
  total_documents: number
  documents: Document[]
}

export const sendChatMessage = async (
  messages: ChatMessage[],
  conversationId: string | null = null
): Promise<ChatResponse> => {
  const response = await fetch(`${API_BASE_URL}/api/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      messages: messages.map(({ message, role }) => ({ message, role })),
      ...(conversationId ? { conversation_id: conversationId } : {}),
    }),
  })

  const data = await response.json()

  if (!response.ok) {
    throw new Error(data.detail || 'Failed to communicate with AURA')
  }

  return data
}

export const getConversations = async (): Promise<Conversation[]> => {
  const response = await fetch(`${API_BASE_URL}/api/conversations?limit=50`)

  if (!response.ok) {
    throw new Error('Failed to load conversations')
  }

  const data = await response.json()
  return data.conversations
}

export const getConversation = async (conversationId: string) => {
  const response = await fetch(
    `${API_BASE_URL}/api/conversations/${conversationId}`
  )

  if (!response.ok) {
    throw new Error('Failed to load conversation')
  }

  return response.json()
}

export const uploadDocument = async (file: File) => {
  const formData = new FormData()
  formData.append('file', file)

  const response = await fetch(`${API_BASE_URL}/api/documents/upload`, {
    method: 'POST',
    body: formData,
  })

  const data = await response.json()

  if (!response.ok) {
    throw new Error(data.detail || 'Document upload failed')
  }

  return data
}

export const getDocuments = async (): Promise<DocumentsResponse> => {
  const response = await fetch(`${API_BASE_URL}/api/documents`)

  const data = await response.json()

  if (!response.ok) {
    throw new Error(data.detail || 'Failed to retrieve documents')
  }

  return data
}
