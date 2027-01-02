import React, { useEffect, useMemo, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import {
  Check,
  ChevronDown,
  Cpu,
  Download,
  RefreshCw,
  Search,
  Sparkles,
  X
} from 'lucide-react'

export type UnifiedModelItem = {
  id: string
  label: string
  shortLabel?: string
  provider: string
  group?: string
  category?: string
  cost?: string
  available: boolean
  installed?: boolean
  connected?: boolean
  uncensored?: boolean
  downloadable?: boolean
}

type FilterKey = 'all' | 'connected' | 'uncensored' | 'cli' | 'ollama' | 'free' | 'api'

const GROUP_TITLES: Record<string, string> = {
  auto: 'Router Inteligente',
  codex: 'Codex CLI (Conectado)',
  claude: 'Claude Code CLI (Conectado)',
  'ollama-uncensored': 'Ollama Uncensored ($0 · Local)',
  ollama: 'Ollama Local ($0)',
  opencode: 'OpenCode CLI (Free & Conectados)',
  antigravity: 'Antigravity CLI',
  vllm: 'vLLM Servidor Remoto',
  freellmapi: 'FreeLLMAPI ($0 · 0 MB)',
  'cloud-api': 'APIs Cloud',
  downloadable: 'Uncensored / OpenModel para descargar'
}

const GROUP_ORDER = [
  'auto',
  'codex',
  'claude',
  'ollama-uncensored',
  'ollama',
  'opencode',
  'antigravity',
  'vllm',
  'freellmapi',
  'cloud-api',
  'downloadable'
]

function tagForModel(m: UnifiedModelItem): { text: string; cls: string } {
  if (m.downloadable) return { text: 'Instalar', cls: 'border-amber-400/40 bg-amber-500/15 text-amber-200' }
  if (m.uncensored) return { text: 'Uncensored', cls: 'border-rose-400/45 bg-rose-500/20 text-rose-200' }
  if (m.provider === 'codex') return { text: 'Codex', cls: 'border-emerald-400/40 bg-emerald-500/15 text-emerald-200' }
  if (m.provider === 'claude') return { text: 'Claude', cls: 'border-orange-400/40 bg-orange-500/15 text-orange-200' }
  if (m.provider === 'antigravity') return { text: 'Antigravity', cls: 'border-sky-400/40 bg-sky-500/15 text-sky-200' }
  if (m.provider === 'ollama') return { text: 'Ollama $0', cls: 'border-teal-400/40 bg-teal-500/15 text-teal-200' }
  if (m.provider === 'opencode' || m.provider === 'freellmapi') return { text: 'Free $0', cls: 'border-cyan-400/40 bg-cyan-500/15 text-cyan-200' }
  if (m.provider === 'vllm') return { text: 'vLLM', cls: 'border-violet-400/40 bg-violet-500/15 text-violet-200' }
  if (m.provider === 'auto') return { text: 'Auto', cls: 'border-cyan-400/40 bg-cyan-500/15 text-cyan-200' }
  return { text: m.available ? 'API' : 'Key req.', cls: m.available ? 'border-indigo-400/40 bg-indigo-500/15 text-indigo-200' : 'border-white/15 bg-white/5 text-slate-400' }
}

export function AndromedaModelPicker({
  models,
  value,
  onSelect,
  onRefresh,
  onInstallInOpenModel
}: {
  models: UnifiedModelItem[]
  value: string
  onSelect: (modelId: string) => void
  onRefresh: () => Promise<void> | void
  onInstallInOpenModel: (modelId: string) => void
}): React.JSX.Element {
  const [open, setOpen] = useState(false)
  const [search, setSearch] = useState('')
  const [filter, setFilter] = useState<FilterKey>('all')
  const [refreshing, setRefreshing] = useState(false)
  const triggerRef = useRef<HTMLButtonElement>(null)
  const searchRef = useRef<HTMLInputElement>(null)
  const [pos, setPos] = useState<{ top: number; right: number }>({ top: 56, right: 24 })

  const activeModel = useMemo(
    () => models.find((m) => m.id === value) ?? models[0] ?? { id: value || 'auto', label: value || 'Auto', provider: 'auto', available: true },
    [models, value]
  )

  useEffect(() => {
    if (!open) return
    const rect = triggerRef.current?.getBoundingClientRect()
    if (rect) {
      setPos({
        top: Math.min(window.innerHeight - 160, Math.round(rect.bottom + 6)),
        right: Math.max(12, Math.round(window.innerWidth - rect.right))
      })
    }
    const t = window.setTimeout(() => searchRef.current?.focus(), 40)
    const onKey = (ev: KeyboardEvent): void => {
      if (ev.key === 'Escape') setOpen(false)
    }
    window.addEventListener('keydown', onKey)
    return () => {
      window.clearTimeout(t)
      window.removeEventListener('keydown', onKey)
    }
  }, [open])

  const counts = useMemo(() => ({
    all: models.length,
    connected: models.filter((m) => m.connected || (m.available && !m.downloadable)).length,
    uncensored: models.filter((m) => m.uncensored).length,
    cli: models.filter((m) => m.provider === 'codex' || m.provider === 'claude' || m.provider === 'antigravity').length,
    ollama: models.filter((m) => m.provider === 'ollama').length,
    free: models.filter((m) => m.provider === 'freellmapi' || (m.provider === 'opencode' && (m.id.endsWith('-free') || m.id === 'opencode/big-pickle')) || (m.cost || '').includes('$0')).length,
    api: models.filter((m) => m.group === 'cloud-api' || m.provider === 'vllm').length
  }), [models])

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase()
    return models.filter((m) => {
      if (filter === 'connected' && !(m.connected || (m.available && !m.downloadable))) return false
      if (filter === 'uncensored' && !m.uncensored) return false
      if (filter === 'cli' && !(m.provider === 'codex' || m.provider === 'claude' || m.provider === 'antigravity')) return false
      if (filter === 'ollama' && m.provider !== 'ollama') return false
      if (filter === 'free' && !(m.provider === 'freellmapi' || (m.provider === 'opencode' && (m.id.endsWith('-free') || m.id === 'opencode/big-pickle')) || (m.cost || '').includes('$0'))) return false
      if (filter === 'api' && !(m.group === 'cloud-api' || m.provider === 'vllm')) return false
      if (!q) return true
      return (
        m.id.toLowerCase().includes(q) ||
        m.label.toLowerCase().includes(q) ||
        (m.shortLabel || '').toLowerCase().includes(q) ||
        (m.provider || '').toLowerCase().includes(q) ||
        (m.category || '').toLowerCase().includes(q) ||
        (m.uncensored && 'uncensored abliterated sin censura'.includes(q))
      )
    })
  }, [models, search, filter])

  const grouped = useMemo(() => {
    const map = new Map<string, UnifiedModelItem[]>()
    for (const m of filtered) {
      const key = m.group || (m.downloadable ? 'downloadable' : 'cloud-api')
      const arr = map.get(key) ?? []
      arr.push(m)
      map.set(key, arr)
    }
    const keys = [...GROUP_ORDER.filter((k) => map.has(k)), ...[...map.keys()].filter((k) => !GROUP_ORDER.includes(k))]
    return keys.map((k) => ({ key: k, title: GROUP_TITLES[k] || k, items: map.get(k) || [] }))
  }, [filtered])

  const handleRefresh = async (): Promise<void> => {
    if (refreshing) return
    setRefreshing(true)
    try {
      await onRefresh()
    } finally {
      setRefreshing(false)
    }
  }

  const activeTag = tagForModel(activeModel)

  return (
    <>
      <button
        ref={triggerRef}
        type="button"
        data-andromeda-model-picker="true"
        onClick={() => setOpen((v) => !v)}
        title={`Modelo activo: ${activeModel.id}`}
        className="inline-flex max-w-[330px] items-center gap-1.5 rounded-md border border-cyan-500/40 bg-[#090d16] px-2.5 py-1 text-[11px] text-cyan-100 transition hover:border-emerald-400/60 hover:bg-[#0d1424]"
      >
        <span
          className={`size-2 shrink-0 rounded-full ${
            activeModel.connected || activeModel.available ? 'bg-emerald-400' : 'bg-amber-400'
          }`}
        />
        <span className="truncate font-medium">{activeModel.shortLabel || activeModel.label}</span>
        <span className={`hidden shrink-0 rounded border px-1 py-0.2 text-[9px] font-bold sm:inline ${activeTag.cls}`}>
          {activeTag.text}
        </span>
        <ChevronDown className="size-3.5 shrink-0 text-slate-400" />
      </button>

      {open
        ? createPortal(
            <div
              className="dark andromeda-dark-scope fixed inset-0 z-[100000]"
              onClick={(e) => {
                if (e.target === e.currentTarget) setOpen(false)
              }}
            >
              <div
                data-andromeda-model-popover="true"
                style={{ top: pos.top, right: pos.right }}
                className="fixed flex max-h-[72vh] w-[460px] max-w-[94vw] flex-col overflow-hidden rounded-xl border border-cyan-500/40 bg-[#090f1d] text-slate-100 shadow-2xl"
              >
                {/* Header + Search */}
                <div className="border-b border-white/10 bg-[#0c1426] p-2.5">
                  <div className="mb-2 flex items-center justify-between gap-2">
                    <div className="flex items-center gap-1.5 text-xs font-bold text-white">
                      <Cpu className="size-3.5 text-cyan-300" />
                      <span>Modelos Conectados y Uncensored ({models.length})</span>
                    </div>
                    <div className="flex items-center gap-1">
                      <button
                        type="button"
                        onClick={() => void handleRefresh()}
                        className="inline-flex items-center gap-1 rounded border border-white/15 bg-white/5 px-2 py-0.5 text-[10px] font-medium text-slate-200 hover:bg-white/10"
                        title="Refrescar lista de modelos conectados"
                      >
                        <RefreshCw className={`size-3 ${refreshing ? 'animate-spin' : ''}`} />
                        Actualizar
                      </button>
                      <button
                        type="button"
                        onClick={() => setOpen(false)}
                        className="rounded p-1 text-slate-400 hover:bg-white/10 hover:text-white"
                        aria-label="Cerrar selector de modelos"
                      >
                        <X className="size-3.5" />
                      </button>
                    </div>
                  </div>
                  <div className="relative mb-2">
                    <Search className="pointer-events-none absolute left-2.5 top-1/2 size-3.5 -translate-y-1/2 text-slate-400" />
                    <input
                      ref={searchRef}
                      value={search}
                      onChange={(e) => setSearch(e.target.value)}
                      placeholder="Buscar: Codex, GPT-6, Claude, Uncensored, Ollama, OpenCode, API..."
                      className="w-full rounded-md border border-white/15 bg-[#060a12] py-1.5 pl-8 pr-2.5 text-[11px] text-white outline-none focus:border-cyan-400"
                    />
                  </div>
                  {/* Quick filter tabs */}
                  <div className="flex flex-wrap gap-1">
                    {(
                      [
                        ['all', `Todos (${counts.all})`],
                        ['connected', `Conectados (${counts.connected})`],
                        ['uncensored', `Uncensored (${counts.uncensored})`],
                        ['cli', `Codex/Claude (${counts.cli})`],
                        ['ollama', `Ollama (${counts.ollama})`],
                        ['free', `Gratis ($0) (${counts.free})`],
                        ['api', `APIs (${counts.api})`]
                      ] as Array<[FilterKey, string]>
                    ).map(([key, label]) => (
                      <button
                        key={key}
                        type="button"
                        data-model-filter={key}
                        onClick={() => setFilter(key)}
                        className={`rounded-md border px-2 py-0.5 text-[10px] font-semibold transition ${
                          filter === key
                            ? key === 'uncensored'
                              ? 'border-rose-400/70 bg-rose-500/25 text-rose-100'
                              : 'border-cyan-400/70 bg-cyan-500/25 text-cyan-100'
                            : 'border-white/10 bg-white/5 text-slate-300 hover:bg-white/10'
                        }`}
                      >
                        {label}
                      </button>
                    ))}
                  </div>
                </div>

                {/* Grouped list */}
                <div className="flex-1 space-y-2.5 overflow-y-auto p-2.5 text-[11px]">
                  {grouped.length === 0 ? (
                    <div className="py-8 text-center text-slate-400">
                      No hay modelos que coincidan con tu filtro.
                    </div>
                  ) : (
                    grouped.map((g) => (
                      <div key={g.key}>
                        <div className="mb-1 flex items-center justify-between px-1 text-[9.5px] font-bold uppercase tracking-wider text-slate-400">
                          <span>{g.title}</span>
                          <span>{g.items.length}</span>
                        </div>
                        <div className="space-y-1">
                          {g.items.map((m) => {
                            const selected = m.id === value
                            const tag = tagForModel(m)
                            return (
                              <button
                                key={m.id}
                                type="button"
                                data-model-option={m.id}
                                data-model-uncensored={m.uncensored ? 'true' : 'false'}
                                onClick={() => {
                                  if (m.downloadable) {
                                    setOpen(false)
                                    onInstallInOpenModel(m.id)
                                    return
                                  }
                                  onSelect(m.id)
                                  setOpen(false)
                                }}
                                className={`flex w-full items-center justify-between gap-2 rounded-lg border px-2.5 py-1.5 text-left transition ${
                                  selected
                                    ? 'border-emerald-400/70 bg-emerald-500/20 text-white'
                                    : m.downloadable
                                      ? 'border-amber-500/25 bg-amber-950/20 text-amber-100 hover:bg-amber-900/30'
                                      : m.available || m.connected
                                        ? 'border-white/5 bg-[#0e1526] text-slate-100 hover:border-cyan-400/45 hover:bg-[#131d35]'
                                        : 'border-white/5 bg-[#0a0f1a] text-slate-400 hover:border-white/15 hover:text-slate-200'
                                }`}
                              >
                                <div className="flex min-w-0 flex-1 items-center gap-2">
                                  <span
                                    className={`size-1.5 shrink-0 rounded-full ${
                                      m.downloadable
                                        ? 'bg-amber-400'
                                        : m.connected || m.available
                                          ? 'bg-emerald-400'
                                          : 'bg-slate-600'
                                    }`}
                                  />
                                  <div className="min-w-0 flex-1">
                                    <div className="truncate font-medium">
                                      {m.label}
                                    </div>
                                    <div className="truncate font-mono text-[9.5px] text-slate-400">
                                      {m.id}
                                      {m.cost ? ` · ${m.cost}` : ''}
                                    </div>
                                  </div>
                                </div>
                                <div className="flex shrink-0 items-center gap-1.5">
                                  <span className={`rounded border px-1.5 py-0.5 text-[9px] font-bold ${tag.cls}`}>
                                    {tag.text}
                                  </span>
                                  {m.downloadable ? (
                                    <Download className="size-3.5 text-amber-300" />
                                  ) : selected ? (
                                    <Check className="size-3.5 text-emerald-400" />
                                  ) : m.id === 'auto' ? (
                                    <Sparkles className="size-3 text-cyan-300" />
                                  ) : null}
                                </div>
                              </button>
                            )
                          })}
                        </div>
                      </div>
                    ))
                  )}
                </div>

                {/* Footer */}
                <div className="flex items-center justify-between border-t border-white/10 bg-[#060a12] px-3 py-1.5 text-[9.5px] text-slate-400">
                  <span>Mostrando {filtered.length} de {models.length} modelos</span>
                  <button
                    type="button"
                    onClick={() => {
                      setOpen(false)
                      onInstallInOpenModel('')
                    }}
                    className="font-semibold text-cyan-300 hover:text-cyan-200"
                  >
                    Abrir OpenModel & Ollama →
                  </button>
                </div>
              </div>
            </div>,
            document.body
          )
        : null}
    </>
  )
}
