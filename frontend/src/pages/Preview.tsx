import { useEffect, useState } from 'react'
import { api } from '../api'
import FilePicker from '../components/FilePicker'

export default function Preview() {
  const [fid, setFid] = useState('')
  const [ext, setExt] = useState('')
  const [text, setText] = useState('')
  const [note, setNote] = useState('')
  const [err, setErr] = useState('')

  useEffect(() => {
    if (!fid) return
    setText(''); setNote(''); setErr('')
    fetch(`/api/files/${fid}/preview`).then(async r => {
      const ct = r.headers.get('content-type') || ''
      if (ct.includes('json')) {
        const d = await r.json()
        if (!r.ok) setErr(d.detail || 'No preview')
        else { setText(d.text || ''); setNote(d.note || '') }
      }
    })
  }, [fid])

  const embed = ['pdf', 'png', 'jpg', 'jpeg', 'webp', 'bmp', 'gif'].includes(ext)

  return (
    <div className="card p-5 max-w-4xl mx-auto space-y-4">
      <h2 className="text-lg font-semibold">Document preview</h2>
      <FilePicker value={fid} onChange={(v: string, r: any) => { setFid(v); setExt(r?.ext || '') }} />
      {fid && embed && (
        <iframe src={api.previewUrl(fid)} className="w-full h-[70vh] rounded-xl border border-slate-200 dark:border-slate-700 bg-white" />)}
      {text && (
        <>
          {note && <p className="text-xs text-slate-400">{note}</p>}
          <pre className="card p-4 text-sm whitespace-pre-wrap max-h-[60vh] overflow-auto" dir="auto">{text}</pre>
        </>)}
      {err && <p className="text-sm text-red-500">{err}</p>}
    </div>
  )
}
