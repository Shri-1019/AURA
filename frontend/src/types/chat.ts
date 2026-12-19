
export type ChatMessage = {
  id: number
  message: string
  role: 'user' | 'assistant'
}

export type Conversation = {
  id: string
  user_id: string
  title: string
  created_at: string
  updated_at: string
}
