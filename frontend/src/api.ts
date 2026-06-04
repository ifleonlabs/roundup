import type { DigestResult, Item, Source, Status } from './types'

export class ApiError extends Error {}

async function request<T>(path: string, opts: RequestInit = {}): Promise<T> {
  const res = await fetch(path, {
    ...opts,
    headers: { 'Content-Type': 'application/json', ...(opts.headers as Record<string, string>) },
  })
  if (!res.ok) {
    const detail = (await res.json().catch(() => ({}))) as { detail?: string }
    throw new ApiError(detail.detail || `Request failed (${res.status})`)
  }
  return res.status === 204 ? (undefined as T) : res.json()
}

export const api = {
  status: () => request<Status>('/api/status'),
  sources: () => request<Source[]>('/api/sources'),
  addSource: (name: string, url: string, kind: string, config: Record<string, unknown> = {}) =>
    request<Source>('/api/sources', { method: 'POST', body: JSON.stringify({ name, url, kind, config }) }),
  deleteSource: (name: string) =>
    request<void>(`/api/sources/${encodeURIComponent(name)}`, { method: 'DELETE' }),
  refreshAll: () => request<Record<string, number>>('/api/refresh', { method: 'POST' }),
  refreshOne: (name: string) =>
    request<{ source: string; new: number }>(`/api/refresh/${encodeURIComponent(name)}`, { method: 'POST' }),
  items: (limit = 30) => request<Item[]>(`/api/items?limit=${limit}`),
  digest: (limit = 20, webhook?: string) =>
    request<DigestResult>('/api/digest', { method: 'POST', body: JSON.stringify({ limit, webhook }) }),
}
