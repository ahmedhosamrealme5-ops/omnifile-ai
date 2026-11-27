import { useEffect, useState } from 'react'
import { Bold, Italic, Underline, Plus, Save, ArrowUp, ArrowDown, Trash2, FileDown } from 'lucide-react'
import { api, FileRec } from '../api'
import FilePicker from '../components/FilePicker'
import { OkResult, ErrResult } from '../components/Result'

type Op = Record<string, any>

function useEditor() {
  const [fid, setFid] = useState(() => new URLSearchParams(location.search).get('fid') || '')
  const [rec, setRec] = useState<FileRec | undefined>()
  const [data, setData] = useState<any>(null)
  const [ops, setOps] = useState<Op[]>([])
  const [busy, setBusy] = useState(false)
  const [ok, setOk] = useState<FileRec | null>(null)
  const [note, setNote] = useState('')
  const [err, setErr] = useState('')
  useEffect(() => {
    setData(null); setOps([]); setOk(null); setErr('')
    if (!fid) return
    fetch(`/api/office/structure/${fid}`).then(async r => {
      const d = await r.json()
      if (!r.ok) setErr(d.detail || 'Cannot read this file')
      else setData(d)
    })
  }, [fid])
  async function save() {
    setBusy(true); setOk(null); setErr('')
    try {
      const r = await fetch('/api/office/edit', { method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ file_id: fid, ops }) }).then(async r => {
        const d = await r.json(); if (!r.ok) throw new Error(d.detail); return d
      })
      setOk(r.file); setNote(r.note || ''); setOps([])
    } catch (e: any) { setErr(e.message) } finally { setBusy(false) }
  }
  return { fid, setFid, rec, setRec, data, ops, setOps, busy, ok, note, err, save }
}

function SaveBar({ e }: { e: ReturnType<typeof useEditor> }) {
  return (
    <div className="flex flex-wrap items-center gap-3">
      <button className="btn whitespace-nowrap" disabled={e.busy || !e.ops.length} onClick={e.save}>
        <Save size={15} /> {e.busy ? 'Saving…' : `Save as new copy (${e.ops.length} edits)`}
      </button>
      {e.data && <span className={`text-xs px-2 py-1 rounded-lg ${e.data.edit === 'full' ? 'bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300' : 'bg-amber-100 text-amber-700 dark:bg-amber-950 dark:text-amber-300'}`}>
        {e.data.edit === 'full' ? 'Full editing' : 'Partial editing'}</span>}
      {e.data && <span className="text-xs text-slate-400">{e.data.note}</span>}
    </div>
  )
}

/* ---------------- DOCX ---------------- */
function DocxEditor({ e }: { e: ReturnType<typeof useEditor> }) {
  const d = e.data
  const queue = (op: Op) => e.setOps([...e.ops, op])
  const setPara = (index: number, text: string) => {
    const rest = e.ops.filter(o => !(o.op === 'set_text' && o.index === index))
    e.setOps([...rest, { op: 'set_text', index, text }])
  }
  return (
    <div className="space-y-2">
      {d.blocks.map((b: any) => b.kind === 'p' ? (
        <div key={b.index} className="card p-3 space-y-2">
          <div className="flex items-center gap-2 flex-wrap">
            <span className="text-xs rounded bg-slate-100 dark:bg-slate-800 px-2 py-0.5">{b.style}</span>
            <select defaultValue="" onChange={ev => ev.target.value && queue({ op: 'set_style', index: b.index, style: ev.target.value })}>
              <option value="">Style…</option>
              {['Normal', 'Title', 'Heading 1', 'Heading 2', 'Heading 3', 'Quote'].map(s => <option key={s}>{s}</option>)}
            </select>
            <button className="btn-ghost" title="Bold" onClick={() => queue({ op: 'format', index: b.index, bold: true })}><Bold size={14} /></button>
            <button className="btn-ghost" title="Italic" onClick={() => queue({ op: 'format', index: b.index, italic: true })}><Italic size={14} /></button>
            <button className="btn-ghost" title="Underline" onClick={() => queue({ op: 'format', index: b.index, underline: true })}><Underline size={14} /></button>
          </div>
          <textarea className="w-full" dir="auto" rows={Math.min(4, Math.max(1, Math.ceil(b.text.length / 90)))}
            defaultValue={b.text} onChange={ev => setPara(b.index, ev.target.value)} />
        </div>
      ) : (
        <div key={b.index} className="card p-3 overflow-x-auto">
          <p className="text-xs text-slate-400 mb-1">Table {b.table + 1}</p>
          <table className="text-sm border-collapse">
            <tbody>
              {d.tables[b.table].map((row: string[], ri: number) => (
                <tr key={ri}>{row.map((c, ci) => (
                  <td key={ci} className="border border-slate-200 dark:border-slate-700 p-0">
                    <input className="border-0 rounded-none min-w-28" dir="auto" defaultValue={c}
                      onChange={ev => queue({ op: 'set_cell', table: b.table, row: ri, col: ci, text: ev.target.value })} />
                  </td>))}
                </tr>))}
            </tbody>
          </table>
        </div>
      ))}
      <button className="btn-ghost" onClick={() => queue({ op: 'add_paragraph', text: 'New paragraph', style: 'Normal' })}>
        <Plus size={14} /> Add paragraph</button>
    </div>
  )
}

/* ---------------- XLSX ---------------- */
function XlsxEditor({ e }: { e: ReturnType<typeof useEditor> }) {
  const d = e.data
  const [sheet, setSheet] = useState(0)
  const s = d.sheets[sheet]
  const queue = (op: Op) => e.setOps([...e.ops, op])
  const colName = (n: number) => { let s = ''; n++; while (n > 0) { s = String.fromCharCode(65 + (n - 1) % 26) + s; n = Math.floor((n - 1) / 26) } return s }
  const askRow = (op: string) => { const v = prompt('Row number (1-based):'); if (v && +v > 0) queue({ op, sheet: s.name, row: +v }) }
  const askCol = (op: string) => { const v = prompt('Column number (1-based):'); if (v && +v > 0) queue({ op, sheet: s.name, col: +v }) }
  return (
    <div className="space-y-3">
      <div className="flex gap-1 flex-wrap items-center">
        {d.sheets.map((sh: any, i: number) => (
          <button key={sh.name} onClick={() => setSheet(i)}
            className={`px-3 py-1.5 rounded-lg text-sm ${i === sheet ? 'bg-indigo-600 text-white' : 'bg-slate-100 dark:bg-slate-800'}`}>{sh.name}</button>
        ))}
        <button className="btn-ghost" onClick={() => { const n = prompt('Sheet name:'); if (n) queue({ op: 'add_sheet', name: n }) }}><Plus size={14} /></button>
        <span className="mx-2" />
        <button className="btn-ghost" onClick={() => askRow('insert_row')}>+ row</button>
        <button className="btn-ghost" onClick={() => askRow('delete_row')}>- row</button>
        <button className="btn-ghost" onClick={() => askCol('insert_col')}>+ col</button>
        <button className="btn-ghost" onClick={() => askCol('delete_col')}>- col</button>
      </div>
      {s.truncated && <p className="text-xs text-amber-600">Showing first 300 rows x 60 columns; the rest is preserved in the file.</p>}
      <div className="overflow-auto max-h-[55vh] card">
        <table className="text-sm border-collapse">
          <tbody>
            {s.rows.map((row: string[], ri: number) => (
              <tr key={ri}>
                <td className="border border-slate-200 dark:border-slate-700 px-2 text-xs text-slate-400 bg-slate-50 dark:bg-slate-800">{ri + 1}</td>
                {row.map((c, ci) => (
                  <td key={ci} className="border border-slate-200 dark:border-slate-700 p-0">
                    <input className="border-0 rounded-none min-w-24 font-mono text-xs" dir="auto" defaultValue={c}
                      title={`${colName(ci)}${ri + 1}`}
                      onChange={ev => queue({ op: 'set_cell', sheet: s.name, cell: `${colName(ci)}${ri + 1}`, value: ev.target.value })} />
                  </td>))}
              </tr>))}
          </tbody>
        </table>
      </div>
      <p className="text-xs text-slate-400">Type a value or a formula starting with = (e.g. =SUM(B2:B9)). To append rows, insert a row number beyond the last one, then type in it after saving.</p>
    </div>
  )
}

/* ---------------- PPTX ---------------- */
function PptxEditor({ e }: { e: ReturnType<typeof useEditor> }) {
  const d = e.data
  const queue = (op: Op) => e.setOps([...e.ops, op])
  return (
    <div className="space-y-3">
      <button className="btn-ghost" onClick={() => { const t = prompt('New slide title:') ?? ''; queue({ op: 'add_slide', title: t }) }}>
        <Plus size={14} /> Add slide</button>
      <p className="text-xs text-slate-400">Structural edits apply in the order you click them against the original slides; save, then open the new copy for another round.</p>
      {d.slides.map((sl: any) => (
        <div key={sl.slide} className="card p-3 space-y-2">
          <div className="flex items-center gap-1">
            <span className="font-semibold text-sm me-auto">Slide {sl.slide + 1}</span>
            <button className="btn-ghost" title="Move up" disabled={sl.slide === 0}
              onClick={() => queue({ op: 'move_slide', from: sl.slide, to: sl.slide - 1 })}><ArrowUp size={14} /></button>
            <button className="btn-ghost" title="Move down" disabled={sl.slide === d.count - 1}
              onClick={() => queue({ op: 'move_slide', from: sl.slide, to: sl.slide + 1 })}><ArrowDown size={14} /></button>
            <button className="btn-ghost text-red-500" title="Delete slide"
              onClick={() => queue({ op: 'delete_slide', slide: sl.slide })}><Trash2 size={14} /></button>
          </div>
          {sl.shapes.map((sh: any) => (
            <textarea key={sh.shape} className="w-full" dir="auto" rows={Math.min(3, Math.max(1, Math.ceil(sh.text.length / 90)))}
              defaultValue={sh.text}
              onChange={ev => e.setOps([...e.ops.filter(o => !(o.op === 'set_text' && o.slide === sl.slide && o.shape === sh.shape)),
                { op: 'set_text', slide: sl.slide, shape: sh.shape, text: ev.target.value }])} />
          ))}
          {!sl.shapes.length && <p className="text-xs text-slate-400">No editable text on this slide.</p>}
        </div>
      ))}
    </div>
  )
}

export default function Editor() {
  const e = useEditor()
  return (
    <div className="max-w-4xl mx-auto space-y-4">
      <div className="card p-5 space-y-3">
        <h2 className="text-lg font-semibold">Document reader & editor</h2>
        <p className="text-xs text-slate-400">DOCX, XLSX and PPTX open as editable structure. Every save writes a new copy - your original is never modified.</p>
        <FilePicker exts={['docx', 'xlsx', 'pptx']} value={e.fid}
          onChange={(v: string, r?: FileRec) => { e.setFid(v); e.setRec(r) }} />
      </div>
      {e.data?.format === 'docx' && <DocxEditor e={e} />}
      {e.data?.format === 'xlsx' && <XlsxEditor e={e} />}
      {e.data?.format === 'pptx' && <PptxEditor e={e} />}
      {e.data && <SaveBar e={e} />}
      {e.ok && <OkResult file={e.ok} extra={e.note} />}
      {e.err && <ErrResult msg={e.err} />}
    </div>
  )
}
