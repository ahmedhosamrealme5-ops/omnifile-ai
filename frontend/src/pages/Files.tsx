import { useEffect, useState } from 'react'
import { Download, Pencil, Trash2 } from 'lucide-react'
import { api, FileRec, fmtDate, fmtSize } from '../api'
import { t, Lang } from '../i18n'

export default function Files({ lang }: { lang: Lang }) {
  const [files, setFiles] = useState<FileRec[]>([])
  const [q, setQ] = useState('')
  const [sort, setSort] = useState<'date' | 'name' | 'type'>('date')
  const load = () => api.files().then(r => setFiles(r.files))
  useEffect(() => { load() }, [])

  const shown = files
    .filter(f => f.name.toLowerCase().includes(q.toLowerCase()))
    .sort((a, b) => sort === 'name' ? a.name.localeCompare(b.name)
      : sort === 'type' ? a.ext.localeCompare(b.ext) : b.created_at - a.created_at)

  async function rename(f: FileRec) {
    const name = prompt('New name', f.name)
    if (name && name !== f.name) { await api.rename(f.id, name); load() }
  }
  async function remove(f: FileRec) {
    if (confirm(`Delete ${f.name}?`)) { await api.remove(f.id); load() }
  }

  return (
    <div className="card p-5 space-y-4">
      <div className="flex flex-wrap gap-2 items-center">
        <h2 className="text-lg font-semibold me-auto">{t(lang, 'files')}</h2>
        <input placeholder={t(lang, 'search')} value={q} onChange={e => setQ(e.target.value)} />
        <select value={sort} onChange={e => setSort(e.target.value as any)}>
          <option value="date">By date</option><option value="name">By name</option><option value="type">By type</option>
        </select>
      </div>
      {!shown.length && <p className="text-sm text-slate-400">{t(lang, 'noFiles')}</p>}
      <ul className="divide-y divide-slate-100 dark:divide-slate-800">
        {shown.map(f => (
          <li key={f.id} className="py-2.5 flex items-center gap-3 text-sm">
            <span className="rounded-lg bg-indigo-100 dark:bg-indigo-900 text-indigo-700 dark:text-indigo-300 px-2 py-0.5 text-xs font-mono uppercase">{f.ext}</span>
            <div className="min-w-0">
              <p className="truncate font-medium">{f.name}</p>
              <p className="text-xs text-slate-400">{fmtSize(f.size)} · {fmtDate(f.created_at)} · {f.kind}{f.extra?.action ? ` · ${f.extra.action}` : ''}</p>
            </div>
            <div className="ms-auto flex gap-1">
              <a className="btn-ghost" href={api.downloadUrl(f.id)} title={t(lang, 'download')}><Download size={14} /></a>
              <button className="btn-ghost" onClick={() => rename(f)} title={t(lang, 'rename')}><Pencil size={14} /></button>
              <button className="btn-ghost text-red-500" onClick={() => remove(f)} title={t(lang, 'delete')}><Trash2 size={14} /></button>
            </div>
          </li>
        ))}
      </ul>
    </div>
  )
}
