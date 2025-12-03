import React from 'react'
import ReactMarkdown from 'react-markdown'

export const MessageBubble: React.FC<{ role: 'user'|'assistant'; content: string; sources?: any[]; refused?: boolean; onSourceClick?: (s:any)=>void }> = ({ role, content, sources = [], refused, onSourceClick }) => {
  return (
    <div className={`flex flex-col ${role==='user'?'items-end':'items-start'} mb-4`}>
      <div className={`max-w-[80%] px-4 py-3 rounded-2xl shadow-sm border backdrop-blur-sm ${role==='user'?'bg-indigo-600 text-white':'glass border-white/10'}`}> 
        <div className="text-sm leading-relaxed prose prose-invert prose-sm max-w-none">
          <ReactMarkdown>{content}</ReactMarkdown>
        </div>
        {refused && <div className="mt-2 text-xs text-red-400">Refused: insufficient document context</div>}
        {sources.length>0 && (
          <div className="flex flex-wrap gap-2 mt-3">
            {sources.map(s => (
              <button key={s.chunk_id+ s.page_no+ s.filename} onClick={()=>onSourceClick && onSourceClick(s)} className="text-xs bg-slate-700/60 hover:bg-slate-700 px-2 py-1 rounded-md border border-slate-600">
                {s.filename} · p{s.page_no}
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
