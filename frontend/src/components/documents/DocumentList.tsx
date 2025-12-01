import React from 'react'
import { useUpload } from '../../hooks/useUpload'

export const DocumentList: React.FC = () => {
  const { documents, clear } = useUpload()
  return (
    <div className="space-y-3">
      <div className="flex justify-between items-center">
        <h3 className="text-sm font-semibold">Indexed Documents</h3>
        {documents.length > 0 && (
          <button 
            onClick={clear}
            className="text-xs text-red-400 hover:text-red-300 underline"
          >
            Clear All
          </button>
        )}
      </div>
      <ul className="space-y-2 text-xs">
        {documents.map((d:any)=>(
          <li key={d.filename} className="bg-slate-800/60 px-3 py-2 rounded-md border border-slate-700 flex flex-col gap-1">
            <div className="flex justify-between">
              <span className="font-medium truncate" title={d.filename}>{d.filename}</span>
              <span className="opacity-70">{d.pages}p · {d.chunks} chunks</span>
            </div>
            <div className="h-1 bg-slate-700 rounded overflow-hidden">
              <div className="bg-indigo-500 h-full" style={{ width: `${Math.min(100, d.chunks)}%` }}></div>
            </div>
          </li>
        ))}
        {documents.length===0 && <li className="text-slate-500">No documents yet.</li>}
      </ul>
    </div>
  )
}
