import { useCallback, useEffect, useState } from 'react'
import { api } from './api'
import { Sources } from './components/Sources'
import { Items } from './components/Items'
import { Digest } from './components/Digest'
import { Icon } from './icons'
import { Toasts, toast } from './toast'
import type { Item, Source, Status } from './types'

export default function App() {
  const [sources, setSources] = useState<Source[] | null>(null)
  const [items, setItems] = useState<Item[] | null>(null)
  const [status, setStatus] = useState<Status | null>(null)
  const [refreshing, setRefreshing] = useState(false)

  const load = useCallback(async () => {
    try {
      const [s, i, st] = await Promise.all([api.sources(), api.items(40), api.status()])
      setSources(s); setItems(i); setStatus(st)
    } catch (e) { toast((e as Error).message) }
  }, [])

  useEffect(() => { load() }, [load])

  async function refreshAll() {
    setRefreshing(true)
    try {
      const res = await api.refreshAll()
      const total = Object.values(res).reduce((a, b) => a + (b > 0 ? b : 0), 0)
      const failed = Object.values(res).filter((n) => n < 0).length
      toast(`Refreshed: ${total} new item${total !== 1 ? 's' : ''}${failed ? `, ${failed} source failed` : ''}.`, failed ? 'error' : 'ok')
      load()
    } catch (e) { toast((e as Error).message) } finally { setRefreshing(false) }
  }

  return (
    <>
      <nav className="nav">
        <span className="brand"><span className="dot" aria-hidden="true" />roundup</span>
        {status && <div className="who">{status.sources} sources · {status.items} items</div>}
      </nav>
      <main>
        <div className="between">
          <h1 style={{ fontSize: 24 }}>Sources</h1>
          <button className="btn ghost" onClick={refreshAll} disabled={refreshing || !(sources && sources.length)}>
            <span className={refreshing ? 'spin' : ''} style={{ display: 'inline-flex' }}>{Icon.refresh}</span> Refresh all
          </button>
        </div>

        <div style={{ marginTop: 'var(--s4)' }}>
          {sources === null ? <div className="skeleton" /> : <Sources sources={sources} onChanged={load} />}
        </div>

        <div className="section-title">Latest items</div>
        {items === null ? <div className="skeleton" /> : <Items items={items} />}

        <div className="section-title">Digest</div>
        <Digest />
      </main>
      <Toasts />
    </>
  )
}
