import React, { useEffect, useState } from 'react'

export interface ToastMessage { id: string; text: string; type?: 'info'|'error'|'success' }

export const ToastStack: React.FC<{ messages: ToastMessage[]; onDone:(id:string)=>void }> = ({ messages, onDone }) => {
  return (
    <div className="fixed bottom-4 right-4 flex flex-col gap-2 z-50">
      {messages.map(m => <Toast key={m.id} msg={m} onDone={onDone} />)}
    </div>
  )
}

const Toast: React.FC<{ msg: ToastMessage; onDone:(id:string)=>void }> = ({ msg, onDone }) => {
  const [closing, setClosing] = useState(false)
  useEffect(()=> {
    const t = setTimeout(()=> { setClosing(true); setTimeout(()=> onDone(msg.id), 300) }, 3500)
    return ()=> clearTimeout(t)
  }, [msg.id, onDone])
  const color = msg.type==='error'?'bg-red-600': msg.type==='success'?'bg-emerald-600':'bg-slate-700'
  return (
    <div className={`${color} text-sm px-3 py-2 rounded-md shadow transition ${closing?'opacity-0 scale-95':''}`}>{msg.text}</div>
  )
}
