import { CheckCircle2, Download, XCircle } from 'lucide-react'
import { api, FileRec, fmtSize } from '../api'

export function OkResult({ file, extra }: { file: FileRec; extra?: string }) {
  return (
    <div className="mt-3 flex items-center gap-2 rounded-xl bg-emerald-50 dark:bg-emerald-950 border border-emerald-200 dark:border-emerald-900 p-3 text-sm">
      <CheckCircle2 size={18} className="text-emerald-600 shrink-0" />
      <span className="truncate font-medium">{file.name}</span>
      <span className="text-xs text-slate-400">{fmtSize(file.size)}</span>
      {extra && <span className="text-xs text-emerald-700 dark:text-emerald-400">{extra}</span>}
      <a className="btn-ghost ms-auto" href={api.downloadUrl(file.id)}><Download size={14} /> Save</a>
    </div>
  )
}
export function ErrResult({ msg }: { msg: string }) {
  return (
    <div className="mt-3 flex items-center gap-2 rounded-xl bg-red-50 dark:bg-red-950 border border-red-200 dark:border-red-900 p-3 text-sm text-red-700 dark:text-red-300">
      <XCircle size={18} className="shrink-0" /><span>{msg}</span>
    </div>
  )
}
