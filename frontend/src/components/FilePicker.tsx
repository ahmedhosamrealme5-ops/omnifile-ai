import { useEffect, useState } from 'react'
import { api, FileRec, fmtSize } from '../api'

export default function FilePicker({ exts, value, onChange, multiple }: {
  exts?: string[]; value: string | string[]; onChange: (v: any, rec?: FileRec) => void; multiple?: boolean
}) {
  const [files, setFiles] = useState<FileRec[]>([])
  useEffect(() => { api.files().then(r => setFiles(r.files)) }, [])
  const list = exts ? files.filter(f => exts.includes(f.ext)) : files
  if (multiple) {
    const sel = Array.isArray(value) ? value : []
    return (
      <div className="max-h-48 overflow-auto rounded-xl border border-slate-200 dark:border-slate-700">
        {list.map(f => (
          <label key={f.id} className="flex items-center gap-2 px-3 py-2 text-sm hover:bg-slate-50 dark:hover:bg-slate-800 cursor-pointer">
            <input type="checkbox" checked={sel.includes(f.id)}
              onChange={e => onChange(e.target.checked ? [...sel, f.id] : sel.filter(x => x !== f.id))} />
            <span className="truncate">{f.name}</span>
            <span className="ms-auto text-xs text-slate-400">{fmtSize(f.size)}</span>
          </label>
        ))}
        {!list.length && <p className="p-3 text-sm text-slate-400">No matching files uploaded yet.</p>}
      </div>
    )
  }
  return (
    <select className="w-full" value={value as string}
      onChange={e => onChange(e.target.value, list.find(f => f.id === e.target.value))}>
      <option value="">Select a file…</option>
      {list.map(f => <option key={f.id} value={f.id}>{f.name} ({fmtSize(f.size)})</option>)}
    </select>
  )
}
