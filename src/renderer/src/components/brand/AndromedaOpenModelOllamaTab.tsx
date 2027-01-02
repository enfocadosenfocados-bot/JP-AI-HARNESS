import React, { useCallback, useEffect, useState } from 'react'
import {
  Check,
  Cpu,
  Database,
  Download,
  ExternalLink,
  Flame,
  HardDrive,
  Loader2,
  MemoryStick,
  RefreshCw,
  Send,
  Sparkles,
  Trash2,
  Zap
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { bridgeFetch } from '@/lib/andromeda-bridge'

type Compatibility = {
  status: 'recommended' | 'tight' | 'incompatible' | 'cloud-api'
  reason: string
}

type PullJob = {
  model: string
  status: string
  percent: number
  completedMb: number
  totalMb: number
  done: boolean
  error?: string | null
}

type OpenModelEntry = {
  id: string
  ollamaName: string
  label: string
  provider: string
  kind: 'router' | 'cloud-free' | 'cloud-api' | 'vllm' | 'ollama'
  category: string
  sizeGb: number
  sizeLabel: string
  minRamGb: number
  recRamGb: number
  uncensored: boolean
  cost: string
  tag: string
  description: string
  installed: boolean
  installedBytes?: number
  compatibility: Compatibility
  activeDownload?: PullJob | null
}

type HardwareInfo = {
  platform: string
  arch: string
  cpuCores: number
  ramTotalGb: number
  ramFreeGb: number
  diskFreeGb: number
  diskTotalGb: number
  gpuName: string
  vramGb: number
  ollamaInstalled: boolean
  ollamaOnline: boolean
}

type CacheStats = {
  ok?: boolean
  entries?: number
  totalHits?: number
  totalMisses?: number
  hitRatePct?: number
  savedMs?: number
}

type OpenModelsResponse = {
  ok: boolean
  hardware: HardwareInfo
  installedOllamaModels: string[]
  downloads: Record<string, PullJob>
  selectedModel: string
  models: OpenModelEntry[]
}

type FilterKey = 'all' | 'compatible' | 'installed' | 'uncensored' | 'coding'

export function AndromedaOpenModelOllamaTab({
  selectedModel,
  onSelectModel
}: {
  selectedModel: string
  onSelectModel: (modelId: string) => void
}): React.JSX.Element {
  const [data, setData] = useState<OpenModelsResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [errorMsg, setErrorMsg] = useState('')
  const [filter, setFilter] = useState<FilterKey>('all')
  const [downloads, setDownloads] = useState<Record<string, PullJob>>({})
  const [busyModel, setBusyModel] = useState<string | null>(null)
  const [testResults, setTestResults] = useState<
    Record<string, { ok: boolean; text: string; latencyMs?: number; providerUsed?: string }>
  >({})
  const [installHint, setInstallHint] = useState<string>('')

  // Semantic cache & pre-warm state
  const [cacheStats, setCacheStats] = useState<CacheStats | null>(null)
  const [prewarmMsg, setPrewarmMsg] = useState<string>('')
  const [prewarmBusy, setPrewarmBusy] = useState(false)

  // Live SSE streaming chat box
  const [streamPrompt, setStreamPrompt] = useState('Explica en 2 frases cómo ANDROMEDA OS acelera mis bots.')
  const [streamBusy, setStreamBusy] = useState(false)
  const [streamText, setStreamText] = useState('')
  const [streamMeta, setStreamMeta] = useState<{
    providerUsed?: string
    cached?: boolean
    ttftMs?: number
    latencyMs?: number
  } | null>(null)

  const loadCacheStats = useCallback(async () => {
    try {
      const r = await bridgeFetch(`/cache/stats`)
      const j = (await r.json()) as CacheStats
      if (j.ok) setCacheStats(j)
    } catch {
      // ignore offline
    }
  }, [])

  const loadStatus = useCallback(async (silent = false) => {
    if (!silent) setLoading(true)
    setErrorMsg('')
    try {
      const r = await bridgeFetch(`/openmodels/status`)
      const json = (await r.json()) as OpenModelsResponse
      if (json.ok) {
        setData(json)
        setDownloads(json.downloads || {})
        if (json.selectedModel && (!selectedModel || selectedModel === 'auto')) {
          onSelectModel(json.selectedModel)
        }
      } else {
        setErrorMsg('No se pudo leer el estado de OpenModel & Ollama.')
      }
      void loadCacheStats()
    } catch {
      setErrorMsg('Puente local (127.0.0.1:4849) no disponible todavía.')
    } finally {
      if (!silent) setLoading(false)
    }
  }, [loadCacheStats, onSelectModel, selectedModel])

  useEffect(() => {
    void loadStatus()
  }, [loadStatus])

  const hasActivePull = Object.values(downloads).some((j) => j && !j.done)
  useEffect(() => {
    if (!hasActivePull) return
    const timer = window.setInterval(() => {
      void (async () => {
        try {
          const r = await bridgeFetch(`/openmodels/pull-status`)
          const j = (await r.json()) as { ok?: boolean; downloads?: Record<string, PullJob> }
          if (j.ok && j.downloads) {
            const prevRunning = Object.values(downloads).filter((d) => !d.done).length
            const nextRunning = Object.values(j.downloads).filter((d) => !d.done).length
            setDownloads(j.downloads)
            if (prevRunning > 0 && nextRunning < prevRunning) {
              window.dispatchEvent(new CustomEvent('andromeda:models-updated'))
              void loadStatus(true)
            }
          }
        } catch {
          // ignore transient poll error
        }
      })()
    }, 1500)
    return () => window.clearInterval(timer)
  }, [downloads, hasActivePull, loadStatus])

  const handleSelect = async (modelId: string): Promise<void> => {
    setBusyModel(modelId)
    try {
      await bridgeFetch(`/openmodels/select`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ modelId })
      })
      onSelectModel(modelId)
      window.dispatchEvent(new CustomEvent('andromeda:select-model', { detail: modelId }))
      window.dispatchEvent(new CustomEvent('andromeda:models-updated'))
    } finally {
      setBusyModel(null)
    }
  }

  const handlePull = async (ollamaName: string): Promise<void> => {
    setBusyModel(ollamaName)
    setInstallHint('')
    try {
      const r = await bridgeFetch(`/openmodels/pull`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ model: ollamaName })
      })
      const j = (await r.json()) as { ok?: boolean; error?: string }
      if (!j.ok) {
        setInstallHint(j.error || 'No se pudo iniciar la descarga.')
      } else {
        setDownloads((prev) => ({
          ...prev,
          [ollamaName]: {
            model: ollamaName,
            status: 'Iniciando descarga...',
            percent: 0,
            completedMb: 0,
            totalMb: 0,
            done: false,
            error: null
          }
        }))
      }
    } finally {
      setBusyModel(null)
    }
  }

  const handleDelete = async (ollamaName: string): Promise<void> => {
    setBusyModel(ollamaName)
    try {
      const r = await bridgeFetch(`/openmodels/delete`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ model: ollamaName })
      })
      const j = (await r.json()) as { ok?: boolean; error?: string }
      if (j.ok) {
        window.dispatchEvent(new CustomEvent('andromeda:models-updated'))
        await loadStatus(true)
      } else {
        setInstallHint(j.error || 'No se pudo eliminar el modelo.')
      }
    } finally {
      setBusyModel(null)
    }
  }

  const handleTest = async (modelId: string): Promise<void> => {
    setBusyModel(`test:${modelId}`)
    try {
      const r = await bridgeFetch(`/openmodels/test`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ model: modelId })
      })
      const j = (await r.json()) as {
        ok?: boolean
        reply?: string
        error?: string
        latencyMs?: number
        providerUsed?: string
      }
      setTestResults((prev) => ({
        ...prev,
        [modelId]: {
          ok: Boolean(j.ok),
          text: j.ok ? String(j.reply || 'OK') : String(j.error || 'Error de inferencia'),
          latencyMs: j.latencyMs,
          providerUsed: j.providerUsed
        }
      }))
    } catch {
      setTestResults((prev) => ({
        ...prev,
        [modelId]: { ok: false, text: 'Error conectando con el puente local.' }
      }))
    } finally {
      setBusyModel(null)
    }
  }

  const handlePrewarm = async (): Promise<void> => {
    setPrewarmBusy(true)
    setPrewarmMsg('')
    try {
      const target = selectedModel?.startsWith('ollama/')
        ? selectedModel
        : data?.installedOllamaModels?.[0] || ''
      const r = await bridgeFetch(`/openmodels/prewarm`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ model: target, keepAlive: '30m' })
      })
      const j = (await r.json()) as { ok?: boolean; model?: string; latencyMs?: number; error?: string; keepAlive?: string }
      if (j.ok) {
        setPrewarmMsg(`🔥 ${j.model} cargado en RAM/VRAM (keep_alive=${j.keepAlive || '30m'}) · ${j.latencyMs ?? 0} ms`)
      } else {
        setPrewarmMsg(`⚠️ ${j.error || 'No se pudo pre-calentar Ollama.'}`)
      }
    } catch {
      setPrewarmMsg('⚠️ Error conectando con el puente local.')
    } finally {
      setPrewarmBusy(false)
    }
  }

  const handleClearCache = async (): Promise<void> => {
    await bridgeFetch(`/cache/clear`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' })
    setPrewarmMsg('🧹 Caché semántico limpiado.')
    await loadCacheStats()
  }

  const handleStreamTest = async (): Promise<void> => {
    const clean = streamPrompt.trim()
    if (!clean || streamBusy) return
    setStreamBusy(true)
    setStreamText('')
    setStreamMeta(null)
    try {
      const res = await bridgeFetch(`/openmodels/chat-stream`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          prompt: clean,
          modelId: selectedModel || data?.selectedModel || 'freellmapi/auto-free',
          useCache: true
        })
      })
      if (!res.ok || !res.body) {
        setStreamText('⚠️ No se pudo iniciar el stream SSE.')
        return
      }
      const reader = res.body.getReader()
      const decoder = new TextDecoder('utf-8')
      let buf = ''
      let acc = ''
      while (true) {
        const { value, done } = await reader.read()
        if (done) break
        buf += decoder.decode(value, { stream: true })
        const lines = buf.split('\n')
        buf = lines.pop() || ''
        for (const rawLine of lines) {
          const line = rawLine.trim()
          if (!line.startsWith('data:')) continue
          const payload = line.slice(5).trim()
          if (!payload) continue
          try {
            const ev = JSON.parse(payload) as {
              type?: string
              delta?: string
              reply?: string
              error?: string
              providerUsed?: string
              cached?: boolean
              ttftMs?: number
              latencyMs?: number
            }
            if (ev.type === 'meta') {
              setStreamMeta({ providerUsed: ev.providerUsed, cached: ev.cached })
            } else if (ev.type === 'token' && ev.delta) {
              acc += ev.delta
              setStreamText(acc)
            } else if (ev.type === 'done') {
              if (ev.reply && !acc) setStreamText(ev.reply)
              setStreamMeta({
                providerUsed: ev.providerUsed,
                cached: ev.cached,
                ttftMs: ev.ttftMs,
                latencyMs: ev.latencyMs
              })
            } else if (ev.type === 'error') {
              setStreamText(`⚠️ ${ev.error || 'Error en streaming'}`)
            }
          } catch {
            // ignore partial SSE JSON
          }
        }
      }
      void loadCacheStats()
    } catch {
      setStreamText('⚠️ Error de red durante el streaming SSE.')
    } finally {
      setStreamBusy(false)
    }
  }


  const [vllmUrl, setVllmUrl] = useState('')
  const [vllmKey, setVllmKey] = useState('')
  const [vllmProto, setVllmProto] = useState<'auto' | 'openai' | 'anthropic'>('auto')
  const [vllmInfo, setVllmInfo] = useState<{ connected?: boolean; baseUrl?: string; apiProtocol?: string; models?: string[] } | null>(null)
  const [vllmMsg, setVllmMsg] = useState('')
  const [vllmBusy, setVllmBusy] = useState(false)

  const loadVllm = useCallback(async () => {
    try {
      const r = await bridgeFetch(`/openmodel/vllm/status`)
      const d = (await r.json()) as { connected?: boolean; baseUrl?: string; apiProtocol?: string; models?: string[] }
      setVllmInfo(d)
    } catch {
      /* ignore */
    }
  }, [])

  useEffect(() => {
    void loadVllm()
  }, [loadVllm])

  const connectVllm = async (): Promise<void> => {
    if (!vllmUrl.trim()) return
    setVllmBusy(true)
    setVllmMsg('')
    try {
      const r = await bridgeFetch(`/openmodel/vllm/connect`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ baseUrl: vllmUrl.trim(), apiKey: vllmKey.trim(), apiProtocol: vllmProto })
      })
      const d = (await r.json()) as { ok?: boolean; models?: string[]; error?: string }
      if (d.ok) {
        setVllmMsg(`Conectado · ${(d.models || []).length} modelos descubiertos`)
        await loadVllm()
        await loadStatus(true)
      } else {
        setVllmMsg(`Error: ${d.error || 'No se pudo conectar'}`)
      }
    } finally {
      setVllmBusy(false)
    }
  }

  const disconnectVllm = async (): Promise<void> => {
    try { await bridgeFetch(`/openmodel/vllm/disconnect`, { method: 'POST' }) } catch { /* ignore */ }
    setVllmMsg('Servidor vLLM desconectado.')
    await loadVllm()
    await loadStatus(true)
  }

  const handleInstallOllama = async (): Promise<void> => {
    try {
      const r = await bridgeFetch(`/openmodels/install-ollama`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ open: true })
      })
      const j = (await r.json()) as {
        downloadUrl?: string
        commands?: { linux?: string; macos?: string; windows?: string }
      }
      const p = data?.hardware.platform || ''
      const cmd = p.includes('win')
        ? j.commands?.windows
        : p.includes('darwin')
          ? j.commands?.macos
          : j.commands?.linux
      setInstallHint(
        `Descarga Ollama desde ${j.downloadUrl || 'https://ollama.com/download'}${cmd ? ` o ejecuta: ${cmd}` : ''}`
      )
      if (j.downloadUrl) {
        window.open(j.downloadUrl, '_blank', 'noopener,noreferrer')
      }
    } catch {
      window.open('https://ollama.com/download', '_blank', 'noopener,noreferrer')
    }
  }

  const models = data?.models || []
  const cloudModels = models.filter((m) => m.kind === 'router' || m.kind === 'cloud-free' || m.kind === 'cloud-api' || m.kind === 'vllm')
  const localModels = models.filter((m) => m.kind === 'ollama')
  const filteredLocal = localModels.filter((m) => {
    if (filter === 'compatible') return m.compatibility.status === 'recommended' || m.compatibility.status === 'tight'
    if (filter === 'installed') return m.installed
    if (filter === 'uncensored') return m.uncensored
    if (filter === 'coding') return m.category === 'coding'
    return true
  })

  const hw = data?.hardware
  const activeId = selectedModel || data?.selectedModel || 'freellmapi/auto-free'

  const compatBadge = (c: Compatibility): React.JSX.Element => {
    if (c.status === 'recommended') {
      return (
        <span className="rounded-full border border-emerald-500/35 bg-emerald-500/15 px-2 py-0.5 text-[10px] font-semibold text-emerald-300">
          ✅ Compatible con tu PC
        </span>
      )
    }
    if (c.status === 'tight') {
      return (
        <span className="rounded-full border border-amber-500/35 bg-amber-500/15 px-2 py-0.5 text-[10px] font-semibold text-amber-200">
          ⚠️ RAM justa
        </span>
      )
    }
    return (
      <span className="rounded-full border border-rose-500/35 bg-rose-500/15 px-2 py-0.5 text-[10px] font-semibold text-rose-200">
        ❌ Requiere más RAM/disco
      </span>
    )
  }

  return (
    <div className="flex flex-col gap-4">
      {/* Header & Hardware summary */}
      <div className="rounded-xl border border-cyan-500/25 bg-gradient-to-br from-[#0c1424] via-[#09111f] to-[#0a1a20] p-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="flex items-center gap-2 text-sm font-bold text-white">
              <Sparkles className="size-4 text-cyan-300" />
              OpenModel &amp; Ollama — Streaming SSE, Caché Semántico &amp; Router Free (0 MB)
            </h3>
            <p className="mt-0.5 text-[11px] text-slate-300">
              Usa <code className="rounded bg-black/40 px-1 text-cyan-300">freellmapi/auto-free</code> al instante sin descargar nada o instala modelos locales/uncensored con pre-calentamiento <code className="rounded bg-black/40 px-1 text-emerald-300">keep_alive=&quot;30m&quot;</code>.
            </p>
          </div>
          <div className="flex items-center gap-2">
            {hw && !hw.ollamaInstalled ? (
              <Button
                type="button"
                size="xs"
                onClick={() => void handleInstallOllama()}
                className="gap-1 bg-amber-400 font-semibold text-black hover:bg-amber-300"
              >
                <ExternalLink className="size-3" /> Instalar Ollama
              </Button>
            ) : null}
            <Button
              type="button"
              size="xs"
              variant="outline"
              onClick={() => void loadStatus()}
              disabled={loading}
              className="gap-1 border-white/20 text-slate-200"
            >
              <RefreshCw className={`size-3 ${loading ? 'animate-spin' : ''}`} />
              Actualizar
            </Button>
          </div>
        </div>

        {hw ? (
          <div className="mt-3 grid grid-cols-2 gap-2 md:grid-cols-5">
            <div className="rounded-lg border border-white/10 bg-black/25 px-3 py-2">
              <div className="flex items-center gap-1 text-[10px] text-slate-400">
                <MemoryStick className="size-3 text-cyan-300" /> RAM del Equipo
              </div>
              <div className="mt-0.5 text-xs font-bold text-white">
                {hw.ramTotalGb} GB <span className="font-normal text-slate-400">({hw.ramFreeGb} libre)</span>
              </div>
            </div>
            <div className="rounded-lg border border-white/10 bg-black/25 px-3 py-2">
              <div className="flex items-center gap-1 text-[10px] text-slate-400">
                <Cpu className="size-3 text-emerald-300" /> CPU / GPU
              </div>
              <div className="mt-0.5 truncate text-xs font-bold text-white" title={hw.gpuName}>
                {hw.cpuCores} cores · {hw.vramGb > 0 ? `${hw.vramGb} GB VRAM` : 'CPU'}
              </div>
            </div>
            <div className="rounded-lg border border-white/10 bg-black/25 px-3 py-2">
              <div className="flex items-center gap-1 text-[10px] text-slate-400">
                <HardDrive className="size-3 text-indigo-300" /> Disco Libre
              </div>
              <div className="mt-0.5 text-xs font-bold text-white">{hw.diskFreeGb} GB</div>
            </div>
            <div className="rounded-lg border border-white/10 bg-black/25 px-3 py-2">
              <div className="text-[10px] text-slate-400">Ollama Local</div>
              <div className={`mt-0.5 text-xs font-bold ${hw.ollamaOnline ? 'text-emerald-300' : 'text-amber-300'}`}>
                {hw.ollamaOnline
                  ? `ONLINE (${data?.installedOllamaModels.length || 0} modelos)`
                  : hw.ollamaInstalled
                    ? 'Instalado (apagado)'
                    : 'No instalado'}
              </div>
            </div>
            <div className="rounded-lg border border-cyan-500/30 bg-cyan-500/10 px-3 py-2">
              <div className="text-[10px] text-cyan-200">freellmapi/auto-free</div>
              <div className="mt-0.5 text-xs font-bold text-cyan-300">LISTO · 0 MB</div>
            </div>
          </div>
        ) : null}

        {/* Semantic Cache & Pre-Warm Controls */}
        <div className="mt-3 flex flex-wrap items-center justify-between gap-2 rounded-lg border border-emerald-500/20 bg-black/30 px-3 py-2">
          <div className="flex flex-wrap items-center gap-3 text-[11px] text-slate-300">
            <span className="flex items-center gap-1 font-semibold text-emerald-300">
              <Database className="size-3.5" /> Caché Semántico:
            </span>
            <span>{cacheStats?.entries ?? 0} entradas</span>
            <span>{cacheStats?.totalHits ?? 0} hits ({cacheStats?.hitRatePct ?? 0}%)</span>
            {prewarmMsg ? <span className="text-amber-200">{prewarmMsg}</span> : null}
          </div>
          <div className="flex flex-wrap gap-1.5">
            <Button
              type="button"
              size="xs"
              disabled={prewarmBusy}
              onClick={() => void handlePrewarm()}
              className="gap-1 bg-amber-400 font-semibold text-black hover:bg-amber-300"
            >
              {prewarmBusy ? <Loader2 className="size-3 animate-spin" /> : <Flame className="size-3" />}
              Pre-calentar Ollama (30m)
            </Button>
            <Button
              type="button"
              size="xs"
              variant="outline"
              onClick={() => void handleClearCache()}
              className="gap-1 border-white/20 text-slate-200"
            >
              <Trash2 className="size-3" /> Limpiar caché
            </Button>
          </div>
        </div>

        {/* Live SSE Streaming Chat Box */}
        <div className="mt-3 rounded-lg border border-cyan-500/25 bg-[#080d18] p-3">
          <div className="mb-1.5 flex flex-wrap items-center justify-between gap-2 text-[11px]">
            <span className="font-bold text-cyan-300">⚡ Chat Streaming en Vivo (SSE) — Modelo activo: <code>{activeId}</code></span>
            {streamMeta ? (
              <span className="rounded-full border border-emerald-500/30 bg-emerald-500/10 px-2 py-0.5 text-[10px] text-emerald-200">
                {streamMeta.cached ? '⚡ Caché Semántico' : streamMeta.providerUsed || 'stream'}
                {streamMeta.ttftMs ? ` · TTFT ${streamMeta.ttftMs} ms` : ''}
                {streamMeta.latencyMs ? ` · Total ${streamMeta.latencyMs} ms` : ''}
              </span>
            ) : null}
          </div>
          <div className="flex gap-2">
            <input
              value={streamPrompt}
              onChange={(e) => setStreamPrompt(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter') void handleStreamTest()
              }}
              placeholder="Escribe un prompt para probar streaming token a token..."
              className="flex-1 rounded-md border border-white/15 bg-[#0e1524] px-2.5 py-1.5 text-[11px] text-white outline-none focus:border-cyan-400"
            />
            <Button
              type="button"
              size="xs"
              disabled={streamBusy || !streamPrompt.trim()}
              onClick={() => void handleStreamTest()}
              className="gap-1 bg-cyan-400 font-bold text-black hover:bg-cyan-300"
            >
              {streamBusy ? <Loader2 className="size-3 animate-spin" /> : <Send className="size-3" />}
              Stream
            </Button>
          </div>
          {streamText ? (
            <div className="mt-2 whitespace-pre-wrap rounded-md border border-white/10 bg-[#0b1220] px-3 py-2 text-[11px] leading-relaxed text-slate-200">
              {streamText}
            </div>
          ) : null}
        </div>

        {errorMsg ? (
          <div className="mt-3 rounded-md border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-[11px] text-rose-200">
            {errorMsg}
          </div>
        ) : null}
        {installHint ? (
          <div className="mt-3 rounded-md border border-amber-500/30 bg-amber-500/10 px-3 py-2 text-[11px] text-amber-200">
            {installHint}
          </div>
        ) : null}
      </div>

      {/* Section 1: 0 MB Cloud-Free Router & Models */}
      <section className="space-y-2">
        <div className="flex items-center justify-between">
          <h4 className="text-xs font-bold uppercase tracking-wider text-cyan-300">
            ⚡ Routers y Modelos Gratuitos (0 MB · Listos Ya)
          </h4>
          <span className="text-[11px] text-slate-400">Incluidos en el instalador ligero sin peso extra</span>
        </div>
        <div className="grid grid-cols-1 gap-2 md:grid-cols-2 lg:grid-cols-3">
          {cloudModels.map((m) => {
            const isSelected = activeId === m.id
            const tr = testResults[m.id]
            return (
              <div
                key={m.id}
                className={`flex flex-col justify-between rounded-lg border p-3 transition ${
                  m.kind === 'router'
                    ? 'border-cyan-400/45 bg-cyan-500/10'
                    : isSelected
                      ? 'border-emerald-400/45 bg-emerald-500/10'
                      : 'border-white/10 bg-[#0b1220]'
                }`}
              >
                <div>
                  <div className="flex flex-wrap items-center justify-between gap-1.5">
                    <span className="text-xs font-bold text-white">{m.label}</span>
                    <span className="rounded-full border border-cyan-400/35 bg-cyan-500/15 px-2 py-0.5 text-[10px] font-semibold text-cyan-200">
                      {m.kind === 'router' ? '0 MB · Incluido' : m.kind === 'cloud-api' ? 'Cloud API (Key)' : m.kind === 'vllm' ? 'vLLM Remoto' : '0 MB · Cloud Free'}
                    </span>
                  </div>
                  <div className="mt-1 font-mono text-[10px] text-cyan-300/90">{m.id}</div>
                  <p className="mt-1.5 text-[11px] text-slate-300">{m.description}</p>
                </div>
                <div className="mt-3 flex flex-col gap-1.5">
                  <div className="flex flex-wrap gap-1.5">
                    <Button
                      type="button"
                      size="xs"
                      disabled={busyModel === m.id}
                      onClick={() => void handleSelect(m.id)}
                      className={
                        isSelected
                          ? 'gap-1 bg-emerald-500 font-bold text-black hover:bg-emerald-400'
                          : 'gap-1 bg-cyan-400 font-semibold text-black hover:bg-cyan-300'
                      }
                    >
                      {isSelected ? <Check className="size-3" /> : null}
                      {isSelected ? 'Activo en la app' : 'Usar en toda la app'}
                    </Button>
                    <Button
                      type="button"
                      size="xs"
                      variant="outline"
                      disabled={busyModel === `test:${m.id}`}
                      onClick={() => void handleTest(m.id)}
                      className="gap-1 border-white/20 text-slate-200"
                    >
                      {busyModel === `test:${m.id}` ? <Loader2 className="size-3 animate-spin" /> : <Zap className="size-3 text-amber-300" />}
                      Probar
                    </Button>
                  </div>
                  {tr ? (
                    <div
                      className={`rounded border px-2 py-1 text-[10px] ${
                        tr.ok
                          ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-200'
                          : 'border-rose-500/30 bg-rose-500/10 text-rose-200'
                      }`}
                    >
                      {tr.ok
                        ? `✅ "${tr.text}" · ${tr.latencyMs ?? 0} ms${tr.providerUsed ? ` (${tr.providerUsed})` : ''}`
                        : `⚠️ ${tr.text}`}
                    </div>
                  ) : null}
                </div>
              </div>
            )
          })}
        </div>
      </section>

      {/* Section 2: Local Ollama & Uncensored Models */}
      <section className="space-y-2">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h4 className="text-xs font-bold uppercase tracking-wider text-emerald-300">
            🦙 Modelos Locales Ollama &amp; Uncensored ({filteredLocal.length})
          </h4>
          <div className="flex flex-wrap gap-1">
            {(
              [
                ['all', 'Todos'],
                ['compatible', 'Compatibles con mi PC'],
                ['installed', 'Descargados'],
                ['uncensored', 'Uncensored'],
                ['coding', 'Programación']
              ] as Array<[FilterKey, string]>
            ).map(([key, label]) => (
              <button
                key={key}
                type="button"
                onClick={() => setFilter(key)}
                className={`rounded-full border px-2.5 py-0.5 text-[10px] font-semibold transition ${
                  filter === key
                    ? 'border-emerald-400/50 bg-emerald-500/20 text-emerald-200'
                    : 'border-white/10 bg-white/5 text-slate-400 hover:text-white'
                }`}
              >
                {label}
              </button>
            ))}
          </div>
        </div>

        {loading && !data ? (
          <div className="flex items-center gap-2 rounded-lg border border-white/10 bg-[#0b1220] p-4 text-xs text-slate-300">
            <Loader2 className="size-4 animate-spin text-cyan-300" />
            Analizando hardware del equipo y modelos instalados en Ollama...
          </div>
        ) : filteredLocal.length === 0 ? (
          <div className="rounded-lg border border-white/10 bg-[#0b1220] p-4 text-xs text-slate-400">
            No hay modelos en este filtro. Cambia a &quot;Todos&quot; para ver el catálogo completo.
          </div>
        ) : (
          <div className="grid grid-cols-1 gap-2 md:grid-cols-2">
            {filteredLocal.map((m) => {
              const job = downloads[m.ollamaName] || m.activeDownload || null
              const isDownloading = Boolean(job && !job.done)
              const isSelected = activeId === m.id
              const tr = testResults[m.id]
              return (
                <div
                  key={m.id}
                  className={`flex flex-col justify-between rounded-lg border p-3 transition ${
                    isSelected
                      ? 'border-emerald-400/50 bg-emerald-500/10'
                      : m.installed
                        ? 'border-emerald-500/25 bg-[#0c1622]'
                        : 'border-white/10 bg-[#0b1220]'
                  }`}
                >
                  <div>
                    <div className="flex flex-wrap items-start justify-between gap-2">
                      <div>
                        <div className="text-xs font-bold text-white">{m.label}</div>
                        <div className="mt-0.5 font-mono text-[10px] text-slate-400">{m.ollamaName}</div>
                      </div>
                      <div className="flex flex-wrap items-center gap-1">
                        {m.installed ? (
                          <span className="rounded-full border border-emerald-400/40 bg-emerald-500/20 px-2 py-0.5 text-[10px] font-bold text-emerald-200">
                            ✓ Descargado
                          </span>
                        ) : (
                          <span className="rounded-full border border-white/15 bg-white/5 px-2 py-0.5 text-[10px] text-slate-300">
                            Disponible
                          </span>
                        )}
                        {m.uncensored ? (
                          <span className="rounded-full border border-violet-400/35 bg-violet-500/15 px-2 py-0.5 text-[10px] font-semibold text-violet-200">
                            Uncensored
                          </span>
                        ) : null}
                      </div>
                    </div>

                    <p className="mt-1.5 text-[11px] text-slate-300">{m.description}</p>

                    <div className="mt-2 flex flex-wrap items-center gap-2 text-[10px] text-slate-300">
                      <span className="rounded bg-black/35 px-1.5 py-0.5">Peso: {m.sizeLabel}</span>
                      <span className="rounded bg-black/35 px-1.5 py-0.5">RAM mín: {m.minRamGb} GB</span>
                      {compatBadge(m.compatibility)}
                    </div>
                    <div className="mt-1 text-[10px] text-slate-400">{m.compatibility.reason}</div>

                    {isDownloading && job ? (
                      <div className="mt-2.5 space-y-1 rounded-md border border-cyan-500/25 bg-black/30 p-2">
                        <div className="flex items-center justify-between text-[10px] text-cyan-200">
                          <span className="flex items-center gap-1">
                            <Loader2 className="size-3 animate-spin" />
                            {job.status}
                          </span>
                          <span className="font-mono font-bold">{job.percent.toFixed(1)}%</span>
                        </div>
                        <div className="h-1.5 w-full overflow-hidden rounded-full bg-white/10">
                          <div
                            className="h-full rounded-full bg-gradient-to-r from-cyan-400 to-emerald-400 transition-all"
                            style={{ width: `${Math.max(2, Math.min(100, job.percent))}%` }}
                          />
                        </div>
                        {job.totalMb > 0 ? (
                          <div className="text-[9px] text-slate-400">
                            {job.completedMb} MB / {job.totalMb} MB
                          </div>
                        ) : null}
                      </div>
                    ) : job?.error ? (
                      <div className="mt-2 rounded border border-rose-500/30 bg-rose-500/10 px-2 py-1 text-[10px] text-rose-200">
                        ⚠️ {job.error}
                      </div>
                    ) : null}
                  </div>

                  <div className="mt-3 flex flex-col gap-1.5">
                    <div className="flex flex-wrap gap-1.5">
                      {!m.installed ? (
                        <Button
                          type="button"
                          size="xs"
                          disabled={isDownloading || busyModel === m.ollamaName}
                          onClick={() => void handlePull(m.ollamaName)}
                          className="gap-1 bg-cyan-400 font-semibold text-black hover:bg-cyan-300"
                        >
                          {isDownloading || busyModel === m.ollamaName ? (
                            <Loader2 className="size-3 animate-spin" />
                          ) : (
                            <Download className="size-3" />
                          )}
                          {isDownloading ? 'Descargando...' : `Descargar (${m.sizeLabel})`}
                        </Button>
                      ) : (
                        <>
                          <Button
                            type="button"
                            size="xs"
                            disabled={busyModel === m.id}
                            onClick={() => void handleSelect(m.id)}
                            className={
                              isSelected
                                ? 'gap-1 bg-emerald-500 font-bold text-black hover:bg-emerald-400'
                                : 'gap-1 bg-emerald-400 font-semibold text-black hover:bg-emerald-300'
                            }
                          >
                            {isSelected ? <Check className="size-3" /> : null}
                            {isSelected ? 'Activo en la app' : 'Usar en toda la app'}
                          </Button>
                          <Button
                            type="button"
                            size="xs"
                            variant="outline"
                            disabled={busyModel === `test:${m.id}`}
                            onClick={() => void handleTest(m.id)}
                            className="gap-1 border-white/20 text-slate-200"
                          >
                            {busyModel === `test:${m.id}` ? (
                              <Loader2 className="size-3 animate-spin" />
                            ) : (
                              <Zap className="size-3 text-amber-300" />
                            )}
                            Probar
                          </Button>
                          <Button
                            type="button"
                            size="xs"
                            variant="outline"
                            disabled={busyModel === m.ollamaName}
                            onClick={() => void handleDelete(m.ollamaName)}
                            className="gap-1 border-rose-500/35 text-rose-200 hover:bg-rose-500/15"
                          >
                            <Trash2 className="size-3" /> Eliminar
                          </Button>
                        </>
                      )}
                    </div>

                    {tr ? (
                      <div
                        className={`rounded border px-2 py-1 text-[10px] ${
                          tr.ok
                            ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-200'
                            : 'border-rose-500/30 bg-rose-500/10 text-rose-200'
                        }`}
                      >
                        {tr.ok ? `✅ "${tr.text}" · ${tr.latencyMs ?? 0} ms` : `⚠️ ${tr.text}`}
                      </div>
                    ) : null}
                  </div>
                </div>
              )
            })}
          </div>
        )}
      </section>
      <section className="space-y-2 rounded-lg border border-sky-500/30 bg-[#081322] p-3 text-xs">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <div className="font-bold text-sky-200">⚡ Servidor vLLM 0.36.0 Remoto & Cloud MoE (Ling-3.3-flash)</div>
            <div className="text-[10px] text-slate-400">
              Ling-3.3-flash (560B MoE · 25B activos · 1M ctx · MIT) requiere ~320 GB local: úsalo vía OpenRouter o tu servidor vLLM GPU (/v1/chat/completions o /v1/messages).
            </div>
          </div>
          {vllmInfo?.connected ? (
            <Button type="button" size="xs" variant="outline" onClick={() => void disconnectVllm()}>
              Desconectar vLLM
            </Button>
          ) : null}
        </div>
        <div className="grid grid-cols-1 gap-2 sm:grid-cols-4">
          <input
            value={vllmUrl}
            onChange={(e) => setVllmUrl(e.target.value)}
            placeholder="http://tu-gpu:8000"
            className="sm:col-span-2 rounded border border-white/15 bg-[#0d1626] px-2 py-1 text-xs text-white"
          />
          <input
            value={vllmKey}
            onChange={(e) => setVllmKey(e.target.value)}
            placeholder="API Key (opcional)"
            type="password"
            className="rounded border border-white/15 bg-[#0d1626] px-2 py-1 text-xs text-white"
          />
          <select
            value={vllmProto}
            onChange={(e) => setVllmProto(e.target.value as 'auto' | 'openai' | 'anthropic')}
            className="rounded border border-white/15 bg-[#0d1626] px-2 py-1 text-xs text-white"
          >
            <option value="auto">auto</option>
            <option value="openai">OpenAI /v1/chat/completions</option>
            <option value="anthropic">Anthropic /v1/messages</option>
          </select>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Button type="button" size="xs" disabled={vllmBusy || !vllmUrl.trim()} onClick={() => void connectVllm()}>
            {vllmBusy ? 'Conectando...' : 'Conectar y Descubrir Modelos'}
          </Button>
          {vllmInfo?.connected ? (
            <span className="text-[10px] text-emerald-300">
              Activo: {vllmInfo.baseUrl} ({(vllmInfo.models || []).length} modelos)
            </span>
          ) : null}
          {vllmMsg ? <span className="text-[10px] text-sky-200">{vllmMsg}</span> : null}
        </div>
      </section>

    </div>
  )
}
