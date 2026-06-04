import { useState } from 'react'
import { api } from '../api'
import { Icon } from '../icons'
import { toast } from '../toast'
import type { DigestResult } from '../types'

export function Digest() {
  const [result, setResult] = useState<DigestResult | null>(null)
  const [webhook, setWebhook] = useState('')
  const [busy, setBusy] = useState(false)

  async function build() {
    setBusy(true)
    try {
      const r = await api.digest(20, webhook.trim() || undefined)
      setResult(r)
      if (webhook.trim()) toast('Digest sent to webhook.', 'ok')
    } catch (e) { toast((e as Error).message) } finally { setBusy(false) }
  }

  return (
    <div className="card pad">
      <div className="between">
        <h2 style={{ fontSize: 16 }}>Build a digest</h2>
        <button className="btn" onClick={build} disabled={busy}>
          {Icon.digest} {busy ? 'Building…' : 'Build digest'}
        </button>
      </div>
      <div className="field" style={{ marginTop: 'var(--s3)' }}>
        <label className="label" htmlFor="d-hook">Send to webhook (optional)</label>
        <input className="input" id="d-hook" placeholder="https://hooks.slack.com/…" inputMode="url"
               value={webhook} onChange={(e) => setWebhook(e.target.value)} />
        <span className="hint">leave blank to just preview the digest below</span>
      </div>
      {result && (
        <>
          <div className="subtle" style={{ marginTop: 'var(--s4)', fontWeight: 600, color: 'var(--fg)' }}>{result.title}</div>
          <div className="digest-body">{result.body}</div>
        </>
      )}
    </div>
  )
}
