export type ChatMessage = {
  id: number
  message: string
  role: 'user' | 'assistant'
}

export type Conversation = {
  id: number
  title: string
  messages: ChatMessage[]
  createdAt: string
}