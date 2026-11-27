import { useEffect, useState } from 'react'
import { api } from '../api'

export default function Settings() {
  const [health, setHealth] = useState<any>(null)
  useEffect(() => { api.health().then(setHealth) }, [])
  return (
    <div className="card p-5 max-w-2xl mx-auto space-y-4">
      <h2 className="text-lg font-semibold">Settings & server status</h2>
      {health && (
        <div className="text-sm space-y-2">
          <p>Status: <b className="text-emerald-600">{health.status}</b></p>
          <p>Engines: {Object.entries(health.engines).map(([k, v]) =>
            <span key={k} className={`me-2 ${v ? 'text-emerald-600' : 'text-red-500'}`}>{k} {v ? '✓' : '✗'}</span>)}</p>
          <p>OCR languages: {health.ocr_langs.join(', ')}</p>
          <p>External AI provider: {health.ai_provider_configured ? 'configured' : 'not configured (local AI fallback active)'}</p>
          <p>Upload limit: {health.max_upload_mb} MB</p>
        </div>)}
      <p className="text-xs text-slate-400">
        Files are stored in a private server directory with randomized names and deleted automatically after 24 hours.
        Nothing is shared publicly; there are no user accounts in this build.
      </p>
    </div>
  )
}
