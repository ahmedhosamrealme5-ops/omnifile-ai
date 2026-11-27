import { useEffect, useState } from 'react'
import { Files as FilesIcon, History, Home, Languages, Moon, Sun, FileStack, ScanText, Sparkles, ArrowRightLeft, Eye, Settings as SettingsIcon, PenSquare } from 'lucide-react'
import { FileRec } from './api'
import { t, Lang } from './i18n'
import Dashboard from './pages/Dashboard'
import Convert from './pages/Convert'
import PdfTools from './pages/PdfTools'
import Preview from './pages/Preview'
import Ocr from './pages/Ocr'
import Ai from './pages/Ai'
import Files from './pages/Files'
import HistoryPage from './pages/History'
import Settings from './pages/Settings'
import Editor from './pages/Editor'

const TABS = [
  { id: 'home', icon: Home, key: 'home' },
  { id: 'convert', icon: ArrowRightLeft, key: 'convert' },
  { id: 'pdf', icon: FileStack, key: 'pdf' },
  { id: 'preview', icon: Eye, key: 'preview' },
  { id: 'editor', icon: PenSquare, key: 'editor' },
  { id: 'ai', icon: Sparkles, key: 'ai' },
  { id: 'ocr', icon: ScanText, key: 'ocr' },
  { id: 'files', icon: FilesIcon, key: 'files' },
  { id: 'history', icon: History, key: 'history' },
  { id: 'settings', icon: SettingsIcon, key: 'settings' },
] as const

export default function App() {
  const [tab, setTabState] = useState<string>(() => location.hash.replace('#', '') || 'home')
  const params = new URLSearchParams(location.search)
  const [lang, setLang] = useState<Lang>(params.get('lang') === 'ar' ? 'ar' : 'en')
  const [dark, setDark] = useState(params.get('dark') === '1')
  const [preselect, setPreselect] = useState<FileRec | undefined>()

  useEffect(() => {
    document.documentElement.classList.toggle('dark', dark)
  }, [dark])
  useEffect(() => {
    document.documentElement.dir = lang === 'ar' ? 'rtl' : 'ltr'
    document.documentElement.lang = lang
  }, [lang])

  const go = (id: string, file?: FileRec) => { setTabState(id); location.hash = id; setPreselect(file) }

  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-10 backdrop-blur bg-white/80 dark:bg-slate-950/80 border-b border-slate-200 dark:border-slate-800">
        <div className="max-w-6xl mx-auto px-4 py-3 flex flex-wrap items-center gap-x-3 gap-y-2">
          <div className="flex items-center gap-2 me-2">
            <div className="w-8 h-8 rounded-xl bg-indigo-600 text-white grid place-items-center font-bold">O</div>
            <div>
              <p className="font-bold leading-none whitespace-nowrap">OmniFile AI</p>
              <p className="text-[10px] text-slate-400 hidden md:block">{t(lang, 'tagline')}</p>
            </div>
          </div>
          <nav className="flex gap-1 overflow-x-auto w-full order-3 md:w-auto md:order-none">
            {TABS.map(tb => (
              <button key={tb.id} onClick={() => go(tb.id)}
                className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm whitespace-nowrap transition-colors
                  ${tab === tb.id ? 'bg-indigo-600 text-white' : 'hover:bg-slate-100 dark:hover:bg-slate-800'}`}>
                <tb.icon size={15} /> {t(lang, tb.key as any)}
              </button>
            ))}
          </nav>
          <div className="ms-auto flex gap-1">
            <button className="btn-ghost" onClick={() => setLang(lang === 'en' ? 'ar' : 'en')} title="Language">
              <Languages size={15} /> {lang === 'en' ? 'عربي' : 'EN'}
            </button>
            <button className="btn-ghost" onClick={() => setDark(!dark)} title="Theme">
              {dark ? <Sun size={15} /> : <Moon size={15} />}
            </button>
          </div>
        </div>
      </header>
      <main className="max-w-6xl mx-auto px-4 py-6">
        {tab === 'home' && <Dashboard lang={lang} go={go} />}
        {tab === 'convert' && <Convert preselect={preselect} />}
        {tab === 'pdf' && <PdfTools />}
        {tab === 'preview' && <Preview />}
        {tab === 'editor' && <Editor />}
        {tab === 'ai' && <Ai />}
        {tab === 'ocr' && <Ocr />}
        {tab === 'files' && <Files lang={lang} />}
        {tab === 'history' && <HistoryPage />}
        {tab === 'settings' && <Settings />}
      </main>
    </div>
  )
}
