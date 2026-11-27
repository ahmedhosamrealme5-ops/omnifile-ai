import { useEffect, useState } from 'react'
import { FileText, Images, Scissors, Sparkles } from 'lucide-react'
import { api, FileRec, fmtDate, fmtSize } from '../api'
import { t, Lang } from '../i18n'
import UploadZone from '../components/UploadZone'

export default function Dashboard({ lang, go }: { lang: Lang; go: (tab: string, file?: FileRec) => void }) {
  const [files, setFiles] = useState<FileRec[]>([])
  const [stats, setStats] = useState<any>({})
  const load = () => { api.files().then(r => setFiles(r.files.slice(0, 6))); api.stats().then(setStats) }
  useEffect(load, [])
  const quick = [
    { tab: 'convert', icon: FileText, label: lang === 'ar' ? 'حوّل ملفا' : 'Convert a file' },
    { tab: 'pdf', icon: Scissors, label: lang === 'ar' ? 'أدوات PDF' : 'PDF tools' },
    { tab: 'ocr', icon: Images, label: lang === 'ar' ? 'استخرج نصا (OCR)' : 'Extract text (OCR)' },
    { tab: 'ai', icon: Sparkles, label: lang === 'ar' ? 'اسأل مستندك' : 'Ask your document' },
  ]
  return (
    <div className="space-y-6">
      <UploadZone lang={lang} onDone={load} />
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        {quick.map(q => (
          <button key={q.tab} onClick={() => go(q.tab)}
            className="card p-4 text-start hover:shadow-md transition-shadow">
            <q.icon className="text-indigo-500 mb-2" size={22} />
            <p className="font-medium text-sm">{q.label}</p>
          </button>
        ))}
      </div>
      <div className="card p-4">
        <h3 className="font-semibold mb-3">{t(lang, 'stats')}</h3>
        <div className="grid grid-cols-3 gap-3 text-center">
          <div><p className="text-2xl font-bold text-indigo-600">{stats.uploads ?? 0}</p><p className="text-xs text-slate-400">{t(lang, 'uploads')}</p></div>
          <div><p className="text-2xl font-bold text-indigo-600">{stats.processed ?? 0}</p><p className="text-xs text-slate-400">{t(lang, 'processed')}</p></div>
          <div><p className="text-2xl font-bold text-indigo-600">{stats.actions ?? 0}</p><p className="text-xs text-slate-400">{t(lang, 'actions')}</p></div>
        </div>
      </div>
      <div className="card p-4">
        <h3 className="font-semibold mb-3">{t(lang, 'recent')}</h3>
        {!files.length && <p className="text-sm text-slate-400">{t(lang, 'noFiles')}</p>}
        <ul className="divide-y divide-slate-100 dark:divide-slate-800">
          {files.map(f => (
            <li key={f.id} className="py-2 flex items-center gap-3 text-sm">
              <span className="rounded-lg bg-indigo-100 dark:bg-indigo-900 text-indigo-700 dark:text-indigo-300 px-2 py-0.5 text-xs font-mono uppercase">{f.ext}</span>
              <span className="truncate">{f.name}</span>
              <span className="text-xs text-slate-400 hidden sm:inline">{fmtSize(f.size)}</span>
              <span className="text-xs text-slate-400 ms-auto hidden md:inline">{fmtDate(f.created_at)}</span>
              <a className="btn-ghost" href={api.downloadUrl(f.id)}>{t(lang, 'download')}</a>
            </li>
          ))}
        </ul>
      </div>
    </div>
  )
}
