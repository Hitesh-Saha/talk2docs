import DOMPurify from 'dompurify'
import hljs from 'highlight.js/lib/common'
import { Marked, Renderer, type Tokens } from 'marked'

const SAFE_URL_PROTOCOLS = new Set(['http:', 'https:', 'mailto:'])

const escapeHtml = (value: string): string =>
  value
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;')

const isSafeHref = (href: string | null | undefined): boolean => {
  if (!href) return false
  const trimmed = href.trim()
  if (trimmed.startsWith('#') || trimmed.startsWith('/')) return true
  try {
    const parsed = new URL(trimmed)
    return SAFE_URL_PROTOCOLS.has(parsed.protocol)
  } catch {
    return false
  }
}

const defaultRenderer = new Renderer()
const renderer = new Renderer()

renderer.code = ({ text, lang }: Tokens.Code): string => {
  const rawLang = (lang || '').trim().split(/\s+/)[0]?.toLowerCase() || ''
  const validLang = rawLang && hljs.getLanguage(rawLang) ? rawLang : ''

  let highlighted = ''
  try {
    if (validLang) {
      highlighted = hljs.highlight(text, { language: validLang, ignoreIllegals: true }).value
    } else if (text.trim()) {
      highlighted = hljs.highlightAuto(text).value
    } else {
      highlighted = escapeHtml(text)
    }
  } catch {
    highlighted = escapeHtml(text)
  }

  const displayLang = escapeHtml(validLang || rawLang || 'text')
  const langClass = validLang ? ` language-${escapeHtml(validLang)}` : ''

  return (
    `<div class="md-code-block">` +
    `<div class="md-code-header">` +
    `<span class="md-code-lang">${displayLang}</span>` +
    `<button type="button" class="md-copy-btn" aria-label="Copy code block">Copy</button>` +
    `</div>` +
    `<pre><code class="hljs${langClass}">${highlighted}</code></pre>` +
    `</div>`
  )
}

renderer.table = function (token: Tokens.Table): string {
  const tableHtml = defaultRenderer.table.call(this, token)
  return `<div class="md-table-wrap">${tableHtml}</div>`
}

renderer.link = function ({ href, title, tokens }: Tokens.Link): string {
  const inner = this.parser.parseInline(tokens)
  if (!isSafeHref(href)) {
    return inner
  }
  const titleAttr = title ? ` title="${escapeHtml(title)}"` : ''
  return `<a href="${escapeHtml(href!)}" target="_blank" rel="noopener noreferrer"${titleAttr}>${inner}</a>`
}

const markedInstance = new Marked({
  gfm: true,
  breaks: true,
  renderer,
})

const SANITIZE_CONFIG = {
  ALLOWED_TAGS: [
    'p', 'br', 'strong', 'b', 'em', 'i', 'del', 's', 'code', 'pre',
    'blockquote', 'ul', 'ol', 'li', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
    'hr', 'a', 'table', 'thead', 'tbody', 'tr', 'th', 'td',
    'div', 'span', 'button',
  ],
  ALLOWED_ATTR: ['href', 'target', 'rel', 'class', 'type', 'title', 'aria-label'],
  ALLOW_DATA_ATTR: false,
}

/** Parse GitHub-flavored Markdown with syntax highlighting and sanitize the resulting HTML. */
export const renderMarkdown = (source: string): string => {
  if (!source) return ''
  const rawHtml = markedInstance.parse(source, { async: false }) as string
  return DOMPurify.sanitize(rawHtml, SANITIZE_CONFIG)
}
