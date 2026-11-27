export interface FileRec {
  id: string; name: string; stored_name: string; ext: string; size: number;
  kind: 'upload' | 'processed'; source_id?: string; created_at: number;
  extra: Record<string, any>
}

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const r = await fetch(path, init)
  const data = await r.json().catch(() => ({}))
  if (!r.ok) throw new Error((data as any).detail || `Request failed (${r.status})`)
  return data as T
}

export const api = {
  health: () => req<any>('/api/health'),
  upload: (files: File[]) => {
    const fd = new FormData()
    files.forEach(f => fd.append('files', f))
    return req<{ results: any[] }>('/api/upload', { method: 'POST', body: fd })
  },
  files: () => req<{ files: FileRec[] }>('/api/files'),
  remove: (id: string) => req<any>(`/api/files/${id}`, { method: 'DELETE' }),
  rename: (id: string, name: string) =>
    req<any>(`/api/files/${id}`, { method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name }) }),
  conversions: (ext: string) => req<{ targets: { target: string; engine: string; limits: string }[]; note?: string }>(`/api/conversions/${ext}`),
  convert: (file_id: string, target: string) =>
    req<{ ok: boolean; file: FileRec }>('/api/convert', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ file_id, target }) }),
  pdf: (op: string, body: any) =>
    req<any>(`/api/pdf/${op}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }),
  ocr: (file_id: string, lang: string) =>
    req<any>('/api/ocr', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ file_id, lang }) }),
  summarize: (file_id: string, length: string) =>
    req<any>('/api/ai/summarize', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ file_id, length }) }),
  ask: (file_id: string, question: string) =>
    req<any>('/api/ai/ask', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ file_id, question }) }),
  translate: (file_id: string, target: string) =>
    req<any>('/api/ai/translate', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ file_id, target }) }),
  history: () => req<{ history: any[] }>('/api/history'),
  stats: () => req<any>('/api/stats'),
  downloadUrl: (id: string) => `/api/files/${id}/download`,
  previewUrl: (id: string) => `/api/files/${id}/preview`,
}

export function fmtSize(n: number) {
  if (n < 1024) return n + ' B'
  if (n < 1048576) return (n / 1024).toFixed(1) + ' KB'
  return (n / 1048576).toFixed(1) + ' MB'
}
export function fmtDate(ts: number) {
  return new Date(ts * 1000).toLocaleString()
}
