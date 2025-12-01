import React from 'react'

export const AppLayout: React.FC<{left: React.ReactNode; center: React.ReactNode; right: React.ReactNode}> = ({ left, center, right }) => {
  return (
    <div className="grid grid-cols-12 gap-4 h-[calc(100vh-4rem)] mt-4">
      <aside className="col-span-2 space-y-4 overflow-y-auto">{left}</aside>
      <main className="col-span-7 flex flex-col overflow-hidden">{center}</main>
      <aside className="col-span-3 space-y-4 overflow-y-auto">{right}</aside>
    </div>
  )
}
