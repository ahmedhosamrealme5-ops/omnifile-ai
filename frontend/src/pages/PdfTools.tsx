import { useState } from 'react'
import { api, FileRec } from '../api'
import FilePicker from '../components/FilePicker'
import { OkResult, ErrResult } from '../components/Result'

type Op = { id: string; label: string; needsPages?: boolean; needsText?: boolean; needsPassword?: boolean; needsOrder?: boolean; multi?: boolean; needsPage?: boolean; needsImage?: boolean }
const OPS: Op[] = [
  { id: 'merge', label: 'Merge PDFs', multi: true },
  { id: 'split', label: 'Split (ranges like 1-2;3)', needsPages: true },
  { id: 'rotate', label: 'Rotate pages', needsPages: true },
  { id: 'delete-pages', label: 'Delete pages', needsPages: true },
  { id: 'extract-pages', label: 'Extract pages', needsPages: true },
  { id: 'reorder', label: 'Reorder (e.g. 3,1,2)', needsOrder: true },
  { id: 'compress', label: 'Compress' },
  { id: 'page-numbers', label: 'Add page numbers' },
  { id: 'watermark', label: 'Add watermark', needsText: true },
  { id: 'protect', label: 'Protect with password', needsPassword: true },
  { id: 'unlock', label: 'Unlock (needs password)', needsPassword: true },
  { id: 'extract-images', label: 'Extract images' },
  { id: 'extract-text', label: 'Extract text' },
  { id: 'highlight', label: 'Highlight text', needsText: true },
  { id: 'annotate', label: 'Add note (sticky)', needsText: true, needsPage: true },
  { id: 'add-image', label: 'Add image to page', needsPage: true, needsImage: true },
]

export default function PdfTools() {
  const [op, setOp] = useState<Op>(OPS[0])
  const [fid, setFid] = useState('')
  const [fids, setFids] = useState<string[]>([])
  const [pages, setPages] = useState('all')
  const [order, setOrder] = useState('')
  const [text, setText] = useState('')
  const [password, setPassword] = useState('')
  const [page, setPage] = useState('1')
  const [imageId, setImageId] = useState('')
  const [busy, setBusy] = useState(false)
  const [ok, setOk] = useState<FileRec | null>(null)
  const [extra, setExtra] = useState('')
  const [err, setErr] = useState('')

  async function run() {
    setBusy(true); setOk(null); setErr(''); setExtra('')
    try {
      const body: any = op.multi
        ? { file_ids: fids }
        : { file_id: fid, pages, order, text, password, angle: 90, page: +page, image_id: imageId }
      const r = await api.pdf(op.id, body)
      setOk(r.file)
      if (r.saved_pct !== undefined) setExtra(`saved ${r.saved_pct}%`)
      if (r.count !== undefined) setExtra(`${r.count} images`)
      if (r.hits !== undefined) setExtra(`${r.hits} highlights`)
    } catch (e: any) { setErr(e.message) }
    finally { setBusy(false) }
  }

  const ready = op.multi ? fids.length >= 2 : !!fid

  return (
    <div className="max-w-3xl mx-auto grid md:grid-cols-[220px_1fr] gap-4">
      <div className="card p-2 h-fit flex md:flex-col overflow-x-auto gap-1">
        {OPS.map(o => (
          <button key={o.id} onClick={() => { setOp(o); setOk(null); setErr('') }}
            className={`whitespace-nowrap md:w-full text-start px-3 py-2 rounded-lg text-sm transition-colors
              ${op.id === o.id ? 'bg-indigo-600 text-white' : 'hover:bg-slate-100 dark:hover:bg-slate-800'}`}>
            {o.label}
          </button>
        ))}
      </div>
      <div className="card p-5 space-y-4">
        <h2 className="text-lg font-semibold">{op.label}</h2>
        {op.multi
          ? <FilePicker exts={['pdf']} multiple value={fids} onChange={setFids} />
          : <FilePicker exts={['pdf']} value={fid} onChange={(v: string) => setFid(v)} />}
        {op.needsPages && (
          <div><label className="text-sm text-slate-500">Pages</label>
            <input className="w-full" value={pages} onChange={e => setPages(e.target.value)} placeholder="all or 1-3,5 or 1-2;3-4" /></div>)}
        {op.needsOrder && (
          <div><label className="text-sm text-slate-500">New order</label>
            <input className="w-full" value={order} onChange={e => setOrder(e.target.value)} placeholder="3,1,2" /></div>)}
        {op.needsText && (
          <div><label className="text-sm text-slate-500">Watermark text</label>
            <input className="w-full" value={text} onChange={e => setText(e.target.value)} placeholder="CONFIDENTIAL" /></div>)}
        {op.needsPage && (
          <div><label className="text-sm text-slate-500">Page number</label>
            <input className="w-full" type="number" min={1} value={page} onChange={e => setPage(e.target.value)} /></div>)}
        {op.needsImage && (
          <div><label className="text-sm text-slate-500">Image (PNG/JPG)</label>
            <FilePicker exts={['png', 'jpg', 'jpeg']} value={imageId} onChange={setImageId} /></div>)}
        {op.needsPassword && (
          <div><label className="text-sm text-slate-500">Password</label>
            <input className="w-full" type="password" value={password} onChange={e => setPassword(e.target.value)} /></div>)}
        <button className="btn" disabled={busy || !ready} onClick={run}>{busy ? 'Working…' : 'Run'}</button>
        {ok && <OkResult file={ok} extra={extra} />}
        {err && <ErrResult msg={err} />}
      </div>
    </div>
  )
}
