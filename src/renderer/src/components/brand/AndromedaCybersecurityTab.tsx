import React, { useCallback, useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Cpu, GitBranch, RefreshCw, Rocket, Search, ShieldAlert, ShieldCheck, Trash2 } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { bridgeFetch } from '@/lib/andromeda-bridge'
import { AndromedaPreflightHelper } from '@/components/brand/AndromedaSlashBar'

type OllamaModel = { name: string; sizeGb: number; uncensored: boolean }
type CuratedRepo = { repo: string; category: string; description: string }
type CyberPreset = { id: string; label: string; description: string; defaultGoal: string; defaultRepos: string[] }
type RepoSearchItem = { repo: string; url: string; description: string; stars: number; language: string }

type CyberStatus = {
  ok?: boolean
  ollamaRunning?: boolean
  uncensoredModels?: OllamaModel[]
  openModels?: OllamaModel[]
  recommendedUncensoredModel?: string
  hasUncensoredModel?: boolean
  curatedRepos?: CuratedRepo[]
  teamPresets?: CyberPreset[]
}

type CyberJob = {
  ok?: boolean
  jobId?: string
  teamId?: string
  status?: 'running' | 'completed' | 'failed'
  phase?: string
  progress?: number
  logs?: string[]
  cleanup?: { removed_files: number; freed_mb: number; temp_dir_deleted: boolean }
  result?: {
    teamId: string
    teamName: string
    uncensoredModel: string
    skills: Array<{ slug: string; title: string; llmUsed: string; filesCount: number }>
    team: Array<{ name: string; nickname: string; focus: string }>
    cleanup?: { removed_files: number; freed_mb: number; temp_dir_deleted: boolean }
  }
  error?: string
}

export function AndromedaCybersecurityTab({
  onOpenTab
}: {
  onOpenTab?: (tabId: string) => void
}): React.JSX.Element {
  const { i18n } = useTranslation()
  const detectedLang = (i18n.language || 'es').split('-')[0].toLowerCase()
  const [targetLanguage, setTargetLanguage] = useState(['es', 'en', 'pt', 'fr', 'de', 'zh', 'ja'].includes(detectedLang) ? detectedLang : 'es')

  const [status, setStatus] = useState<CyberStatus | null>(null)
  const [uncensoredModel, setUncensoredModel] = useState('')
  const [authorizedScope, setAuthorizedScope] = useState(false)

  const [presetId, setPresetId] = useState('appsec-audit')
  const [goal, setGoal] = useState('Auditar seguridad de aplicaciones web, APIs REST y código fuente propio bajo estándar OWASP')
  const [teamName, setTeamName] = useState('')
  const [teamSize, setTeamSize] = useState(6)
  const [selectedRepos, setSelectedRepos] = useState<string[]>(['OWASP/CheatSheetSeries', 'semgrep/semgrep-rules'])
  const [includeWeb, setIncludeWeb] = useState(false)

  const [repoQuery, setRepoQuery] = useState('')
  const [customRepo, setCustomRepo] = useState('')
  const [searchResults, setSearchResults] = useState<RepoSearchItem[]>([])
  const [ingestBusy, setIngestBusy] = useState(false)
  const [ingestMsg, setIngestMsg] = useState('')

  const [jobId, setJobId] = useState('')
  const [job, setJob] = useState<CyberJob | null>(null)
  const [deployMsg, setDeployMsg] = useState('')

  const loadStatus = useCallback(async () => {
    try {
      const r = await bridgeFetch(`/cybersecurity-lab/status`)
      const d = (await r.json()) as CyberStatus
      setStatus(d)
      setUncensoredModel((prev) => prev || d.recommendedUncensoredModel || '')
    } catch {
      // ignore
    }
  }, [])

  useEffect(() => {
    void loadStatus()
  }, [loadStatus])
  useEffect(() => {
    const onLang = (ev: Event): void => {
      const c = String((ev as CustomEvent<string>).detail || 'es').split('-')[0].toLowerCase()
      if (['es', 'en', 'pt', 'fr', 'de', 'zh', 'ja'].includes(c)) setTargetLanguage(c)
    }
    window.addEventListener('andromeda:language-changed', onLang)
    return () => window.removeEventListener('andromeda:language-changed', onLang)
  }, [])

  useEffect(() => {
    if (!jobId) return
    const timer = window.setInterval(async () => {
      try {
        const r = await bridgeFetch(`/cybersecurity-lab/status/${encodeURIComponent(jobId)}`)
        const d = (await r.json()) as CyberJob
        setJob(d)
        if (d.status === 'completed' || d.status === 'failed') {
          setJobId('')
        }
      } catch {
        // retry
      }
    }, 1800)
    return () => window.clearInterval(timer)
  }, [jobId])

  const toggleRepo = (repo: string): void => {
    setSelectedRepos((prev) => (prev.includes(repo) ? prev.filter((x) => x !== repo) : [...prev, repo]))
  }

  const searchRepos = async (): Promise<void> => {
    if (!repoQuery.trim()) return
    try {
      const r = await bridgeFetch(`/cybersecurity-lab/search-repos`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query: repoQuery.trim(), limit: 8 })
      })
      const d = (await r.json().catch(() => ({}))) as { ok?: boolean; repos?: RepoSearchItem[]; error?: string }
      if (!r.ok) {
        setIngestMsg(`Error: ${d.error || `HTTP ${r.status}`}`)
        return
      }
      setSearchResults(d.repos ?? [])
    } catch (err) {
      setIngestMsg(`Error: ${err instanceof Error ? err.message : String(err)}`)
    }
  }

  const ingestSingleRepo = async (repo: string): Promise<void> => {
    if (!repo.trim()) return
    setIngestBusy(true)
    setIngestMsg(`Clonando temporalmente ${repo} y sintetizando con ${uncensoredModel || 'Ollama'}...`)
    try {
      const r = await bridgeFetch(`/cybersecurity-lab/ingest-repo`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          repo: repo.trim(),
          targetLanguage,
          uncensoredModel,
          authorizedScope
        })
      })
      const d = (await r.json()) as {
        ok?: boolean
        skillSlug?: string
        llmUsed?: string
        error?: string
        cleanup?: { removed_files: number; freed_mb: number; temp_dir_deleted: boolean }
      }
      setIngestMsg(
        d.ok
          ? `✅ Skill /${d.skillSlug} creada vía ${d.llmUsed} · Temp eliminado (${d.cleanup?.removed_files ?? 0} arch., ${d.cleanup?.freed_mb ?? 0} MB).`
          : `⚠️ ${d.error ?? 'No se pudo procesar'}`
      )
    } catch (err) {
      setIngestMsg(`⚠️ ${err instanceof Error ? err.message : String(err)}`)
    } finally {
      setIngestBusy(false)
    }
  }

  const startTeam = async (): Promise<void> => {
    setDeployMsg('')
    setJob({ status: 'running', phase: 'Iniciando equipo de ciberseguridad...', progress: 5, logs: [] })
    try {
      const r = await bridgeFetch(`/cybersecurity-lab/start`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          goal,
          presetId,
          teamName,
          teamSize,
          repos: selectedRepos,
          targetLanguage,
          uncensoredModel,
          includeWebResearch: includeWeb,
          authorizedScope
        })
      })
      const d = (await r.json()) as { ok?: boolean; jobId?: string; error?: string }
      if (r.ok && d.ok && d.jobId) {
        setJobId(d.jobId)
      } else {
        setJob({ status: 'failed', error: d.error ?? `HTTP ${r.status}` })
      }
    } catch (err) {
      setJob({ status: 'failed', error: err instanceof Error ? err.message : String(err) })
    }
  }

  const cancelCyberJob = async (): Promise<void> => {
    if (!jobId) return
    try {
      await bridgeFetch(`/cybersecurity-lab/cancel`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ jobId })
      })
      setJobId('')
      setJob((prev) => (prev ? { ...prev, status: 'cancelled', phase: 'Cancelado' } : null))
    } catch (err) {
      setDeployMsg(String(err))
    }
  }

  const deleteCyberTeam = async (tid: string): Promise<void> => {
    try {
      await bridgeFetch(`/cybersecurity-lab/delete`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ teamId: tid })
      })
      setJob(null)
      setJobId('')
      setDeployMsg(`Equipo eliminado: ${tid}`)
    } catch (err) {
      setDeployMsg(String(err))
    }
  }


  const [hereticStatus, setHereticStatus] = useState<{
    hardware?: { ramTotalGb?: number; hasGpu?: boolean; gpuName?: string }
    hereticInstalled?: boolean
    recommendation?: string
    catalog?: { id: string; ollamaName: string; label: string; sizeGb: number; minRamGb: number; bestFor: string; installed: boolean; fitsHardware: boolean }[]
  } | null>(null)
  const [hereticRepo, setHereticRepo] = useState('Qwen/Qwen3-4B-Instruct')
  const [hereticPreset, setHereticPreset] = useState<'default' | 'noslop' | 'terse' | 'nosyco'>('noslop')
  const [hereticPlan, setHereticPlan] = useState<{
    installCommand?: string
    runCommand?: string
    ollamaCreateCommand?: string
    hardwareWarning?: string
    error?: string
  } | null>(null)
  const [hereticPullMsg, setHereticPullMsg] = useState('')

  const loadHereticStatus = useCallback(async () => {
    try {
      const r = await bridgeFetch('/cyber-lab/heretic/status')
      const d = (await r.json()) as typeof hereticStatus
      setHereticStatus(d)
    } catch {
      /* ignore */
    }
  }, [])

  useEffect(() => {
    void loadHereticStatus()
  }, [loadHereticStatus])

  const generateHereticPlan = async (): Promise<void> => {
    setHereticPlan(null)
    const r = await bridgeFetch('/cyber-lab/heretic/plan', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ hfModelId: hereticRepo.trim(), preset: hereticPreset })
    })
    const d = (await r.json()) as NonNullable<typeof hereticPlan>
    setHereticPlan(d)
  }

  const pullHereticModel = async (ollamaName: string): Promise<void> => {
    setHereticPullMsg(`Descargando ${ollamaName}...`)
    try {
      const r = await bridgeFetch('/openmodels/pull', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ model: ollamaName })
      })
      const d = (await r.json()) as { ok?: boolean; error?: string }
      setHereticPullMsg(d.ok ? `Descarga iniciada para ${ollamaName} (revisa OpenModel & Ollama).` : `Error: ${d.error || 'falló'}`)
    } catch (err) {
      setHereticPullMsg(err instanceof Error ? err.message : String(err))
    }
  }

  const deployTeam = async (tid: string): Promise<void> => {
    const r = await bridgeFetch(`/cybersecurity-lab/deploy`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ teamId: tid })
    })
    const d = (await r.json()) as { ok?: boolean; botsCreated?: number; skillsInjected?: number; error?: string }
    setDeployMsg(
      d.ok
        ? `✅ Equipo desplegado: ${d.botsCreated} especialistas y ${d.skillsInjected} skills inyectadas.`
        : `⚠️ ${d.error ?? 'Error desplegando'}`
    )
  }

  const allLocalModels = [...(status?.uncensoredModels ?? []), ...(status?.openModels ?? [])]

  return (
    <div className="space-y-3 text-xs text-slate-200">
      {/* Engine Banner */}
      <div className="rounded-xl border border-amber-500/35 bg-gradient-to-br from-[#1a0f0a] via-[#0f101d] to-[#090d16] p-4">
        <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <ShieldAlert className="size-4 text-amber-400" />
            <span className="text-sm font-bold text-white">Cybersecurity &amp; Hacking — Equipos Defensivos &amp; Repos GitHub</span>
          </div>
          <Button type="button" size="xs" variant="outline" onClick={() => void loadStatus()}>
            <RefreshCw className="mr-1 size-3" /> Detectar Ollama
          </Button>
        </div>

        <div className="mb-3 grid grid-cols-1 gap-2 sm:grid-cols-2">
          <div className="rounded-lg border border-white/10 bg-black/30 p-2.5">
            <div className="mb-1 flex items-center gap-1.5 text-[10px] font-semibold uppercase tracking-wider text-amber-300">
              <Cpu className="size-3" /> Enrutador Dual Inteligente
            </div>
            <div className="text-[11px] text-slate-300">
              • <strong>Tareas básicas:</strong> LLM estándar (FreeLLMAPI / DeepSeek).<br />
              • <strong>Repos GitHub de ciberseguridad:</strong> <strong>Ollama local Uncensored/abierto</strong> (sin rechazos falsos).
            </div>
          </div>
          <div className="rounded-lg border border-white/10 bg-black/30 p-2.5">
            <div className="mb-1 text-[10px] font-semibold uppercase tracking-wider text-emerald-300">
              Modelo Local Uncensored (Ollama)
            </div>
            {allLocalModels.length > 0 ? (
              <select
                value={uncensoredModel}
                onChange={(e) => setUncensoredModel(e.target.value)}
                className="w-full rounded border border-white/15 bg-[#0f131c] px-2 py-1 text-xs text-white"
              >
                {allLocalModels.map((m) => (
                  <option key={m.name} value={m.name}>
                    {m.uncensored ? '🔓 Uncensored' : '🧩 Abierto'} · {m.name} ({m.sizeGb} GB)
                  </option>
                ))}
              </select>
            ) : (
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-[11px] text-amber-200">No hay modelo local uncensored instalado.</span>
                {onOpenTab ? (
                  <Button type="button" size="xs" onClick={() => onOpenTab('openmodel-ollama')}>
                    Ir a OpenModel &amp; Ollama
                  </Button>
                ) : null}
              </div>
            )}
          </div>
        </div>

        <label className="flex cursor-pointer items-center gap-2 rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-3 py-2 text-[11px] text-emerald-100">
          <input
            type="checkbox"
            checked={authorizedScope}
            onChange={(e) => setAuthorizedScope(e.target.checked)}
            className="accent-emerald-400"
          />
          <ShieldCheck className="size-3.5 shrink-0 text-emerald-300" />
          <span>
            Confirmo <strong>alcance autorizado</strong>: auditoría AppSec en repos propios, defensa Blue/Purple Team y laboratorios controlados.
          </span>
        </label>
      </div>

      {/* GitHub Repo Harvester */}
      <div className="rounded-xl border border-white/10 bg-[#090d16] p-4">
        <div className="mb-2 flex items-center gap-1.5 font-semibold text-white">
          <GitBranch className="size-3.5 text-indigo-300" /> Repositorios Públicos de Ciberseguridad (GitHub → Skill + Auto-Borrado)
        </div>
        <div className="mb-2 grid grid-cols-1 gap-1.5 sm:grid-cols-2">
          {(status?.curatedRepos ?? []).map((cr) => (
            <label
              key={cr.repo}
              className={`flex cursor-pointer items-start gap-2 rounded-lg border p-2 text-[11px] ${
                selectedRepos.includes(cr.repo) ? 'border-amber-400/60 bg-amber-500/10' : 'border-white/10 bg-black/25'
              }`}
            >
              <input
                type="checkbox"
                checked={selectedRepos.includes(cr.repo)}
                onChange={() => toggleRepo(cr.repo)}
                className="mt-0.5 accent-amber-400"
              />
              <div className="min-w-0">
                <div className="truncate font-mono font-semibold text-amber-200">{cr.repo}</div>
                <div className="text-[10px] text-slate-400">{cr.description}</div>
              </div>
            </label>
          ))}
        </div>

        <div className="mb-2 flex flex-wrap gap-2">
          <input
            value={customRepo}
            onChange={(e) => setCustomRepo(e.target.value)}
            placeholder="owner/repo o https://github.com/owner/repo"
            className="min-w-[200px] flex-1 rounded border border-white/15 bg-[#0f131c] px-2.5 py-1 text-xs text-white"
          />
          <Button type="button" size="xs" disabled={ingestBusy || !customRepo.trim() || !authorizedScope} onClick={() => void ingestSingleRepo(customRepo)}>
            {ingestBusy ? 'Procesando...' : 'Aprender Repo → Skill'}
          </Button>
        </div>

        <div className="flex flex-wrap gap-2">
          <input
            value={repoQuery}
            onChange={(e) => setRepoQuery(e.target.value)}
            placeholder="Buscar repos en GitHub (ej: owasp, docker hardening, sast)..."
            className="min-w-[200px] flex-1 rounded border border-white/15 bg-[#0f131c] px-2.5 py-1 text-xs text-white"
          />
          <Button type="button" size="xs" variant="outline" onClick={() => void searchRepos()}>
            <Search className="mr-1 size-3" /> Buscar GitHub
          </Button>
        </div>

        {searchResults.length > 0 ? (
          <div className="mt-2 max-h-40 space-y-1 overflow-auto">
            {searchResults.map((sr) => (
              <div key={sr.repo} className="flex items-center justify-between gap-2 rounded border border-white/10 bg-black/30 px-2 py-1 text-[10px]">
                <div className="min-w-0">
                  <span className="font-mono font-semibold text-sky-300">{sr.repo}</span>{' '}
                  <span className="text-amber-300">★{sr.stars}</span>
                  <div className="truncate text-slate-400">{sr.description}</div>
                </div>
                <Button type="button" size="xs" variant="outline" disabled={ingestBusy || !authorizedScope} onClick={() => void ingestSingleRepo(sr.repo)}>
                  Aprender
                </Button>
              </div>
            ))}
          </div>
        ) : null}

        {ingestMsg ? <div className="mt-2 rounded border border-cyan-500/30 bg-cyan-500/10 px-2.5 py-1.5 text-[11px] text-cyan-200">{ingestMsg}</div> : null}
      </div>

      {/* Team Builder */}
      <div className="rounded-xl border border-white/10 bg-[#090d16] p-4">
        <div className="mb-2 font-semibold text-white">Constructor de Equipos de Ciberseguridad</div>
        <div className="mb-2 grid grid-cols-1 gap-1.5 sm:grid-cols-2">
          {(status?.teamPresets ?? []).map((p) => (
            <button
              key={p.id}
              type="button"
              onClick={() => {
                setPresetId(p.id)
                setGoal(p.defaultGoal)
                setSelectedRepos(p.defaultRepos)
              }}
              className={`rounded-lg border p-2 text-left ${
                presetId === p.id ? 'border-amber-400/70 bg-amber-500/15 text-white' : 'border-white/10 bg-white/[0.03] text-slate-300'
              }`}
            >
              <div className="font-semibold">{p.label}</div>
              <div className="text-[10px] text-slate-400">{p.description}</div>
            </button>
          ))}
        </div>

        <div className="mb-2 grid grid-cols-1 gap-2 sm:grid-cols-4">
          <input
            value={goal}
            onChange={(e) => setGoal(e.target.value)}
            placeholder="Misión defensiva / auditoría..."
            className="rounded border border-white/15 bg-[#0f131c] px-2.5 py-1.5 text-xs text-white sm:col-span-2"
          />
          <input
            value={teamName}
            onChange={(e) => setTeamName(e.target.value)}
            placeholder="Nombre equipo (opcional)"
            className="rounded border border-white/15 bg-[#0f131c] px-2.5 py-1.5 text-xs text-white"
          />
          <div className="flex gap-1.5">
            <select
              value={targetLanguage}
              onChange={(e) => setTargetLanguage(e.target.value)}
              className="flex-1 rounded border border-white/15 bg-[#0f131c] px-2 py-1.5 text-xs text-white"
            >
              <option value="es">🇪🇸 ES</option>
              <option value="en">🇺🇸 EN</option>
              <option value="pt">🇧🇷 PT</option>
              <option value="fr">🇫🇷 FR</option>
              <option value="de">🇩🇪 DE</option>
              <option value="zh">🇨🇳 ZH</option>
              <option value="ja">🇯🇵 JA</option>
            </select>
            <input
              type="number"
              min={3}
              max={8}
              value={teamSize}
              onChange={(e) => setTeamSize(Number(e.target.value) || 6)}
              className="w-12 rounded border border-white/15 bg-[#0f131c] text-center text-xs text-white"
            />
          </div>
        </div>

        <AndromedaPreflightHelper
          goal={goal}
          contextModule="cyber"
          bridgeFetch={bridgeFetch}
          onApplyGoal={(txt) => setGoal(txt)}
          language={targetLanguage}
        />

        <div className="flex flex-wrap items-center gap-3">
          <label className="flex items-center gap-1.5 text-[11px] text-slate-300">
            <input type="checkbox" checked={includeWeb} onChange={(e) => setIncludeWeb(e.target.checked)} className="accent-amber-400" />
            Sumar búsqueda web defensiva (Blood Browser)
          </label>
          <Button type="button" size="sm" disabled={Boolean(jobId) || !authorizedScope} onClick={() => void startTeam()}>
            {jobId ? 'Construyendo equipo...' : 'Crear Equipo de Ciberseguridad'}
          </Button>
        </div>

        {job ? (
          <div className="mt-3 rounded-lg border border-white/10 bg-black/40 p-3">
            <div className="mb-1 flex justify-between text-[11px]">
              <span className="font-semibold text-white">{job.phase || job.status}</span>
              <span className="text-amber-300">{job.progress ?? 0}%</span>
            </div>
            {job.cleanup ? (
              <div className="mb-2 flex items-center gap-1.5 text-[10px] text-emerald-300">
                <Trash2 className="size-3" /> Repos temporales borrados: {job.cleanup.removed_files} arch. ({job.cleanup.freed_mb} MB liberados)
              </div>
            ) : null}
            {job.error ? <div className="text-rose-300">❌ {job.error}</div> : null}
            {job.logs ? (
              <pre className="max-h-24 overflow-auto whitespace-pre-wrap font-mono text-[10px] text-slate-300">{job.logs.join('\n')}</pre>
            ) : null}
            {job.result ? (
              <div className="mt-2 space-y-2 border-t border-white/10 pt-2">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-bold text-amber-200">
                    {job.result.teamName} · {job.result.skills.length} skills · Modelo: {job.result.uncensoredModel}
                  </span>
                  <Button type="button" size="xs" onClick={() => void deployTeam(job.result!.teamId)}>
                    <Rocket className="mr-1 size-3" /> Desplegar Equipo
                  </Button>
                </div>
                {deployMsg ? <div className="text-[11px] text-emerald-300">{deployMsg}</div> : null}
                <div className="grid grid-cols-1 gap-1.5 sm:grid-cols-3">
                  {job.result.team.map((m) => (
                    <div key={m.name} className="rounded border border-white/10 bg-white/[0.03] p-2">
                      <div className="font-bold text-amber-200">{m.name}</div>
                      <div className="text-[10px] text-white">{m.nickname}</div>
                    </div>
                  ))}
                </div>
              </div>
            ) : null}
          </div>
        ) : null}
      </div>

      <div className="space-y-2.5 rounded-lg border border-fuchsia-500/30 bg-[#120b1f] p-3 text-xs">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="font-bold text-fuchsia-200">🔥 Heretic Abliteration & Modelos Pre-Abliterados (1 Clic)</div>
          <Button type="button" size="xs" variant="outline" onClick={() => void loadHereticStatus()} className="gap-1">
            <RefreshCw className="size-3" /> Hardware
          </Button>
        </div>
        {hereticStatus?.recommendation ? (
          <div className="text-[11px] text-slate-300">{hereticStatus.recommendation}</div>
        ) : null}
        <div className="grid grid-cols-1 gap-1.5 sm:grid-cols-2">
          {(hereticStatus?.catalog || []).map((m) => (
            <div key={m.ollamaName} className="flex items-center justify-between gap-2 rounded border border-white/10 bg-white/[0.03] p-2">
              <div className="min-w-0">
                <div className="truncate font-semibold text-white">{m.label}</div>
                <div className="text-[10px] text-slate-400">
                  {m.sizeGb} GB · min {m.minRamGb} GB RAM · {m.installed ? 'Instalado' : m.fitsHardware ? 'Compatible' : 'Excede RAM'}
                </div>
              </div>
              {m.installed ? (
                <span className="rounded bg-emerald-500/20 px-1.5 py-0.5 text-[10px] text-emerald-300">OK</span>
              ) : (
                <Button
                  type="button"
                  size="xs"
                  variant="outline"
                  disabled={!m.fitsHardware}
                  onClick={() => void pullHereticModel(m.ollamaName)}
                >
                  Instalar
                </Button>
              )}
            </div>
          ))}
        </div>
        {hereticPullMsg ? <div className="text-[10px] text-fuchsia-200">{hereticPullMsg}</div> : null}
        <div className="flex flex-wrap items-center gap-2 border-t border-white/10 pt-2">
          <input
            value={hereticRepo}
            onChange={(e) => setHereticRepo(e.target.value)}
            placeholder="org/modelo HuggingFace"
            className="min-w-[180px] flex-1 rounded border border-white/15 bg-[#090d16] px-2 py-1 text-xs text-white"
          />
          <select
            value={hereticPreset}
            onChange={(e) => setHereticPreset(e.target.value as 'default' | 'noslop' | 'terse' | 'nosyco')}
            className="rounded border border-white/15 bg-[#090d16] px-2 py-1 text-xs text-white"
          >
            <option value="default">default</option>
            <option value="noslop">noslop</option>
            <option value="terse">terse</option>
            <option value="nosyco">nosyco</option>
          </select>
          <Button type="button" size="xs" onClick={() => void generateHereticPlan()}>
            Generar Receta Heretic
          </Button>
        </div>
        {hereticPlan ? (
          <div className="space-y-1 rounded border border-white/10 bg-[#090d16] p-2 font-mono text-[10px] text-slate-200">
            {hereticPlan.error ? (
              <div className="text-rose-300">{hereticPlan.error}</div>
            ) : (
              <>
                <div>{hereticPlan.installCommand}</div>
                <div className="text-emerald-300">{hereticPlan.runCommand}</div>
                <div>{hereticPlan.ollamaCreateCommand}</div>
                {hereticPlan.hardwareWarning ? <div className="font-sans text-amber-300">{hereticPlan.hardwareWarning}</div> : null}
              </>
            )}
          </div>
        ) : null}
      </div>
    </div>
  )
}
