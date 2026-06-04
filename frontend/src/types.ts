export interface Source {
  name: string
  url: string
  kind: string
}

export interface Item {
  source: string
  title: string
  url: string
  summary: string
  published: string
  guid: string
}

export interface Status {
  sources: number
  items: number
}

export interface DigestResult {
  title: string
  body: string
  count: number
}
