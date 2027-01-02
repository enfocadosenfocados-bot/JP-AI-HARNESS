import { useEffect, useState } from 'react'
import { Brain, Download, Loader2, Search, Trash2 } from 'lucide-react'

interface EpisodeItem {
  episodeId: string
  module: string
  goal: string
  outcome: string
  lessons: string
  reward: number
  verified: boolean
  createdAt: string
}

interface AndromedaEpisodicMemoryCardProps {
  bridgeFetch: (path: string, init?: RequestInit) => Promise<Response>
}

export function AndromedaEpisodicMemoryCard({ bridgeFetch }: AndromedaEpisodicMemoryCardProps): React.JSX.Element {
  const [query, setQuery] = useState('')
  const [fmt, setFmt] = useState<'atropos' | 'sharegpt' | 'openai'>('atropos')
  const [items, setItems] = useState<EpisodeItem[]>([])
  const [stats, setStats] = useState({ total: 0, verifiedCount: 0, avgReward: 0 })
  const [busy, setBusy] = useState(false)
  const [msg, setMsg] = useState('')

  const loadEpisodes = async (qStr = query): Promise<void> => {
    setBusy(true)
    try {
      const qs = qStr.trim() ? `?q=${encodeURIComponent(qStr.trim())}&limit=20` : '?limit=20'
      const r = await bridgeFetch(`/memory/episodes${qs}`)
      const d = (await r.json()) as {
        ok?: boolean
        total?: number
        verifiedCount?: number
        avgReward?: number
        items?: EpisodeItem[]
      }
      if (r.ok && d.ok) {
        setItems(d.items || [])
        setStats({
          total: d.total || 0,
          verifiedCount: d.verifiedCount || 0,
          avgReward: d.avgReward || 0
        })
      } else {
        setMsg(`Error cargando episodios (HTTP ${r.status})`)
      }
    } catch (err) {
      setMsg(`Error: ${err instanceof Error ? err.message : String(err)}`)
    } finally {
      setBusy(false)
    }
  }

  useEffect(() => {
    void loadEpisodes('')
  }, [])

  const exportJsonl = async (): Promise<void> => {
    setBusy(true)
    setMsg('')
    try {
      const r = await bridgeFetch('/memory/episodes/export', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ format: fmt, minReward: 0, limit: 500 })
      })
      const d = (await r.json()) as { ok?: boolean; count?: number; filename?: string; jsonl?: string; error?: string }
      if (!d.ok) {
        setMsg(d.error || 'Error exportando')
        return
      }
      const blob = new Blob([d.jsonl || ''], { type: 'application/x-ndjson;charset=utf-8' })
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = d.filename || `andromeda_${fmt}_trajectories.jsonl`
      document.body.appendChild(a)
      a.click()
      a.remove()
      URL.revokeObjectURL(url)
      setMsg(`Exportadas ${d.count || 0} trayectorias (${fmt})`)
    } catch (err) {
      setMsg(`Error: ${err instanceof Error ? err.message : String(err)}`)
    } finally {
      setBusy(false)
    }
  }

  const deleteEpisode = async (episodeId: string): Promise<void> => {
    setBusy(true)
    try {
      const r = await bridgeFetch('/memory/episodes/delete', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ episodeId })
      })
      const d = (await r.json().catch(() => ({}))) as { ok?: boolean; error?: string }
      if (!r.ok || d.ok === false) {
        setMsg(`Error: ${d.error || `HTTP ${r.status}`}`)
        return
      }
      setMsg('Episodio eliminado.')
      await loadEpisodes(query)
    } catch (err) {
      setMsg(`Error: ${err instanceof Error ? err.message : String(err)}`)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="mt-3 rounded-lg border border-violet-400/30 bg-[#0b1020] p-3">
      <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-1.5 text-xs font-bold text-violet-200">
          <Brain className="size-3.5 text-violet-300" />
          Memoria Episódica &amp; Exportador RL (Atropos / ShareGPT)
        </div>
        <div className="flex items-center gap-1.5 text-[10px]">
          <span className="rounded bg-white/10 px-2 py-0.5 text-slate-200">Total: {stats.total}</span>
          <span className="rounded bg-emerald-500/20 px-2 py-0.5 text-emerald-200">Verificados: {stats.verifiedCount}</span>
          <span className="rounded bg-cyan-500/20 px-2 py-0.5 text-cyan-200">Reward: {stats.avgReward}</span>
        </div>
      </div>

      <div className="mb-2 flex flex-wrap gap-1.5">
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Buscar lecciones y recuerdos (FTS5)..."
          className="min-w-[160px] flex-1 rounded border border-white/10 bg-[#0f131c] px-2.5 py-1 text-xs text-white"
        />
        <button
          type="button"
          disabled={busy}
          onClick={() => void loadEpisodes(query)}
          className="inline-flex items-center gap-1 rounded bg-white/10 px-2.5 py-1 text-xs font-semibold text-white hover:bg-white/20"
        >
          <Search className="size-3" /> Buscar
        </button>
        <select
          value={fmt}
          onChange={(e) => setFmt(e.target.value as 'atropos' | 'sharegpt' | 'openai')}
          className="rounded border border-white/10 bg-[#0f131c] px-2 py-1 text-xs text-white"
        >
          <option value="atropos">Atropos RL (.jsonl)</option>
          <option value="sharegpt">ShareGPT (.jsonl)</option>
          <option value="openai">OpenAI FT (.jsonl)</option>
        </select>
        <button
          type="button"
          disabled={busy}
          onClick={() => void exportJsonl()}
          className="inline-flex items-center gap-1 rounded bg-emerald-500 px-2.5 py-1 text-xs font-bold text-black hover:bg-emerald-400"
        >
          {busy ? <Loader2 className="size-3 animate-spin" /> : <Download className="size-3" />}
          Exportar .jsonl
        </button>
      </div>
      {msg ? <div className="mb-1.5 text-[11px] text-emerald-300">{msg}</div> : null}

      <div className="max-h-40 space-y-1 overflow-y-auto">
        {items.length === 0 ? (
          <div className="text-[11px] text-slate-400">
            Los episodios se guardan automáticamente desde Guía Maestro, /boost, /goal y /compact.
          </div>
        ) : (
          items.map((ep) => (
            <div key={ep.episodeId} className="rounded border border-white/5 bg-[#060a14] p-2 text-[11px]">
              <div className="flex items-center justify-between gap-2">
                <span className="truncate font-semibold text-slate-100">{ep.goal}</span>
                <div className="flex shrink-0 items-center gap-1.5">
                  <span className="rounded bg-cyan-500/20 px-1.5 py-0.5 text-[10px] text-cyan-200">
                    {ep.module} · {ep.reward}
                  </span>
                  <button
                    type="button"
                    disabled={busy}
                    title="Eliminar episodio"
                    onClick={() => void deleteEpisode(ep.episodeId)}
                    className="rounded p-0.5 text-slate-400 hover:bg-rose-500/20 hover:text-rose-300 disabled:opacity-50"
                  >
                    <Trash2 className="size-3" />
                  </button>
                </div>
              </div>
              {ep.lessons ? <div className="mt-0.5 text-[10px] text-emerald-200/90">↳ {ep.lessons}</div> : null}
            </div>
          ))
        )}
      </div>
    </div>
  )
}
