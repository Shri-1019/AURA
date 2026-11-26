
import type { ChatMessage } from '../types/chat'

const API_BASE_URL = 'http://127.0.0.1:8000'

// Send conversation history to the AURA backend
export const sendChatMessage = async (messages: ChatMessage[]) => {
  const response = await fetch(`${API_BASE_URL}/api/chat`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ messages }),
  })

  if (!response.ok) {
    const errorDetails = await response.json()

    console.error('Backend error:', errorDetails)

    throw new Error(
      errorDetails.detail || 'Failed to communicate with AURA'
    )
  }

  return response.json()
}
