import { useEffect, useState } from 'react'

const API = 'http://127.0.0.1:8000'

const COMPONENT_STYLE = {
  agent: 'bg-sky-500/20 text-sky-300',
  titan: 'bg-violet-500/20 text-violet-300',
  phoenix: 'bg-orange-500/20 text-orange-300',
  sentinel: 'bg-emerald-500/20 text-emerald-300',
  human: 'bg-pink-500/20 text-pink-300',
}

const ALERT_TYPES = [
  'FAILURE_DETECTED', 'DUPLICATE_BLOCKED', 'ACTION_BLOCKED',
  'BUDGET_VIOLATION', 'UNSUPPORTED_CLAIM',
]
const GOOD_TYPES = ['RECOVERY_SUCCEEDED', 'TASK_VERIFIED', 'CHECKPOINT_RESTORED']

function rowStyle(type) {
  if (ALERT_TYPES.includes(type)) return 'border-red-400 bg-red-500/10'
  if (GOOD_TYPES.includes(type)) return 'border-emerald-400 bg-emerald-500/10'
  return 'border-slate-600'
}

export default function LiveExecution() {
  const [runs, setRuns] = useState([])
  const [selected, setSelected] = useState(null)
  const [events, setEvents] = useState([])
  const [error, setError] = useState(null)

  // Refresh the run list every 3 seconds
  useEffect(() => {
    const load = () =>
      fetch(`${API}/runs`)
        .then((r) => r.json())
        .then((d) => { setRuns(d); setError(null) })
        .catch(() => setError('Cannot reach the API on port 8000. Is it running?'))
    load()
    const timer = setInterval(load, 3000)
    return () => clearInterval(timer)
  }, [])

  // Refresh the selected run's events every 2 seconds
  useEffect(() => {
    if (!selected) return
    const load = () =>
      fetch(`${API}/runs/${selected}/events`)
        .then((r) => r.json())
        .then(setEvents)
        .catch(() => {})
    load()
    const timer = setInterval(load, 2000)
    return () => clearInterval(timer)
  }, [selected])

  // Is PHOENIX waiting for a human answer?
  const types = events.map((e) => e.type)
  const waiting =
    types.lastIndexOf('HUMAN_APPROVAL_REQUESTED') > types.lastIndexOf('HUMAN_DECISION')

  const decide = (decision) =>
    fetch(`${API}/runs/${selected}/decision`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ decision }),
    }).then(() =>
      fetch(`${API}/runs/${selected}/events`).then((r) => r.json()).then(setEvents)
    )

  return (
    <div className="grid gap-6 md:grid-cols-[320px_1fr]">
      {/* Left: list of runs */}
      <div className="rounded-xl bg-slate-800 p-4">
        <h2 className="mb-3 text-lg font-semibold">Runs</h2>
        {error && <p className="text-red-400">{error}</p>}
        {!error && runs.length === 0 && (
          <p className="text-amber-400">No runs yet. Run: python -m eval.runner</p>
        )}
        <div className="max-h-[70vh] space-y-2 overflow-y-auto">
          {runs.map((r) => (
            <button
              key={r.run_id}
              onClick={() => setSelected(r.run_id)}
              className={`w-full rounded-lg border p-3 text-left ${
                selected === r.run_id
                  ? 'border-sky-400 bg-slate-700'
                  : 'border-slate-700 hover:bg-slate-700/50'
              }`}
            >
              <div className="truncate text-sm font-medium">{r.run_id}</div>
              <div className="mt-1 flex items-center gap-2 text-xs text-slate-400">
                <span
                  className={`rounded px-2 py-0.5 ${
                    r.mode === 'titanx'
                      ? 'bg-emerald-500/20 text-emerald-300'
                      : 'bg-red-500/20 text-red-300'
                  }`}
                >
                  {r.mode === 'titanx' ? 'TITAN X' : 'Baseline'}
                </span>
                <span>{r.events} events</span>
                <span>{r.started.slice(11, 19)}</span>
              </div>
            </button>
          ))}
        </div>
      </div>

      {/* Right: events of the selected run */}
      <div className="rounded-xl bg-slate-800 p-4">
        <h2 className="mb-3 text-lg font-semibold">
          {selected ? `Run: ${selected}` : 'Select a run on the left'}
        </h2>

        {waiting && (
          <div className="mb-4 rounded-lg border border-pink-400 bg-pink-500/10 p-4">
            <p className="font-medium text-pink-200">PHOENIX is waiting for a human decision</p>
            <div className="mt-3 flex gap-3">
              <button
                onClick={() => decide('approve')}
                className="rounded bg-emerald-500 px-4 py-1.5 font-medium text-slate-900"
              >
                Approve
              </button>
              <button
                onClick={() => decide('reject')}
                className="rounded bg-red-500 px-4 py-1.5 font-medium text-white"
              >
                Reject
              </button>
            </div>
          </div>
        )}

        <div className="space-y-2">
          {events.map((e) => (
            <div
              key={e.id}
              className={`flex flex-wrap items-center gap-3 rounded border-l-4 px-3 py-2 ${rowStyle(e.type)}`}
            >
              <span className="w-16 text-xs text-slate-400">{e.ts.slice(11, 19)}</span>
              <span
                className={`w-20 rounded px-2 py-0.5 text-center text-xs font-semibold uppercase ${
                  COMPONENT_STYLE[e.component] || 'bg-slate-600 text-slate-200'
                }`}
              >
                {e.component}
              </span>
              <span className="font-mono text-sm">{e.type}</span>
              {e.step != null && <span className="text-xs text-slate-400">step {e.step}</span>}
              {e.payload && (
                <span className="font-mono text-xs text-slate-400">
                  {JSON.stringify(e.payload)}
                </span>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}