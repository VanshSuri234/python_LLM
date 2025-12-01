import { useEffect, useRef, useState } from 'react'
import { askQuestion } from '../lib/api'

interface Message { id: string; role: 'user'|'assistant'; content: string; sources?: any[]; refused?: boolean }

export function useChat() {
  const [messages, setMessages] = useState<Message[]>([])
  const [loading, setLoading] = useState(false)
  const [typing, setTyping] = useState(false)
  const abortRef = useRef<AbortController | null>(null)

  const send = async (text: string) => {
    const id = crypto.randomUUID()
    const newMsg: Message = { id, role: 'user', content: text }
    setMessages(m => [...m, newMsg])
    
    // Prepare history (map to simple objects, exclude current new message as it is sent as 'question')
    const history = messages.map(m => ({ role: m.role, content: m.content }))

    setLoading(true); setTyping(true)
    try {
      const data = await askQuestion(text, history)
      setMessages(m => [...m, { id: crypto.randomUUID(), role: 'assistant', content: data.answer, sources: data.sources, refused: data.refused }])
    } catch (e: any) {
      setMessages(m => [...m, { id: crypto.randomUUID(), role: 'assistant', content: 'Error: '+ e.message }])
    } finally { setLoading(false); setTyping(false) }
  }

  return { messages, send, loading, typing }
}
