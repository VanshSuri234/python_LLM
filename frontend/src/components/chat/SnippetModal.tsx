import React from 'react'

export const SnippetModal: React.FC<{ open: boolean; onClose: ()=>void; snippet?: any }> = ({ open, onClose, snippet }) => {
  if (!open || !snippet) return null
  return (
    <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50">
      <div className="bg-slate-800 w-[600px] max-h-[70vh] overflow-y-auto rounded-xl p-6 border border-slate-700 shadow-xl">
        <div className="flex justify-between items-center mb-4">
          <h2 className="font-semibold text-lg">{snippet.filename} · page {snippet.page_no} · chunk {snippet.chunk_id}</h2>
          <button onClick={onClose} className="text-sm px-3 py-1 rounded-md bg-slate-700 hover:bg-slate-600">Close</button>
        </div>
        <pre className="whitespace-pre-wrap text-sm leading-relaxed">{snippet.text_snippet}</pre>
      </div>
    </div>
  )
}
