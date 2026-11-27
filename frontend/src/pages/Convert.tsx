import { useEffect, useState } from 'react'
import { ArrowRightLeft } from 'lucide-react'
import { api, FileRec } from '../api'
import FilePicker from '../components/FilePicker'
import { OkResult, ErrResult } from '../components/Result'

export default function Convert({ preselect }: { preselect?: FileRec }) {
  const [fid, setFid] = useState(preselect?.id || '')
  const [rec, setRec] = useState<FileRec | undefined>(preselect)
  const [targets, setTargets] = useState<{ target: string; engine: string; limits: string }[]>([])
  const [note, setNote] = useState('')
  const [target, setTarget] = useState('')
  const [busy, setBusy] = useState(false)
  const [ok, setOk] = useState<FileRec | null>(null)
  const [err, setErr] = useState('')

  useEffect(() => {
    if (!rec) { setTargets([]); return }
    api.conversions(rec.ext).then(r => { setTargets(r.targets); setNote(r.note || ''); setTarget(r.targets[0]?.target || '') })
  }, [rec?.id])

  async function run() {
    setBusy(true); setOk(null); setErr('')
    try { const r = await api.convert(fid, target); setOk(r.file) }
    catch (e: any) { setErr(e.message) }
    finally { setBusy(false) }
  }

  return (
    <div className="card p-5 max-w-2xl mx-auto space-y-4">
      <h2 className="text-lg font-semibold flex items-center gap-2"><ArrowRightLeft className="text-indigo-500" /> Convert files</h2>
      <FilePicker value={fid} onChange={(v: string, r?: FileRec) => { setFid(v); setRec(r); setOk(null); setErr('') }} />
      {rec && targets.length > 0 && (
        <>
          <div>
            <label className="text-sm text-slate-500">Output format</label>
            <div className="mt-1 flex flex-wrap gap-2">
              {targets.map(tg => (
                <button key={tg.target} onClick={() => setTarget(tg.target)}
                  className={`px-3 py-1.5 rounded-lg text-sm font-medium border transition-colors
                    ${target === tg.target ? 'bg-indigo-600 text-white border-indigo-600' : 'border-slate-300 dark:border-slate-700 hover:border-indigo-400'}`}>
                  {tg.target.toUpperCase()}
                </button>
              ))}
            </div>
          </div>
          {target && (
            <p className="text-xs text-slate-400">
              Engine: {targets.find(x => x.target === target)?.engine}
              {targets.find(x => x.target === target)?.limits && <> · {targets.find(x => x.target === target)?.limits}</>}
            </p>
          )}
          <button className="btn" disabled={busy || !target} onClick={run}>
            {busy ? 'Converting…' : `Convert to ${target.toUpperCase()}`}
          </button>
        </>
      )}
      {rec && !targets.length && <p className="text-sm text-slate-400">{note || 'No conversions for this format.'}</p>}
      {ok && <OkResult file={ok} />}
      {err && <ErrResult msg={err} />}
    </div>
  )
}
