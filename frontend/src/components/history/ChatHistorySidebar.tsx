import React from 'react'

export const ChatHistorySidebar: React.FC<{ messages: any[]; onSelect?: (id:string)=>void }> = ({ messages }) => {
  const sessions = [{ id: 'current', title: 'Current Session', count: messages.length }]
  return (
    <div className="space-y-3">
      <h3 className="text-sm font-semibold">History</h3>
      <ul className="space-y-2 text-xs">
        {sessions.map(s=>(
          <li key={s.id} className="bg-slate-800/60 px-3 py-2 rounded-md border border-slate-700 flex justify-between">
            <span>{s.title}</span>
            <span className="opacity-60">{s.count} msgs</span>
          </li>
        ))}
      </ul>
    </div>
  )
}
