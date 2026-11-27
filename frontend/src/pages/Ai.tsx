import { useState } from 'react'
import { api } from '../api'
import FilePicker from '../components/FilePicker'
import { ErrResult } from '../components/Result'

export default function Ai() {
  const [fid, setFid] = useState('')
  const [length, setLength] = useState('medium')
  const [question, setQuestion] = useState('')
  const [busy, setBusy] = useState(false)
  const [out, setOut] = useState<any>(null)
  const [err, setErr] = useState('')

  async function run(kind: 'summary' | 'ask' | 'translate') {
    setBusy(true); setOut(null); setErr('')
    try {
      if (kind === 'summary') setOut({ kind, ...(await api.summarize(fid, length)) })
      if (kind === 'ask') setOut({ kind, ...(await api.ask(fid, question)) })
      if (kind === 'translate') setOut({ kind, ...(await api.translate(fid, 'ar')) })
    } catch (e: any) { setErr(e.message) }
    finally { setBusy(false) }
  }

  return (
    <div className="card p-5 max-w-2xl mx-auto space-y-4">
      <h2 className="text-lg font-semibold">AI document assistant</h2>
      <p className="text-xs text-slate-400">
        Summaries and answers run locally (extractive engine) - your document never leaves this server.
        Translation needs an AI API key configured on the server.
      </p>
      <FilePicker exts={['pdf', 'txt', 'md', 'csv', 'json', 'xml', 'docx', 'html']} value={fid} onChange={setFid} />
      <div className="flex flex-wrap items-center gap-2">
        <select value={length} onChange={e => setLength(e.target.value)}>
          <option value="short">Short</option><option value="medium">Medium</option><option value="detailed">Detailed</option>
        </select>
        <button className="btn" disabled={busy || !fid} onClick={() => run('summary')}>Summarize</button>
        <button className="btn-ghost" disabled={busy || !fid} onClick={() => run('translate')}>Translate to Arabic</button>
      </div>
      <div className="flex gap-2">
        <input className="flex-1" dir="auto" placeholder="Ask a question about the document…"
          value={question} onChange={e => setQuestion(e.target.value)} />
        <button className="btn" disabled={busy || !fid || !question.trim()} onClick={() => run('ask')}>Ask</button>
      </div>
      {out?.kind === 'summary' && (
        <div className="card p-4 text-sm space-y-2">
          <pre className="whitespace-pre-wrap" dir="auto">{out.summary || '(no summary)'}</pre>
          <p className="text-xs text-slate-400">{out.note}</p>
        </div>)}
      {out?.kind === 'ask' && (
        <div className="card p-4 text-sm space-y-2">
          {out.answer && <p className="font-medium" dir="auto">{out.answer}</p>}
          {out.sources?.map((s: any, i: number) => (
            <p key={i} className="text-xs text-slate-500 border-s-2 border-indigo-300 ps-2" dir="auto">p.{s.page}: {s.excerpt}</p>))}
          <p className="text-xs text-slate-400">{out.note}</p>
        </div>)}
      {out?.kind === 'translate' && (
        <div className="card p-4 text-sm"><pre className="whitespace-pre-wrap" dir="auto">{out.translation}</pre></div>)}
      {err && <ErrResult msg={err} />}
    </div>
  )
}
