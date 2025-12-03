import React, { createContext, useContext, useEffect, useState } from 'react'
import { uploadPDF, listDocuments, clearDocuments } from '../lib/api'

interface DocsCtx {
  documents: any[]
  uploading: boolean
  upload: (file: File) => Promise<void>
  clear: () => Promise<void>
  refresh: () => Promise<void>
  lastStatus: string | null
}

const DocumentsContext = createContext<DocsCtx | null>(null)

export const DocumentsProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [documents, setDocuments] = useState<any[]>([])
  const [uploading, setUploading] = useState(false)
  const [lastStatus, setLastStatus] = useState<string | null>(null)

  const refresh = async () => {
    const data = await listDocuments()
    setDocuments(data)
  }

  useEffect(() => { refresh() }, [])

  const upload = async (file: File) => {
    setUploading(true)
    setLastStatus(null)
    try {
      const resp = await uploadPDF(file)
      setLastStatus(`Processing ${resp.filename}...`)
      
      // Poll for completion
      let attempts = 0
      const maxAttempts = 360 // 30 minutes timeout
      
      while (attempts < maxAttempts) {
        await new Promise(resolve => setTimeout(resolve, 5000)) // Poll every 5 seconds
        attempts++
        
        const docs = await listDocuments()
        setDocuments(docs)
        
        const found = docs.find((d: any) => d.filename === resp.filename)
        if (found) {
          setLastStatus(`Uploaded ${found.filename} (${found.pages}p / ${found.chunks} chunks)`)
          return
        }
      }
      
      setLastStatus(`Processing timeout for ${resp.filename}. It may appear later.`)
    } catch (e: any) {
      setLastStatus(`Upload failed: ${e.message || 'error'}`)
    } finally {
      setUploading(false)
    }
  }

  const clear = async () => {
    try {
      await clearDocuments()
      setLastStatus('All documents cleared')
      await refresh()
    } catch (e: any) {
      setLastStatus(`Clear failed: ${e.message}`)
    }
  }

  return (
    <DocumentsContext.Provider value={{ documents, uploading, upload, clear, refresh, lastStatus }}>
      {children}
    </DocumentsContext.Provider>
  )
}

export function useUpload() {
  const ctx = useContext(DocumentsContext)
  if (!ctx) throw new Error('useUpload must be used inside DocumentsProvider')
  return ctx
}
