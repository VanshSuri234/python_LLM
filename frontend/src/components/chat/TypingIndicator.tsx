import React from 'react'

export const TypingIndicator: React.FC = () => (
  <div className="flex items-center gap-2 text-xs text-slate-400 mt-2">
    <span>Assistant typing</span>
    <div className="flex gap-1">
      {[0,1,2].map(i=> <div key={i} className="w-2 h-2 bg-slate-500 rounded-full animate-bounce" style={{ animationDelay: `${i*0.15}s`}} />)}
    </div>
  </div>
)
