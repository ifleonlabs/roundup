import { Icon } from '../icons'
import type { Item } from '../types'

function stripHtml(s: string): string {
  const d = document.createElement('div')
  d.innerHTML = s
  return (d.textContent || '').trim()
}

export function Items({ items }: { items: Item[] }) {
  if (!items.length) {
    return (
      <div className="card empty">
        <svg viewBox="0 0 24 24"><path d="M4 11a9 9 0 0 1 9 9M4 4a16 16 0 0 1 16 16" /><circle cx="5" cy="19" r="1" /></svg>
        <p>No items yet.</p>
        <p className="subtle">Add a source above and hit “Refresh all”.</p>
      </div>
    )
  }
  return (
    <div className="items">
      {items.map((i) => (
        <div className="card item" key={`${i.source}:${i.guid}`}>
          <div className="top">
            <span className="chip">{i.source}</span>
            {i.published && <span className="subtle" style={{ fontSize: 12 }}>{i.published}</span>}
          </div>
          <div className="ttl">
            {i.url
              ? <a href={i.url} target="_blank" rel="noreferrer">{i.title} {Icon.external}</a>
              : i.title}
          </div>
          {i.summary && <div className="sum">{stripHtml(i.summary)}</div>}
        </div>
      ))}
    </div>
  )
}
