import React, { useState } from 'react'
import { HeaderGlass } from '../components/layout/HeaderGlass'
import { AppLayout } from '../components/layout/AppLayout'
import { ChatHistorySidebar } from '../components/history/ChatHistorySidebar'
import { DocumentList } from '../components/documents/DocumentList'
import { UploadZone } from '../components/documents/UploadZone'
import { MessageBubble } from '../components/chat/MessageBubble'
import { TypingIndicator } from '../components/chat/TypingIndicator'
import { SnippetModal } from '../components/chat/SnippetModal'
import { useChat } from '../hooks/useChat'
import { DocumentsProvider, useUpload } from '../hooks/useUpload'
import { ToastStack, ToastMessage } from '../components/ui/Toast'

export const App: React.FC = () => {
  const { messages, send, typing } = useChat()
  const [input, setInput] = useState('')
  const [modalOpen, setModalOpen] = useState(false)
  const [activeSnippet, setActiveSnippet] = useState<any>(null)
  const [toasts, setToasts] = useState<ToastMessage[]>([])

  const pushToast = (text: string, type: ToastMessage['type'] = 'info') => setToasts(t => [...t, { id: crypto.randomUUID(), text, type }])
  const removeToast = (id: string) => setToasts(t => t.filter(m => m.id !== id))

  const submit = () => { if (!input.trim()) return; send(input.trim()); setInput('') }

  return (
    <DocumentsProvider>
      <div className="p-6 max-w-[1600px] mx-auto">
        <HeaderGlass />
        <AppLayout
          left={<ChatHistorySidebar messages={messages} />}
          center={
            <div className="flex flex-col h-full">
              <div className="flex-1 overflow-y-auto pr-2 scrollbar-thin">
                {messages.map(m => (
                  <MessageBubble key={m.id} role={m.role} content={m.content} sources={m.sources} refused={m.refused} onSourceClick={s=> { setActiveSnippet(s); setModalOpen(true) }} />
                ))}
                {typing && <TypingIndicator />}
              </div>
              <div className="mt-3 flex gap-2 items-center bg-slate-800/60 border border-slate-700 rounded-xl px-3 py-2">
                <input value={input} onChange={e=> setInput(e.target.value)} onKeyDown={e=> e.key==='Enter' && submit()} placeholder="Ask about your documents..." className="flex-1 bg-transparent focus:outline-none text-sm" />
                <button onClick={submit} className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-sm shadow">Send</button>
              </div>
            </div>
          }
          right={<RightPanel pushToast={pushToast} />}
        />
        <SnippetModal open={modalOpen} onClose={()=> setModalOpen(false)} snippet={activeSnippet} />
        <ToastStack messages={toasts} onDone={removeToast} />
      </div>
    </DocumentsProvider>
  )
}

const RightPanel: React.FC<{ pushToast: (text:string, type?:ToastMessage['type'])=>void }> = ({ pushToast }) => {
  const { lastStatus } = useUpload()
  // Show toast when lastStatus changes
  React.useEffect(()=> { if (lastStatus) pushToast(lastStatus, lastStatus.startsWith('Upload failed')?'error':'success') }, [lastStatus])
  return <div className="space-y-6"><UploadZone /><DocumentList /></div>
}
