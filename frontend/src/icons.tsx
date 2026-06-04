/** Inline stroke icons (Heroicons-style) — no emoji, themeable via currentColor. */
import type { ReactNode } from 'react'

const svg = (children: ReactNode) => (
  <svg className="icon" viewBox="0 0 24 24" aria-hidden="true">{children}</svg>
)

export const Icon = {
  plus: svg(<path d="M12 5v14M5 12h14" />),
  trash: svg(<path d="M3 6h18M8 6V4h8v2M19 6l-1 14H6L5 6" />),
  refresh: svg(<><path d="M21 2v6h-6M3 12a9 9 0 0 1 15-6.7L21 8" /><path d="M3 22v-6h6M21 12a9 9 0 0 1-15 6.7L3 16" /></>),
  rss: svg(<><path d="M4 11a9 9 0 0 1 9 9M4 4a16 16 0 0 1 16 16" /><circle cx="5" cy="19" r="1" /></>),
  digest: svg(<><path d="M4 6h16M4 12h16M4 18h10" /></>),
  external: svg(<><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6" /><path d="M15 3h6v6M10 14 21 3" /></>),
}
