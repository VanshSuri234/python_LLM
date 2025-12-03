import axios from 'axios'

const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8000'

export const api = axios.create({ baseURL: API_BASE })

export async function uploadPDF(file: File) {
  const form = new FormData()
  form.append('file', file)
  const { data } = await api.post('/documents/upload', form, { headers: { 'Content-Type': 'multipart/form-data' } })
  return data
}

export async function listDocuments() {
  const { data } = await api.get('/documents/list')
  return data
}

export async function clearDocuments() {
  const { data } = await api.delete('/documents/clear')
  return data
}

export async function askQuestion(question: string, history: any[] = [], top_k = 6) {
  const { data } = await api.post('/chat/query', { question, history, top_k })
  return data
}
