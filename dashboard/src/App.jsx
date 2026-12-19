import { useState } from 'react'
import Comparison from './pages/Comparison'
import LiveExecution from './pages/LiveExecution'

const TABS = [
  { id: 'compare', label: 'Performance comparison' },
  { id: 'live', label: 'Live execution' },
]

export default function App() {
  const [tab, setTab] = useState('compare')

  return (
    <div className="min-h-screen bg-slate-900 p-8 text-white">
      <h1 className="text-3xl font-bold">TITAN X Dashboard</h1>
      <p className="mt-1 text-slate-400">Normal agent vs TITAN X enhanced agent</p>

      <div className="mt-6 flex gap-2 border-b border-slate-700">
        {TABS.map((t) => (
          <button
            key={t.id}
            onClick={() => setTab(t.id)}
            className={`px-4 py-2 font-medium ${
              tab === t.id
                ? 'border-b-2 border-sky-400 text-sky-300'
                : 'text-slate-400 hover:text-white'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      <div className="mt-6">
        {tab === 'compare' ? <Comparison /> : <LiveExecution />}
      </div>
    </div>
  )
}