import React from 'react'

/**
 * Clean, safe, zero-dependency Markdown renderer for Notice bodies.
 * Supports headings, bold, italic, inline code, code blocks, blockquotes,
 * bullet lists, numbered lists, tables, links, horizontal rules, and paragraphs.
 */
export default function MarkdownRenderer({ content, className = '' }) {
  if (!content) return null

  const parseInline = (text) => {
    if (!text) return null
    // Match inline elements: code, bold, italic, strike, link, image
    const tokens = []
    let remaining = text
    let key = 0

    while (remaining) {
      // 1. Inline code: `code`
      let match = remaining.match(/^`([^`]+)`/)
      if (match) {
        tokens.push(
          <code key={key++} className="px-1.5 py-0.5 rounded bg-muted text-foreground text-xs font-mono">
            {match[1]}
          </code>
        )
        remaining = remaining.slice(match[0].length)
        continue
      }

      // 2. Bold: **text** or __text__
      match = remaining.match(/^\*\*([^*]+)\*\*/) || remaining.match(/^__([^_]+)__/)
      if (match) {
        tokens.push(<strong key={key++} className="font-semibold text-foreground">{parseInline(match[1])}</strong>)
        remaining = remaining.slice(match[0].length)
        continue
      }

      // 3. Italic: *text* or _text_
      match = remaining.match(/^\*([^*]+)\*/) || remaining.match(/^_([^_]+)_/)
      if (match) {
        tokens.push(<em key={key++} className="italic text-foreground">{parseInline(match[1])}</em>)
        remaining = remaining.slice(match[0].length)
        continue
      }

      // 4. Strikethrough: ~~text~~
      match = remaining.match(/^~~([^~]+)~~/)
      if (match) {
        tokens.push(<del key={key++} className="line-through text-muted-foreground">{parseInline(match[1])}</del>)
        remaining = remaining.slice(match[0].length)
        continue
      }

      // 5. Links: [text](url)
      match = remaining.match(/^\[([^\]]+)\]\(([^)]+)\)/)
      if (match) {
        const url = match[2].trim()
        const isSafe = /^https?:\/\//i.test(url) || /^mailto:/i.test(url) || url.startsWith('/')
        tokens.push(
          <a
            key={key++}
            href={isSafe ? url : '#'}
            target={url.startsWith('/') ? undefined : '_blank'}
            rel="noopener noreferrer"
            className="text-primary hover:text-primary underline font-medium"
          >
            {match[1]}
          </a>
        )
        remaining = remaining.slice(match[0].length)
        continue
      }

      // Plain text character
      const nextSpecial = remaining.search(/[`*_~[]/)
      if (nextSpecial === -1) {
        tokens.push(remaining)
        break
      } else if (nextSpecial === 0) {
        tokens.push(remaining[0])
        remaining = remaining.slice(1)
      } else {
        tokens.push(remaining.slice(0, nextSpecial))
        remaining = remaining.slice(nextSpecial)
      }
    }

    return tokens
  }

  // Split lines and parse blocks
  const lines = content.replace(/\r\n/g, '\n').split('\n')
  const blocks = []
  let i = 0

  while (i < lines.length) {
    const line = lines[i]

    // 1. Code blocks: ```
    if (line.trim().startsWith('```')) {
      const codeLines = []
      i++
      while (i < lines.length && !lines[i].trim().startsWith('```')) {
        codeLines.push(lines[i])
        i++
      }
      i++ // Skip closing ```
      blocks.push(
        <pre key={blocks.length} className="p-3 my-3 bg-slate-900 text-slate-100 rounded-xl text-xs font-mono overflow-x-auto">
          <code>{codeLines.join('\n')}</code>
        </pre>
      )
      continue
    }

    // 2. Horizontal rule: --- or ***
    if (/^(---|___|\*\*\*)\s*$/.test(line.trim())) {
      blocks.push(<hr key={blocks.length} className="my-4 border-border" />)
      i++
      continue
    }

    // 3. Headings: #, ##, ###, ####, #####, ######
    const headingMatch = line.match(/^(#{1,6})\s+(.+)$/)
    if (headingMatch) {
      const level = headingMatch[1].length
      const text = headingMatch[2]
      const headingClasses = {
        1: 'text-xl font-bold text-foreground mt-4 mb-2',
        2: 'text-lg font-bold text-foreground mt-3 mb-1.5',
        3: 'text-base font-bold text-foreground mt-2.5 mb-1',
        4: 'text-sm font-bold text-foreground mt-2 mb-1',
        5: 'text-xs font-bold text-foreground mt-2 mb-1',
        6: 'text-xs font-semibold text-foreground mt-2 mb-1',
      }
      const Tag = `h${level}`
      blocks.push(
        <Tag key={blocks.length} className={headingClasses[level]}>
          {parseInline(text)}
        </Tag>
      )
      i++
      continue
    }

    // 4. Blockquotes: > text
    if (line.trim().startsWith('>')) {
      const quoteLines = []
      while (i < lines.length && lines[i].trim().startsWith('>')) {
        quoteLines.push(lines[i].replace(/^>\s?/, ''))
        i++
      }
      blocks.push(
        <blockquote key={blocks.length} className="border-l-4 border-indigo-400 pl-3 my-2 text-muted-foreground italic text-sm">
          {quoteLines.map((ql, idx) => (
            <p key={idx}>{parseInline(ql)}</p>
          ))}
        </blockquote>
      )
      continue
    }

    // 5. Unordered lists: - or *
    if (/^\s*[-*]\s+/.test(line)) {
      const items = []
      while (i < lines.length && /^\s*[-*]\s+/.test(lines[i])) {
        items.push(lines[i].replace(/^\s*[-*]\s+/, ''))
        i++
      }
      blocks.push(
        <ul key={blocks.length} className="list-disc list-inside my-2 space-y-1 text-sm text-foreground">
          {items.map((item, idx) => (
            <li key={idx} className="leading-relaxed">{parseInline(item)}</li>
          ))}
        </ul>
      )
      continue
    }

    // 6. Ordered lists: 1. 2.
    if (/^\s*\d+\.\s+/.test(line)) {
      const items = []
      while (i < lines.length && /^\s*\d+\.\s+/.test(lines[i])) {
        items.push(lines[i].replace(/^\s*\d+\.\s+/, ''))
        i++
      }
      blocks.push(
        <ol key={blocks.length} className="list-decimal list-inside my-2 space-y-1 text-sm text-foreground">
          {items.map((item, idx) => (
            <li key={idx} className="leading-relaxed">{parseInline(item)}</li>
          ))}
        </ol>
      )
      continue
    }

    // 7. Table: | col | col |
    if (line.trim().startsWith('|') && line.trim().endsWith('|')) {
      const tableRows = []
      while (i < lines.length && lines[i].trim().startsWith('|') && lines[i].trim().endsWith('|')) {
        const row = lines[i].split('|').slice(1, -1).map(c => c.trim())
        tableRows.push(row)
        i++
      }
      // Check if row 1 is separator
      const hasSep = tableRows.length > 1 && tableRows[1].every(c => /^:?-+:?$/.test(c))
      const headers = hasSep ? tableRows[0] : []
      const body = hasSep ? tableRows.slice(2) : tableRows

      blocks.push(
        <div key={blocks.length} className="my-3 overflow-x-auto rounded-xl border border-border">
          <table className="min-w-full divide-y divide-slate-200 text-xs">
            {headers.length > 0 && (
              <thead className="bg-muted/50 font-semibold text-foreground">
                <tr>
                  {headers.map((h, hIdx) => (
                    <th key={hIdx} className="px-3 py-2 text-left">{parseInline(h)}</th>
                  ))}
                </tr>
              </thead>
            )}
            <tbody className="divide-y divide-slate-100 bg-background">
              {body.map((r, rIdx) => (
                <tr key={rIdx}>
                  {r.map((cell, cIdx) => (
                    <td key={cIdx} className="px-3 py-2 text-muted-foreground">{parseInline(cell)}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )
      continue
    }

    // 8. Empty lines
    if (!line.trim()) {
      i++
      continue
    }

    // 9. Paragraph
    const paraLines = []
    while (
      i < lines.length &&
      lines[i].trim() &&
      !lines[i].trim().startsWith('#') &&
      !lines[i].trim().startsWith('```') &&
      !lines[i].trim().startsWith('>') &&
      !/^\s*[-*]\s+/.test(lines[i]) &&
      !/^\s*\d+\.\s+/.test(lines[i]) &&
      !lines[i].trim().startsWith('|')
    ) {
      paraLines.push(lines[i])
      i++
    }

    blocks.push(
      <p key={blocks.length} className="my-2 text-sm text-foreground leading-relaxed">
        {parseInline(paraLines.join(' '))}
      </p>
    )
  }

  return <div className={`prose-sm max-w-none ${className}`}>{blocks}</div>
}
