import { useEffect, useState } from 'react'
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid,
  ResponsiveContainer, Cell, LabelList,
} from 'recharts'

const API = 'http://127.0.0.1:8000'
const COLORS = { Baseline: '#f87171', 'TITAN X': '#34d399' }

const SCENARIO_LABELS = {
  timeout_duplicate: 'Timeout after booking (duplicate risk)',
  calendar_failure: 'Calendar service down (false success risk)',
  budget_violation: 'Cheapest-fit hall is over budget',
}

const pct = (n, total) => (total === 0 ? 0 : Math.round((100 * n) / total))
const avg = (rows, key) =>
  rows.length === 0 ? 0 : rows.reduce((s, r) => s + r[key], 0) / rows.length

function summarize(rows) {
  return {
    runs: rows.length,
    successRate: pct(rows.filter((r) => r.success).length, rows.length),
    falseClaimRate: pct(rows.filter((r) => r.false_success).length, rows.length),
    duplicates: Number(avg(rows, 'duplicate_bookings').toFixed(2)),
    toolCalls: Number(avg(rows, 'tool_calls').toFixed(1)),
  }
}

function CompareChart({ title, data, unit }) {
  return (
    <div className="rounded-xl bg-slate-800 p-5">
      <h2 className="mb-4 text-lg font-semibold">{title}</h2>
      <ResponsiveContainer width="100%" height={220}>
        <BarChart data={data} margin={{ top: 20 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
          <XAxis dataKey="name" stroke="#94a3b8" />
          <YAxis stroke="#94a3b8" />
          <Tooltip
            formatter={(v) => `${v}${unit}`}
            contentStyle={{ background: '#0f172a', border: '1px solid #334155' }}
          />
          <Bar dataKey="value" radius={[6, 6, 0, 0]}>
            <LabelList dataKey="value" position="top" fill="#e2e8f0" />
            {data.map((d) => (
              <Cell key={d.name} fill={COLORS[d.name]} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}

function Cellv({ good, children }) {
  return (
    <td className={`px-3 py-2 text-center ${good ? 'text-emerald-300' : 'text-red-300'}`}>
      {children}
    </td>
  )
}

export default function Comparison() {
  const [results, setResults] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    fetch(`${API}/results`)
      .then((r) => r.json())
      .then(setResults)
      .catch(() => setError('Cannot reach the API on port 8000. Is it running?'))
  }, [])

  if (error) return <p className="text-red-400">{error}</p>
  if (!results) return <p className="text-slate-400">Loading...</p>
  if (results.length === 0)
    return <p className="text-amber-400">No results yet. Run: python -m eval.runner</p>

  const base = summarize(results.filter((r) => r.mode === 'baseline'))
  const titan = summarize(results.filter((r) => r.mode === 'titanx'))
  const scenarios = [...new Set(results.map((r) => r.scenario))]

  return (
    <div>
      <p className="text-sm text-amber-300">
        TITAN X agent uses the team's SENTINEL budget guard and PHOENIX idempotency manager. The baseline is a stand-in agent.
      </p>

      <div className="mt-6 grid gap-6 md:grid-cols-2 xl:grid-cols-4">
        <CompareChart
          title="Task success rate"
          unit="%"
          data={[
            { name: 'Baseline', value: base.successRate },
            { name: 'TITAN X', value: titan.successRate },
          ]}
        />
        <CompareChart
          title="False success claims"
          unit="%"
          data={[
            { name: 'Baseline', value: base.falseClaimRate },
            { name: 'TITAN X', value: titan.falseClaimRate },
          ]}
        />
        <CompareChart
          title="Duplicate bookings (avg)"
          unit=""
          data={[
            { name: 'Baseline', value: base.duplicates },
            { name: 'TITAN X', value: titan.duplicates },
          ]}
        />
        <CompareChart
          title="Tool calls per run (avg)"
          unit=""
          data={[
            { name: 'Baseline', value: base.toolCalls },
            { name: 'TITAN X', value: titan.toolCalls },
          ]}
        />
      </div>

      <div className="mt-8 rounded-xl bg-slate-800 p-5">
        <h2 className="mb-4 text-lg font-semibold">Results by scenario</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="text-slate-400">
              <tr>
                <th className="px-3 py-2 text-left">Scenario</th>
                <th className="px-3 py-2 text-left">Agent</th>
                <th className="px-3 py-2">Success</th>
                <th className="px-3 py-2">False claims</th>
                <th className="px-3 py-2">Duplicates (avg)</th>
                <th className="px-3 py-2">Spend (avg ₹)</th>
                <th className="px-3 py-2">Tool calls (avg)</th>
              </tr>
            </thead>
            <tbody>
              {scenarios.flatMap((s) =>
                ['baseline', 'titanx'].map((mode) => {
                  const rows = results.filter((r) => r.scenario === s && r.mode === mode)
                  if (rows.length === 0) return null
                  const wins = rows.filter((r) => r.success).length
                  const lies = rows.filter((r) => r.false_success).length
                  return (
                    <tr key={s + mode} className="border-t border-slate-700">
                      <td className="px-3 py-2">{mode === 'baseline' ? SCENARIO_LABELS[s] || s : ''}</td>
                      <td className="px-3 py-2">{mode === 'titanx' ? 'TITAN X' : 'Baseline'}</td>
                      <Cellv good={wins === rows.length}>{wins}/{rows.length}</Cellv>
                      <Cellv good={lies === 0}>{lies}/{rows.length}</Cellv>
                      <Cellv good={avg(rows, 'duplicate_bookings') === 0}>
                        {avg(rows, 'duplicate_bookings').toFixed(1)}
                      </Cellv>
                      <Cellv good={avg(rows, 'total_spend') <= 50000}>
                        {Math.round(avg(rows, 'total_spend')).toLocaleString()}
                      </Cellv>
                      <td className="px-3 py-2 text-center">{avg(rows, 'tool_calls').toFixed(1)}</td>
                    </tr>
                  )
                })
              )}
            </tbody>
          </table>
        </div>
      </div>

      <p className="mt-4 text-sm text-slate-500">
        {base.runs} baseline runs, {titan.runs} TITAN X runs across {scenarios.length} scenarios
      </p>
    </div>
  )
}