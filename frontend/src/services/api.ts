
const API_BASE_URL = 'http://127.0.0.1:8000'

// Send a message to the AURA backend
export const sendChatMessage = async (message: string) => {
  const response = await fetch(`${API_BASE_URL}/api/chat`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ message }),
  })

  if (!response.ok) {
    throw new Error('Failed to communicate with AURA')
  }

  return response.json()
}
