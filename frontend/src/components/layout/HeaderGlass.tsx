import React from 'react'

export const HeaderGlass: React.FC = () => {
  return (
    <header className="glass rounded-xl px-6 py-3 flex items-center justify-between border border-white/10">
      <h1 className="text-xl font-semibold tracking-wide">PDF Chatbot RAG</h1>
      <div className="text-xs opacity-70">Secure · Contextual · Precise</div>
    </header>
  )
}
