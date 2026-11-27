import { useState } from 'react'
import { api, FileRec } from '../api'
import FilePicker from '../components/FilePicker'
import { OkResult, ErrResult } from '../components/Result'

export default function Ocr() {
  const [fid, setFid] = useState('')
  const [lang, setLang] = useState('eng+ara')
  const [busy, setBusy] = useState(false)
  const [ok, setOk] = useState<FileRec | null>(null)
  const [text, setText] = useState('')
  const [err, setErr] = useState('')

  async function run() {
    setBusy(true); setOk(null); setErr(''); setText('')
    try { const r = await api.ocr(fid, lang); setOk(r.file); setText(r.text) }
    catch (e: any) { setErr(e.message) }
    finally { setBusy(false) }
  }

  return (
    <div className="card p-5 max-w-2xl mx-auto space-y-4">
      <h2 className="text-lg font-semibold">OCR - extract text from scans</h2>
      <FilePicker exts={['pdf', 'png', 'jpg', 'jpeg', 'bmp', 'tiff', 'webp']} value={fid} onChange={setFid} />
      <div>
        <label className="text-sm text-slate-500">Language</label>
        <select className="w-full" value={lang} onChange={e => setLang(e.target.value)}>
          <option value="eng+ara">English + Arabic</option>
          <option value="eng">English</option>
          <option value="ara">Arabic</option>
        </select>
      </div>
      <button className="btn" disabled={busy || !fid} onClick={run}>{busy ? 'Reading…' : 'Extract text'}</button>
      {text && <pre className="card p-3 text-sm whitespace-pre-wrap max-h-64 overflow-auto" dir="auto">{text}</pre>}
      {ok && <OkResult file={ok} />}
      {err && <ErrResult msg={err} />}
    </div>
  )
}
