import { useEffect, useState } from 'react'
import { api, fmtDate } from '../api'

export default function History() {
  const [items, setItems] = useState<any[]>([])
  useEffect(() => { api.history().then(r => setItems(r.history)) }, [])
  return (
    <div className="card p-5">
      <h2 className="text-lg font-semibold mb-3">Conversion history</h2>
      {!items.length && <p className="text-sm text-slate-400">Nothing yet.</p>}
      <ul className="divide-y divide-slate-100 dark:divide-slate-800 text-sm">
        {items.map((h, i) => (
          <li key={i} className="py-2 flex gap-3 items-center">
            <span className="rounded-lg bg-slate-100 dark:bg-slate-800 px-2 py-0.5 text-xs">{h.action}</span>
            <span className="truncate">{h.source}</span>
            <span className="text-slate-400">→</span>
            <span className="truncate">{h.output}</span>
            <span className="ms-auto text-xs text-slate-400">{fmtDate(h.ts)}</span>
          </li>
        ))}
      </ul>
    </div>
  )
}
