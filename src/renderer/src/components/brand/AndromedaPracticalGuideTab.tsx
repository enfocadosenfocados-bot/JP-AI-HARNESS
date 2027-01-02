import React, { useEffect, useMemo, useState } from 'react'
import { BookOpen, Check, Copy, Download, ExternalLink, FileText, HelpCircle, Search, Sparkles, Terminal } from 'lucide-react'
import { bridgeFetch } from '@/lib/andromeda-bridge'
import { useAndromedaI18n } from '@/i18n/andromeda-i18n'

interface GuideExample {
  title: string
  command: string
  expected: string
}

interface GuideSection {
  id: string
  badge: string
  tabId: string
  title: string
  summary: string
  steps: string[]
  examples: GuideExample[]
  proTip: string
}

interface GuideFaq {
  q: string
  a: string
}

interface GuideTool {
  tool: string
  category: string
  desc: string
}

interface GuideSlash {
  command: string
  labelEs?: string
  labelEn?: string
  descEs?: string
  descEn?: string
  exampleEs?: string
  exampleEn?: string
}

interface GuideManualPayload {
  ok: boolean
  language: string
  ui: Record<string, string>
  sections: GuideSection[]
  faqs: GuideFaq[]
  slashCommands: GuideSlash[]
  tools: GuideTool[]
  toolsCount: number
  slashCount: number
  faqCount: number
  benchmarkComparison?: {
    title: string
    subtitle: string
    columns: string[]
    rows: string[][]
    note: string
  }
  markdown?: string
}

export function AndromedaPracticalGuideTab({
  onOpenTab
}: {
  onOpenTab?: (tabId: string) => void
}): React.JSX.Element {
  const { lang } = useAndromedaI18n()
  const [data, setData] = useState<GuideManualPayload | null>(null)
  const [loading, setLoading] = useState<boolean>(true)
  const [error, setError] = useState<string>('')
  const [query, setQuery] = useState<string>('')
  const [viewMode, setViewMode] = useState<'sections' | 'faq' | 'tools' | 'benchmark' | 'markdown'>('sections')
  const [activeSectionId, setActiveSectionId] = useState<string>('all')
  const [copiedKey, setCopiedKey] = useState<string>('')

  useEffect(() => {
    let cancelled = false
    setLoading(true)
    setError('')
    bridgeFetch(`/guide/manual?lang=${encodeURIComponent(lang)}`)
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`)
        return res.json() as Promise<GuideManualPayload>
      })
      .then((payload) => {
        if (!cancelled) {
          setData(payload)
          setLoading(false)
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : 'Failed to load practical guide')
          setLoading(false)
        }
      })
    return () => {
      cancelled = true
    }
  }, [lang])

  const ui = data?.ui ?? {
    title: 'ANDROMEDA OS Practical Guide',
    subtitle: 'Step-by-step handbook with real examples for all 55 tools and 9 slash commands',
    searchPlaceholder: 'Search module, /slash command, tool, or FAQ...',
    allSections: 'All sections',
    faqTab: 'FAQ (10)',
    toolsTab: '55 Tools',
    stepsLabel: 'Step-by-step workflow',
    examplesLabel: 'Real examples (copy & paste)',
    expectedLabel: 'Expected output',
    proTipLabel: 'Pro Tip',
    copy: 'Copy',
    copied: 'Copied!',
    openModule: 'Open module',
    downloadMd: 'Download Guide (.md)',
    fullViewToggle: 'Full Markdown',
    structuredViewToggle: 'Interactive',
    noResults: 'No results found.',
    slashBadge: '9 Power Slash Commands',
    faqTitle: 'FAQ & Troubleshooting',
    toolsTitle: '55 Tools Index'
  }

  const normalizedQuery = query.trim().toLowerCase()

  const filteredSections = useMemo(() => {
    const list = data?.sections ?? []
    return list.filter((sec) => {
      if (activeSectionId !== 'all' && sec.id !== activeSectionId) return false
      if (!normalizedQuery) return true
      const hay = [
        sec.title,
        sec.summary,
        sec.proTip,
        ...sec.steps,
        ...sec.examples.flatMap((e) => [e.title, e.command, e.expected])
      ]
        .join(' ')
        .toLowerCase()
      return hay.includes(normalizedQuery)
    })
  }, [data, activeSectionId, normalizedQuery])

  const filteredFaqs = useMemo(() => {
    const list = data?.faqs ?? []
    if (!normalizedQuery) return list
    return list.filter((f) => `${f.q} ${f.a}`.toLowerCase().includes(normalizedQuery))
  }, [data, normalizedQuery])

  const filteredTools = useMemo(() => {
    const list = data?.tools ?? []
    if (!normalizedQuery) return list
    return list.filter((t) => `${t.tool} ${t.category} ${t.desc}`.toLowerCase().includes(normalizedQuery))
  }, [data, normalizedQuery])

  const handleCopy = (key: string, text: string): void => {
    navigator.clipboard?.writeText(text).catch(() => undefined)
    setCopiedKey(key)
    window.setTimeout(() => {
      setCopiedKey((prev) => (prev === key ? '' : prev))
    }, 1800)
  }

  const handleDownload = (): void => {
    const md = data?.markdown
    if (!md) return
    const blob = new Blob([md], { type: 'text/markdown;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `ANDROMEDA-OS-Practical-Guide-${data.language || lang}.md`
    document.body.appendChild(a)
    a.click()
    a.remove()
    URL.revokeObjectURL(url)
  }

  return (
    <div className="space-y-4">
      {/* Header Banner */}
      <div className="rounded-xl border border-cyan-500/25 bg-gradient-to-r from-cyan-500/10 via-violet-500/10 to-emerald-500/10 p-4">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <div className="flex items-center gap-2">
              <BookOpen className="size-5 text-cyan-400" />
              <h3 className="text-base font-bold text-foreground">{ui.title}</h3>
              <span className="rounded-full border border-cyan-400/30 bg-cyan-500/15 px-2 py-0.5 text-[10px] font-bold uppercase text-cyan-300">
                {(data?.language || lang).toUpperCase()}
              </span>
            </div>
            <p className="mt-1 text-xs text-muted-foreground">{ui.subtitle}</p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => setViewMode(viewMode === 'markdown' ? 'sections' : 'markdown')}
              className="inline-flex items-center gap-1.5 rounded-lg border border-border/60 bg-background/70 px-2.5 py-1.5 text-xs font-medium text-foreground hover:bg-accent"
            >
              <FileText className="size-3.5 text-violet-400" />
              <span>{viewMode === 'markdown' ? ui.structuredViewToggle : ui.fullViewToggle}</span>
            </button>
            <button
              type="button"
              onClick={handleDownload}
              disabled={!data?.markdown}
              className="inline-flex items-center gap-1.5 rounded-lg bg-cyan-500/20 border border-cyan-400/40 px-2.5 py-1.5 text-xs font-semibold text-cyan-200 hover:bg-cyan-500/30 disabled:opacity-50"
            >
              <Download className="size-3.5" />
              <span>{ui.downloadMd}</span>
            </button>
          </div>
        </div>

        {/* Search + Mode Switcher */}
        <div className="mt-3 flex flex-wrap items-center gap-2">
          <div className="relative flex-1 min-w-[220px]">
            <Search className="pointer-events-none absolute left-2.5 top-2.5 size-3.5 text-muted-foreground" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder={ui.searchPlaceholder}
              className="w-full rounded-lg border border-border/60 bg-background/80 py-1.5 pl-8 pr-3 text-xs text-foreground placeholder:text-muted-foreground focus:border-cyan-400 focus:outline-none"
            />
          </div>
          <div className="flex items-center gap-1 rounded-lg border border-border/60 bg-background/60 p-0.5 text-xs">
            <button
              type="button"
              onClick={() => setViewMode('sections')}
              className={`rounded-md px-2.5 py-1 font-medium transition ${
                viewMode === 'sections' ? 'bg-cyan-500/20 text-cyan-300' : 'text-muted-foreground hover:text-foreground'
              }`}
            >
              {ui.allSections} ({data?.sections?.length ?? 12})
            </button>
            <button
              type="button"
              onClick={() => setViewMode('faq')}
              className={`inline-flex items-center gap-1 rounded-md px-2.5 py-1 font-medium transition ${
                viewMode === 'faq' ? 'bg-emerald-500/20 text-emerald-300' : 'text-muted-foreground hover:text-foreground'
              }`}
            >
              <HelpCircle className="size-3" />
              <span>{ui.faqTab}</span>
            </button>
            <button
              type="button"
              onClick={() => setViewMode('tools')}
              className={`inline-flex items-center gap-1 rounded-md px-2.5 py-1 font-medium transition ${
                viewMode === 'tools' ? 'bg-violet-500/20 text-violet-300' : 'text-muted-foreground hover:text-foreground'
              }`}
            >
              <Terminal className="size-3" />
              <span>{ui.toolsTab}</span>
            </button>
            <button
              type="button"
              onClick={() => setViewMode('benchmark')}
              className={`inline-flex items-center gap-1 rounded-md px-2.5 py-1 font-medium transition ${
                viewMode === 'benchmark' ? 'bg-amber-500/20 text-amber-300' : 'text-muted-foreground hover:text-foreground'
              }`}
            >
              <Sparkles className="size-3" />
              <span>{ui.benchmarkTab || 'Benchmark (6)'}</span>
            </button>
          </div>
        </div>
      </div>

      {loading ? (
        <div className="rounded-xl border border-border/50 bg-background/40 p-6 text-center text-xs text-muted-foreground">
          {lang === 'es' ? `Cargando Guía Práctica de ANDROMEDA OS (${lang.toUpperCase()})...` : `Loading ANDROMEDA OS Practical Guide (${lang.toUpperCase()})...`}
        </div>
      ) : error ? (
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-4 text-xs text-rose-300">
          {error}
        </div>
      ) : viewMode === 'benchmark' ? (
        <div className="space-y-3 rounded-xl border border-cyan-500/30 bg-[#0b1120] p-4 text-slate-100 shadow-lg">
          <div>
            <h4 className="text-sm font-bold text-white">
              {data?.benchmarkComparison?.title || 'Benchmark Comparison (6 Platforms)'}
            </h4>
            <p className="text-xs text-slate-300">
              {data?.benchmarkComparison?.subtitle || 'ANDROMEDA OS vs Grok Bot vs Meta Muse vs OpenClaw vs Orca vs Hermes'}
            </p>
          </div>
          <div className="overflow-x-auto rounded-lg border border-white/15 bg-[#070b14]">
            <table className="w-full min-w-[760px] border-collapse text-[11px]">
              <thead>
                <tr className="border-b border-cyan-500/25 bg-slate-900/80 text-left text-slate-300">
                  {(data?.benchmarkComparison?.columns || []).map((col, idx) => (
                    <th
                      key={col}
                      className={`px-2.5 py-2 font-bold ${idx === 1 ? 'bg-emerald-500/15 text-emerald-300' : ''}`}
                    >
                      {col}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {(data?.benchmarkComparison?.rows || [])
                  .filter((r) => !normalizedQuery || r.join(' ').toLowerCase().includes(normalizedQuery))
                  .map((row, ri) => (
                    <tr key={ri} className="border-b border-white/5 hover:bg-white/5">
                      {row.map((cell, ci) => (
                        <td
                          key={ci}
                          className={`px-2.5 py-2 align-top ${
                            ci === 0
                              ? 'font-semibold text-slate-100'
                              : ci === 1
                                ? 'bg-emerald-500/10 font-semibold text-emerald-300'
                                : 'text-slate-300'
                          }`}
                        >
                          {cell}
                        </td>
                      ))}
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
          {data?.benchmarkComparison?.note ? (
            <p className="text-[10.5px] text-slate-400">{data.benchmarkComparison.note}</p>
          ) : null}
        </div>
      ) : viewMode === 'markdown' ? (
        <div className="rounded-xl border border-border/60 bg-background/70 p-4">
          <pre className="max-h-[580px] overflow-auto whitespace-pre-wrap font-mono text-[11.5px] leading-relaxed text-foreground/90">
            {data?.markdown || ''}
          </pre>
        </div>
      ) : viewMode === 'faq' ? (
        <div className="space-y-2.5">
          <h4 className="text-sm font-bold text-foreground">{ui.faqTitle}</h4>
          {filteredFaqs.length === 0 ? (
            <p className="text-xs text-muted-foreground">{ui.noResults}</p>
          ) : (
            filteredFaqs.map((fq, i) => (
              <details
                key={i}
                open={i < 3}
                className="rounded-xl border border-border/60 bg-background/50 p-3.5 open:border-cyan-500/35"
              >
                <summary className="cursor-pointer text-xs font-semibold text-foreground">{fq.q}</summary>
                <p className="mt-2 text-xs leading-relaxed text-muted-foreground">{fq.a}</p>
              </details>
            ))
          )}
        </div>
      ) : viewMode === 'tools' ? (
        <div className="space-y-3">
          {/* 9 Slash Commands Strip */}
          {data?.slashCommands?.length ? (
            <div className="rounded-xl border border-violet-500/25 bg-violet-500/5 p-3">
              <div className="mb-2 flex items-center gap-1.5 text-xs font-bold text-violet-300">
                <Sparkles className="size-3.5" />
                <span>{ui.slashBadge}</span>
              </div>
              <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
                {data.slashCommands.map((sc) => {
                  const ex = (lang === 'es' ? sc.exampleEs : sc.exampleEn) || sc.command
                  const desc = (lang === 'es' ? sc.descEs : sc.descEn) || ''
                  return (
                    <div
                      key={sc.command}
                      className="rounded-lg border border-border/60 bg-background/70 p-2.5 text-xs"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <code className="font-bold text-cyan-300">{sc.command}</code>
                        <button
                          type="button"
                          onClick={() => handleCopy(`sc-${sc.command}`, ex)}
                          className="inline-flex items-center gap-1 rounded px-1.5 py-0.5 text-[10px] text-muted-foreground hover:bg-accent hover:text-foreground"
                        >
                          {copiedKey === `sc-${sc.command}` ? <Check className="size-3 text-emerald-400" /> : <Copy className="size-3" />}
                          <span>{copiedKey === `sc-${sc.command}` ? ui.copied : ui.copy}</span>
                        </button>
                      </div>
                      <p className="mt-1 text-[11px] text-muted-foreground">{desc}</p>
                    </div>
                  )
                })}
              </div>
            </div>
          ) : null}

          {/* 55 Tools Table */}
          <h4 className="text-sm font-bold text-foreground">
            {ui.toolsTitle} ({filteredTools.length})
          </h4>
          <div className="grid gap-2 sm:grid-cols-2">
            {filteredTools.map((tl, idx) => (
              <div key={tl.tool} className="rounded-lg border border-border/60 bg-background/50 p-2.5 text-xs">
                <div className="flex items-center justify-between gap-2">
                  <code className="font-semibold text-cyan-300">
                    {idx + 1}. {tl.tool}
                  </code>
                  <span className="rounded bg-muted px-1.5 py-0.5 text-[10px] text-muted-foreground">
                    {tl.category}
                  </span>
                </div>
                <p className="mt-1 text-[11px] text-muted-foreground">{tl.desc}</p>
              </div>
            ))}
          </div>
        </div>
      ) : (
        <div className="space-y-3">
          {/* Chapter Filter Pills */}
          <div className="flex flex-wrap gap-1.5">
            <button
              type="button"
              onClick={() => setActiveSectionId('all')}
              className={`rounded-full px-2.5 py-1 text-[11px] font-medium transition ${
                activeSectionId === 'all'
                  ? 'bg-cyan-500/20 text-cyan-200 border border-cyan-400/40'
                  : 'border border-border/60 bg-background/50 text-muted-foreground hover:text-foreground'
              }`}
            >
              {ui.allSections}
            </button>
            {(data?.sections ?? []).map((sec) => (
              <button
                key={sec.id}
                type="button"
                onClick={() => setActiveSectionId(sec.id)}
                className={`rounded-full px-2.5 py-1 text-[11px] font-medium transition ${
                  activeSectionId === sec.id
                    ? 'bg-cyan-500/20 text-cyan-200 border border-cyan-400/40'
                    : 'border border-border/60 bg-background/50 text-muted-foreground hover:text-foreground'
                }`}
              >
                {sec.badge}. {sec.title.split(':')[0].slice(0, 26)}
              </button>
            ))}
          </div>

          {filteredSections.length === 0 ? (
            <div className="rounded-xl border border-border/50 p-6 text-center text-xs text-muted-foreground">
              {ui.noResults}
            </div>
          ) : (
            <div className="space-y-3">
              {filteredSections.map((sec) => (
                <div
                  key={sec.id}
                  className="rounded-xl border border-border/60 bg-background/50 p-4 transition hover:border-cyan-500/35"
                >
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div>
                      <span className="inline-block rounded bg-cyan-500/15 px-1.5 py-0.5 text-[10px] font-bold text-cyan-300">
                        #{sec.badge}
                      </span>
                      <h4 className="mt-1 text-sm font-bold text-foreground">{sec.title}</h4>
                      <p className="mt-0.5 text-xs text-muted-foreground">{sec.summary}</p>
                    </div>
                    {onOpenTab && sec.tabId ? (
                      <button
                        type="button"
                        onClick={() => onOpenTab(sec.tabId)}
                        className="inline-flex items-center gap-1 rounded-lg border border-cyan-500/35 bg-cyan-500/10 px-2.5 py-1 text-[11px] font-semibold text-cyan-300 hover:bg-cyan-500/20"
                      >
                        <ExternalLink className="size-3" />
                        <span>{ui.openModule}</span>
                      </button>
                    ) : null}
                  </div>

                  {/* Steps */}
                  <div className="mt-3">
                    <div className="text-[11px] font-semibold uppercase tracking-wide text-muted-foreground">
                      {ui.stepsLabel}
                    </div>
                    <ol className="mt-1.5 list-decimal space-y-1 pl-4 text-xs text-foreground/90">
                      {sec.steps.map((st, idx) => (
                        <li key={idx}>{st}</li>
                      ))}
                    </ol>
                  </div>

                  {/* Examples */}
                  <div className="mt-3 space-y-2">
                    <div className="text-[11px] font-semibold uppercase tracking-wide text-muted-foreground">
                      {ui.examplesLabel}
                    </div>
                    {sec.examples.map((ex, idx) => {
                      const cKey = `${sec.id}-ex-${idx}`
                      return (
                        <div key={cKey} className="rounded-lg border border-border/60 bg-background/80 p-2.5 text-xs">
                          <div className="flex items-center justify-between gap-2">
                            <span className="font-semibold text-foreground">{ex.title}</span>
                            <button
                              type="button"
                              onClick={() => handleCopy(cKey, ex.command)}
                              className="inline-flex items-center gap-1 rounded border border-border/60 px-2 py-0.5 text-[10px] font-medium text-muted-foreground hover:bg-accent hover:text-foreground"
                            >
                              {copiedKey === cKey ? <Check className="size-3 text-emerald-400" /> : <Copy className="size-3" />}
                              <span>{copiedKey === cKey ? ui.copied : ui.copy}</span>
                            </button>
                          </div>
                          <pre className="mt-1.5 overflow-x-auto whitespace-pre-wrap rounded bg-muted/60 px-2.5 py-1.5 font-mono text-[11px] text-cyan-200">
                            {ex.command}
                          </pre>
                          <p className="mt-1.5 text-[11px] text-muted-foreground">
                            <strong className="text-emerald-300">{ui.expectedLabel}:</strong> {ex.expected}
                          </p>
                        </div>
                      )
                    })}
                  </div>

                  {/* Pro Tip */}
                  <div className="mt-3 rounded-lg border border-emerald-500/25 bg-emerald-500/5 px-3 py-2 text-[11px] text-emerald-200/90">
                    <strong>{ui.proTipLabel}:</strong> {sec.proTip}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
