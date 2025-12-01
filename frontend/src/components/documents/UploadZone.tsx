import React, { useState } from 'react'
import { useUpload } from '../../hooks/useUpload'

export const UploadZone: React.FC = () => {
  const { upload, uploading, lastStatus } = useUpload()
  const [hover, setHover] = useState(false)

  const onFile = async (f: File) => { await upload(f) }

  return (
    <div className="space-y-3">
      <div
        onDragOver={e=>{e.preventDefault(); setHover(true)}}
        onDragLeave={()=> setHover(false)}
        onDrop={e=>{e.preventDefault(); setHover(false); if(e.dataTransfer.files[0]) onFile(e.dataTransfer.files[0])}}
        className={`border-2 border-dashed rounded-xl p-5 text-center transition relative overflow-hidden ${hover?'border-indigo-400 bg-indigo-400/10':'border-slate-600'}`}
      >
        <p className="text-sm mb-2 font-medium">Upload Documents</p>
        <p className="text-xs mb-4 opacity-70">PDF format supported. Automatic chunking & embedding.</p>
        <input type="file" accept="application/pdf" className="hidden" id="pdfInput" onChange={e=> e.target.files && onFile(e.target.files[0])} />
        <button disabled={uploading} onClick={()=> document.getElementById('pdfInput')?.click()} className="px-4 py-2 rounded-md bg-indigo-600 hover:bg-indigo-500 text-sm disabled:opacity-50 shadow">{uploading?'Uploading...':'Select PDF'}</button>
        {uploading && <div className="absolute inset-0 bg-slate-900/50 backdrop-blur flex items-center justify-center text-xs">Processing...</div>}
      </div>
      {lastStatus && <div className="text-xs px-3 py-2 rounded-md bg-slate-800 border border-slate-700">{lastStatus}</div>}
    </div>
  )
}
