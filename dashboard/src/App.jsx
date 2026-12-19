import { useEffect, useState } from 'react'
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid,
  ResponsiveContainer, Cell,
} from 'recharts'

const API = 'http://127.0.0.1:8000'
const COLORS = { Baseline: '#f87171', 'TITAN X': '#34d399' }

function summarize(results, mode) {
  const rows = results.filter((r) => r.mode === mode)
  if (rows.length === 0) return null
  const avg = (key) => rows.reduce((sum, r) => sum + r[key], 0) / rows.length
  return {
    runs: rows.length,
    successRate: Math.round((100 * rows.filter((r) => r.success).length) / rows.length),
    duplicates: Number(avg('duplicate_bookings').toFixed(2)),
    seconds: Number(avg('seconds').toFixed(2)),
  }
}

function CompareChart({ title, data, unit }) {
  return (
    <div className="rounded-xl bg-slate-800 p-5">
      <h2 className="mb-4 text-lg font-semibold">{title}</h2>
      <ResponsiveContainer width="100%" height={240}>
        <BarChart data={data}>
          <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
          <XAxis dataKey="name" stroke="#94a3b8" />
          <YAxis stroke="#94a3b8" />
          <Tooltip
            formatter={(v) => `${v}${unit}`}
            contentStyle={{ background: '#0f172a', border: '1px solid #334155' }}
          />
          <Bar dataKey="value" radius={[6, 6, 0, 0]}>
            {data.map((d) => (
              <Cell key={d.name} fill={COLORS[d.name]} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}

export default function App() {
  const [results, setResults] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    fetch(`${API}/results`)
      .then((r) => r.json())
      .then(setResults)
      .catch(() => setError('Cannot reach the API on port 8000. Is it running?'))
  }, [])

  const base = results && summarize(results, 'baseline')
  const titan = results && summarize(results, 'titanx')

  return (
    <div className="min-h-screen bg-slate-900 p-8 text-white">
      <h1 className="text-3xl font-bold">TITAN X Dashboard</h1>
      <p className="mt-1 text-slate-400">Normal agent vs TITAN X enhanced agent</p>

      {error && <p className="mt-6 text-red-400">{error}</p>}
      {results && results.length === 0 && (
        <p className="mt-6 text-amber-400">No results yet. Run: python -m eval.runner</p>
      )}

      {base && titan && (
        <>
          <p className="mt-4 text-sm text-amber-300">
            Demo data from stand-in agents. Replace with real agent runs before presenting.
          </p>
          <div className="mt-6 grid gap-6 md:grid-cols-3">
            <CompareChart
              title="Task success rate"
              unit="%"
              data={[
                { name: 'Baseline', value: base.successRate },
                { name: 'TITAN X', value: titan.successRate },
              ]}
            />
            <CompareChart
              title="Duplicate bookings (average)"
              unit=""
              data={[
                { name: 'Baseline', value: base.duplicates },
                { name: 'TITAN X', value: titan.duplicates },
              ]}
            />
            <CompareChart
              title="Execution time (seconds)"
              unit="s"
              data={[
                { name: 'Baseline', value: base.seconds },
                { name: 'TITAN X', value: titan.seconds },
              ]}
            />
          </div>
          <p className="mt-4 text-sm text-slate-500">
            {base.runs} baseline runs, {titan.runs} TITAN X runs
          </p>
        </>
      )}
    </div>
  )
}