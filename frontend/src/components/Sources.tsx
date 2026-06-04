import { useState } from 'react'
import { api } from '../api'
import { Icon } from '../icons'
import { toast } from '../toast'
import type { Source } from '../types'

export function Sources({ sources, onChanged }: { sources: Source[]; onChanged: () => void }) {
  const [name, setName] = useState('')
  const [url, setUrl] = useState('')
  const [kind, setKind] = useState('rss')
  const [cfg, setCfg] = useState('')
  const [busy, setBusy] = useState(false)

  async function add(e: React.FormEvent) {
    e.preventDefault()
    if (!name.trim() || !url.trim()) { toast('Name and URL are required.'); return }
    let config: Record<string, unknown> = {}
    if (kind === 'json' && cfg.trim()) {
      try { config = JSON.parse(cfg) } catch { toast('Config must be valid JSON.'); return }
    }
    setBusy(true)
    try {
      await api.addSource(name.trim(), url.trim(), kind, config)
      toast('Source added.', 'ok')
      setName(''); setUrl(''); setCfg('')
      onChanged()
    } catch (err) { toast((err as Error).message) } finally { setBusy(false) }
  }

  async function refreshOne(n: string) {
    try { const r = await api.refreshOne(n); toast(`${n}: ${r.new} new item${r.new !== 1 ? 's' : ''}.`, 'ok'); onChanged() }
    catch (err) { toast((err as Error).message) }
  }

  async function del(n: string) {
    if (!confirm(`Delete source "${n}" and its items?`)) return
    try { await api.deleteSource(n); onChanged() } catch (err) { toast((err as Error).message) }
  }

  return (
    <>
      <form className="card pad" onSubmit={add}>
        <div className="add-source">
          <div className="field">
            <label className="label" htmlFor="s-name">Name</label>
            <input className="input" id="s-name" placeholder="hn" value={name} onChange={(e) => setName(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="s-url">Feed URL</label>
            <input className="input" id="s-url" placeholder="https://news.ycombinator.com/rss" inputMode="url"
                   value={url} onChange={(e) => setUrl(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="s-kind">Kind</label>
            <select className="select" id="s-kind" value={kind} onChange={(e) => setKind(e.target.value)}>
              <option value="rss">RSS / Atom</option>
              <option value="json">JSON</option>
            </select>
          </div>
          <button className="btn" type="submit" disabled={busy}>{Icon.plus} Add</button>
        </div>
        {kind === 'json' && (
          <div className="field" style={{ marginTop: 'var(--s3)' }}>
            <label className="label" htmlFor="s-cfg">JSON config (optional)</label>
            <input className="input mono" id="s-cfg" placeholder='{"items_key":"results","title_key":"name"}'
                   value={cfg} onChange={(e) => setCfg(e.target.value)} />
            <span className="hint">where to find the item list and fields in the JSON</span>
          </div>
        )}
      </form>

      <div className="card src-list" style={{ marginTop: 'var(--s3)' }}>
        {sources.length === 0 && <div className="src"><span className="subtle">No sources yet — add one above.</span></div>}
        {sources.map((s) => (
          <div className="src" key={s.name}>
            <div style={{ minWidth: 0 }}>
              <div className="nm">{s.name} <span className="kind">{s.kind}</span></div>
              <div className="u" title={s.url}>{s.url}</div>
            </div>
            <button className="btn ghost sm" onClick={() => refreshOne(s.name)} title="Refresh" aria-label={`Refresh ${s.name}`}>{Icon.refresh}</button>
            <button className="btn danger sm" onClick={() => del(s.name)} title="Delete" aria-label={`Delete ${s.name}`}>{Icon.trash}</button>
          </div>
        ))}
      </div>
    </>
  )
}
