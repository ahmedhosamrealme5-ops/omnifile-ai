import { useRef, useState } from 'react'
import { UploadCloud } from 'lucide-react'
import { api } from '../api'
import { t, Lang } from '../i18n'

export default function UploadZone({ lang, onDone }: { lang: Lang; onDone: () => void }) {
  const [busy, setBusy] = useState(false)
  const [drag, setDrag] = useState(false)
  const [messages, setMessages] = useState<string[]>([])
  const input = useRef<HTMLInputElement>(null)

  async function send(files: File[]) {
    if (!files.length) return
    setBusy(true); setMessages([])
    try {
      const r = await api.upload(files)
      setMessages(r.results.map(x => x.ok ? `✓ ${x.name}` : `✗ ${x.name}: ${x.error}`))
      onDone()
    } catch (e: any) {
      setMessages([`✗ ${e.message}`])
    } finally { setBusy(false) }
  }

  return (
    <div>
      <div
        onDragOver={e => { e.preventDefault(); setDrag(true) }}
        onDragLeave={() => setDrag(false)}
        onDrop={e => { e.preventDefault(); setDrag(false); send(Array.from(e.dataTransfer.files)) }}
        onClick={() => input.current?.click()}
        className={`cursor-pointer rounded-2xl border-2 border-dashed p-10 text-center transition-colors
          ${drag ? 'border-indigo-500 bg-indigo-50 dark:bg-indigo-950' : 'border-slate-300 dark:border-slate-700 hover:border-indigo-400'}`}
      >
        <UploadCloud className="mx-auto mb-3 text-indigo-500" size={40} />
        <p className="font-semibold">{busy ? '…' : t(lang, 'dropHere')}</p>
        <p className="text-sm text-slate-500">{t(lang, 'or')} <span className="text-indigo-600 dark:text-indigo-400 underline">{t(lang, 'browse')}</span></p>
        <p className="mt-2 text-xs text-slate-400">{t(lang, 'maxNote')}</p>
        <input ref={input} type="file" multiple hidden onChange={e => send(Array.from(e.target.files || []))} />
      </div>
      {messages.length > 0 && (
        <ul className="mt-3 space-y-1 text-sm">
          {messages.map((m, i) => <li key={i} className={m.startsWith('✓') ? 'text-emerald-600' : 'text-red-500'}>{m}</li>)}
        </ul>
      )}
    </div>
  )
}
