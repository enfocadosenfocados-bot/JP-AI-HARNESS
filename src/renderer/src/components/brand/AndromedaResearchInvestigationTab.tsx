import React, { useCallback, useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { FlaskConical, Globe2, Microscope, RefreshCw, Rocket, Sparkles, Trash2 } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { bridgeFetch } from '@/lib/andromeda-bridge'
import { AndromedaPreflightHelper } from '@/components/brand/AndromedaSlashBar'

type Preset = { id: string; label: string; description: string; defaultTopic: string; sources: string[] }
type RegionOpt = { id: string; label: string; codes: string }
type LangOpt = { code: string; name: string; flag: string }
type DbOpt = { id: string; label: string }

type LabSummary = {
  labId: string
  labName: string
  topic: string
  domainLabel: string
  iteration: number
  papersCount: number
  regionCounts: Record<string, number>
  deployed: boolean
  skillsCount: number
  teamSize: number
}

type LabResult = {
  labId: string
  labName: string
  topic: string
  iteration: number
  papersCount: number
  regionCounts?: Record<string, number>
  dbCounts?: Record<string, number>
  dossier?: string
  nextIterationQueries?: string[]
  skills?: Array<{ slug: string; title: string; sourcesCount: number }>
  team?: Array<{ name: string; nickname: string; focus: string; skills: string[] }>
  papers?: Array<{ source: string; id: string; title: string; year: string; region: string; lang: string; url: string; citations?: number }>
  cleanup?: { removed_files: number; freed_mb: number; temp_dir_deleted: boolean }
  deployed?: boolean
}

type JobSnap = {
  ok?: boolean
  jobId?: string
  labId?: string
  status?: 'running' | 'completed' | 'failed'
  phase?: string
  progress?: number
  elapsedSeconds?: number
  etaSeconds?: number
  logs?: string[]
  cleanup?: { removed_files: number; freed_mb: number; temp_dir_deleted: boolean }
  result?: LabResult
  error?: string
}

const ALL_LANGS = ['es', 'en', 'zh', 'fr', 'de', 'ja', 'pt']

export function AndromedaResearchInvestigationTab(): React.JSX.Element {
  const { i18n } = useTranslation()
  const detectedLang = (i18n.language || 'es').split('-')[0].toLowerCase()

  const [presets, setPresets] = useState<Preset[]>([])
  const [regionsList, setRegionsList] = useState<RegionOpt[]>([])
  const [languagesList, setLanguagesList] = useState<LangOpt[]>([])
  const [databasesList, setDatabasesList] = useState<DbOpt[]>([])
  const [labs, setLabs] = useState<LabSummary[]>([])

  const [domainId, setDomainId] = useState('oncology-medicine')
  const [topic, setTopic] = useState('inmunoterapia dirigida y moleculas prometedoras contra el cancer')
  const [labName, setLabName] = useState('')
  const [teamSize, setTeamSize] = useState(6)
  const [targetLanguage, setTargetLanguage] = useState(ALL_LANGS.includes(detectedLang) ? detectedLang : 'es')
  const [selectedRegions, setSelectedRegions] = useState<string[]>(['china_asia', 'europe', 'americas', 'global'])
  const [selectedSources, setSelectedSources] = useState<string[]>([
    'pubmed',
    'clinicaltrials',
    'openalex',
    'europepmc',
    'arxiv',
    'crossref',
    'multilingual_web'
  ])
  const [searchLangs, setSearchLangs] = useState<string[]>(['es', 'en', 'zh', 'fr', 'de'])
  const [includeBaidu, setIncludeBaidu] = useState(true)
  const [useBrowser, setUseBrowser] = useState(true)

  const [jobId, setJobId] = useState('')
  const [job, setJob] = useState<JobSnap | null>(null)
  const [evolveFocus, setEvolveFocus] = useState('')
  const [deployMsg, setDeployMsg] = useState('')
  const [refreshHours, setRefreshHours] = useState(72)

  const loadMeta = useCallback(async () => {
    try {
      const [pr, lr] = await Promise.all([
        bridgeFetch(`/research-lab/presets`),
        bridgeFetch(`/research-lab/labs`)
      ])
      const pd = (await pr.json()) as {
        presets?: Preset[]
        regions?: RegionOpt[]
        languages?: LangOpt[]
        databases?: DbOpt[]
      }
      const ld = (await lr.json()) as { labs?: LabSummary[] }
      setPresets(pd.presets ?? [])
      setRegionsList(pd.regions ?? [])
      setLanguagesList(pd.languages ?? [])
      setDatabasesList(pd.databases ?? [])
      setLabs(ld.labs ?? [])
    } catch {
      // ignore
    }
  }, [])

  useEffect(() => {
    void loadMeta()
  }, [loadMeta])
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
        const r = await bridgeFetch(`/research-lab/status/${encodeURIComponent(jobId)}`)
        const d = (await r.json()) as JobSnap
        setJob(d)
        if (d.status === 'completed' || d.status === 'failed') {
          setJobId('')
          void loadMeta()
        }
      } catch {
        // retry on next tick
      }
    }, 1800)
    return () => window.clearInterval(timer)
  }, [jobId, loadMeta])

  const toggleItem = (list: string[], item: string, setter: (v: string[]) => void): void => {
    setter(list.includes(item) ? list.filter((x) => x !== item) : [...list, item])
  }

  const startResearch = async (): Promise<void> => {
    if (!topic.trim()) return
    setDeployMsg('')
    setJob({ status: 'running', phase: 'Iniciando investigación científica global...', progress: 5, logs: [] })
    try {
      const r = await bridgeFetch(`/research-lab/start`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        topic: topic.trim(),
        domainId,
        labName: labName.trim(),
        teamSize,
        targetLanguage,
        regions: selectedRegions,
        sources: selectedSources,
        searchLanguages: searchLangs,
        includeBaidu,
        useBrowser
      })
    })
      const d = (await r.json().catch(() => ({}))) as { ok?: boolean; jobId?: string; error?: string }
      if (r.ok && d.ok && d.jobId) {
        setJobId(d.jobId)
      } else {
        setJob({ status: 'failed', error: d.error ?? `HTTP ${r.status}` })
      }
    } catch (err) {
      setJob({ status: 'failed', error: err instanceof Error ? err.message : String(err) })
    }
  }

  const evolveLab = async (targetLabId: string, focus?: string): Promise<void> => {
    setDeployMsg('')
    setJob({ status: 'running', phase: 'Evolucionando laboratorio científico...', progress: 5, logs: [] })
    try {
      const r = await bridgeFetch(`/research-lab/evolve`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          labId: targetLabId,
          focusPrompt: focus ?? evolveFocus.trim(),
          targetLanguage,
          includeBaidu,
          useBrowser
        })
      })
      const d = (await r.json().catch(() => ({}))) as { ok?: boolean; jobId?: string; error?: string }
      if (r.ok && d.ok && d.jobId) {
        setJobId(d.jobId)
        setEvolveFocus('')
      } else {
        setJob({ status: 'failed', error: d.error ?? `HTTP ${r.status}` })
      }
    } catch (err) {
      setJob({ status: 'failed', error: err instanceof Error ? err.message : String(err) })
    }
  }

  const deployTeam = async (targetLabId: string): Promise<void> => {
    setDeployMsg('Desplegando equipo científico e inyectando skills...')
    try {
      const r = await bridgeFetch(`/research-lab/deploy`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ labId: targetLabId })
      })
      const d = (await r.json().catch(() => ({}))) as { ok?: boolean; botsCreated?: number; skillsInjected?: number; error?: string }
      if (r.ok && d.ok) {
        setDeployMsg(`OK: Equipo desplegado: ${d.botsCreated} investigadores creados y ${d.skillsInjected} skills científicas inyectadas.`)
        await bridgeFetch(`/research-lab/auto-refresh`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ labId: targetLabId, intervalHours: refreshHours })
        })
        void loadMeta()
      } else {
        setDeployMsg(`Error: ${d.error ?? `HTTP ${r.status}`}`)
      }
    } catch (err) {
      setDeployMsg(`Error: ${err instanceof Error ? err.message : String(err)}`)
    }
  }

  const cancelResearchJob = async (): Promise<void> => {
    if (!jobId) return
    try {
      await bridgeFetch(`/research-lab/cancel`, {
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

  const deleteLab = async (labId: string): Promise<void> => {
    try {
      await bridgeFetch(`/research-lab/delete`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ labId })
      })
      setDeployMsg(`Laboratorio eliminado: ${labId}`)
      void loadMeta()
    } catch (err) {
      setDeployMsg(String(err))
    }
  }

  const res = job?.result

  return (
    <div className="min-w-0 space-y-3 overflow-x-hidden text-xs text-slate-200">
      <div className="min-w-0 overflow-hidden rounded-xl border border-cyan-500/30 bg-gradient-to-br from-[#071521] via-[#0a1020] to-[#090d16] p-4">
        <div className="mb-1.5 flex min-w-0 flex-wrap items-center justify-between gap-2">
          <div className="flex min-w-0 flex-wrap items-center gap-2">
            <Microscope className="size-4 text-cyan-300" />
            <span className="text-sm font-bold text-white">Research &amp; Investigation — Ciencia Global Multi-País</span>
            <span className="rounded-full border border-cyan-400/30 bg-cyan-500/10 px-2 py-0.5 text-[10px] font-semibold text-cyan-200">
              PubMed · ClinicalTrials · OpenAlex CN/EU/US · arXiv · Blood Browser
            </span>
          </div>
          <Button type="button" size="xs" variant="outline" onClick={() => void loadMeta()}>
            <RefreshCw className="mr-1 size-3" /> Recargar
          </Button>
        </div>
        <p className="mb-3 text-[11px] leading-relaxed text-slate-300">
          Cruza investigaciones reales de <strong>China, Asia, Europa y América</strong> en múltiples idiomas, traduce cada descubrimiento, ensayo clínico o molécula a tu idioma, genera <strong>Equipos Científicos especializados</strong> (no organigramas comerciales), evoluciona por iteraciones (<code>v1 → v2 → v3…</code>) y <strong>borra todo lo descargado al terminar</strong>.
        </p>

        {/* Presets */}
        <div className="mb-3 grid grid-cols-1 gap-1.5 sm:grid-cols-2 lg:grid-cols-3">
          {presets.map((p) => (
            <button
              key={p.id}
              type="button"
              onClick={() => {
                setDomainId(p.id)
                setTopic(p.defaultTopic)
                setSelectedSources(p.sources)
              }}
              className={`rounded-lg border p-2 text-left transition ${
                domainId === p.id
                  ? 'border-cyan-400/70 bg-cyan-500/15 text-white'
                  : 'border-white/10 bg-white/[0.03] text-slate-300 hover:border-white/25'
              }`}
            >
              <div className="text-[11px] font-semibold">{p.label}</div>
              <div className="mt-0.5 line-clamp-2 text-[10px] text-slate-400">{p.description}</div>
            </button>
          ))}
        </div>

        {/* Query & Team Inputs */}
        <div className="mb-2 grid grid-cols-1 gap-2 sm:grid-cols-4">
          <input
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
            placeholder="Ej: inmunoterapia contra el cáncer, optimización molecular, exoplanetas..."
            className="rounded-md border border-white/15 bg-[#0f131c] px-2.5 py-1.5 text-xs text-white sm:col-span-2"
          />
          <input
            value={labName}
            onChange={(e) => setLabName(e.target.value)}
            placeholder="Nombre del Lab (opcional)"
            className="rounded-md border border-white/15 bg-[#0f131c] px-2.5 py-1.5 text-xs text-white"
          />
          <div className="flex gap-1.5">
            <select
              value={targetLanguage}
              onChange={(e) => setTargetLanguage(e.target.value)}
              className="flex-1 rounded-md border border-white/15 bg-[#0f131c] px-2 py-1.5 text-xs text-white"
              title="Idioma destino de traducción y skills"
            >
              {(languagesList.length ? languagesList : ALL_LANGS.map((c) => ({ code: c, name: c.toUpperCase(), flag: '🌐' }))).map((l) => (
                <option key={l.code} value={l.code}>
                  {l.flag} {l.name}
                </option>
              ))}
            </select>
            <input
              type="number"
              min={3}
              max={10}
              value={teamSize}
              onChange={(e) => setTeamSize(Number(e.target.value) || 6)}
              className="w-14 rounded-md border border-white/15 bg-[#0f131c] px-2 py-1.5 text-center text-xs text-white"
              title="Cantidad de investigadores"
            />
          </div>
        </div>

        {/* Regions */}
        <div className="mb-2 flex flex-wrap items-center gap-1.5 text-[10px]">
          <span className="mr-1 font-semibold text-slate-400">
            <Globe2 className="mr-1 inline size-3" /> Regiones:
          </span>
          {(regionsList.length
            ? regionsList
            : [
                { id: 'china_asia', label: '🇨🇳 China & Asia', codes: 'CN|JP|KR' },
                { id: 'europe', label: '🇪🇺 Europa', codes: 'DE|FR|GB|ES' },
                { id: 'americas', label: '🌎 América', codes: 'US|CA|BR|MX' },
                { id: 'global', label: '🌍 Global', codes: '' }
              ]
          ).map((r) => (
            <button
              key={r.id}
              type="button"
              onClick={() => toggleItem(selectedRegions, r.id, setSelectedRegions)}
              className={`rounded-full border px-2.5 py-0.5 transition ${
                selectedRegions.includes(r.id)
                  ? 'border-emerald-400/60 bg-emerald-500/20 text-emerald-200'
                  : 'border-white/15 bg-slate-800/70 text-slate-300 hover:bg-slate-700/70'
              }`}
            >
              {r.label}
            </button>
          ))}
        </div>

        {/* Search Languages */}
        <div className="mb-2 flex min-w-0 flex-wrap items-center gap-1.5 text-[10px]">
          <span className="mr-1 font-semibold text-slate-400">Idiomas búsqueda:</span>
          {ALL_LANGS.map((lg) => (
            <button
              key={lg}
              type="button"
              onClick={() => toggleItem(searchLangs, lg, setSearchLangs)}
              className={`rounded border px-2 py-0.5 uppercase transition ${
                searchLangs.includes(lg)
                  ? 'border-sky-400/60 bg-sky-500/20 text-sky-200'
                  : 'border-white/15 bg-slate-800/70 text-slate-300 hover:bg-slate-700/70'
              }`}
            >
              {lg === 'zh' ? 'ZH/Baidu' : lg}
            </button>
          ))}
          <label className="ml-2 flex items-center gap-1 text-slate-300">
            <input type="checkbox" checked={includeBaidu} onChange={(e) => setIncludeBaidu(e.target.checked)} className="accent-cyan-400" />
            Baidu (CN)
          </label>
          <label className="flex items-center gap-1 text-slate-300">
            <input type="checkbox" checked={useBrowser} onChange={(e) => setUseBrowser(e.target.checked)} className="accent-rose-400" />
            Blood Browser JS
          </label>
        </div>

        {/* Databases */}
        <div className="mb-3 flex flex-wrap items-center gap-2 text-[10px] text-slate-300">
          {databasesList.map((db) => (
            <label key={db.id} className="flex items-center gap-1 rounded border border-white/10 bg-black/25 px-2 py-1">
              <input
                type="checkbox"
                checked={selectedSources.includes(db.id)}
                onChange={() => toggleItem(selectedSources, db.id, setSelectedSources)}
                className="accent-cyan-400"
              />
              {db.label}
            </label>
          ))}
        </div>

        <AndromedaPreflightHelper
          goal={topic}
          contextModule="research"
          bridgeFetch={bridgeFetch}
          onApplyGoal={(txt) => setTopic(txt)}
          language={targetLanguage}
        />

        <div className="flex flex-wrap items-center gap-2">
          <Button type="button" size="sm" disabled={Boolean(jobId) || !topic.trim()} onClick={() => void startResearch()}>
            <FlaskConical className="mr-1.5 size-3.5" />
            {jobId ? 'Investigando bases globales...' : 'Investigar y Armar Equipo Científico'}
          </Button>
          <select
            value={refreshHours}
            onChange={(e) => setRefreshHours(Number(e.target.value))}
            className="rounded-md border border-white/15 bg-[#0f131c] px-2 py-1.5 text-[11px] text-white"
          >
            <option value={24}>Auto-vigilancia: 24h</option>
            <option value={72}>Auto-vigilancia: 72h</option>
            <option value={168}>Auto-vigilancia: 7 días</option>
            <option value={0}>Solo manual</option>
          </select>
        </div>
      </div>

      {/* Live Job Panel */}
      {job ? (
        <div className="rounded-xl border border-white/10 bg-[#090d16] p-3">
          <div className="mb-1 flex items-center justify-between text-[11px]">
            <span className="font-semibold text-white">{job.phase || job.status}</span>
            <div className="flex items-center gap-2">
              <span className="text-cyan-300">
                {job.progress ?? 0}% {job.status === 'running' ? `· ETA ~${job.etaSeconds ?? 0}s` : ''}
              </span>
              {job.status === 'running' && jobId ? (
                <Button type="button" size="xs" variant="outline" onClick={() => void cancelResearchJob()}>
                  Cancelar
                </Button>
              ) : null}
            </div>
          </div>
          <div className="mb-2 h-1.5 w-full overflow-hidden rounded-full bg-white/10">
            <div className="h-full bg-gradient-to-r from-cyan-400 to-emerald-400 transition-all" style={{ width: `${job.progress ?? 0}%` }} />
          </div>
          {job.cleanup ? (
            <div className="mb-2 flex items-center gap-1.5 rounded border border-emerald-500/30 bg-emerald-500/10 px-2 py-1 text-[10px] text-emerald-200">
              <Trash2 className="size-3" />
              Auto-Limpieza completada: {job.cleanup.removed_files} archivos temporales eliminados ({job.cleanup.freed_mb} MB liberados) · Disco limpio: {job.cleanup.temp_dir_deleted ? '✅' : '⚠️'}
            </div>
          ) : null}
          {job.error ? <div className="text-rose-300">❌ {job.error}</div> : null}
          {job.logs && job.logs.length > 0 ? (
            <pre className="max-h-28 overflow-auto whitespace-pre-wrap rounded bg-black/40 p-2 font-mono text-[10px] text-slate-300">
              {job.logs.join('\n')}
            </pre>
          ) : null}
        </div>
      ) : null}

      {/* Result View */}
      {res ? (
        <div className="space-y-3 rounded-xl border border-emerald-500/25 bg-[#081018] p-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <div className="text-sm font-bold text-white">
                {res.labName} · Iteración v{res.iteration}
              </div>
              <div className="text-[11px] text-emerald-300">
                {res.papersCount} registros reales · China/Asia: {res.regionCounts?.china_asia ?? 0} · Europa: {res.regionCounts?.europe ?? 0} · América: {res.regionCounts?.americas ?? 0} · Global: {res.regionCounts?.global ?? 0}
              </div>
            </div>
            <div className="flex flex-wrap gap-2">
              <Button type="button" size="sm" onClick={() => void deployTeam(res.labId)}>
                <Rocket className="mr-1 size-3.5" /> Desplegar Equipo Científico
              </Button>
            </div>
          </div>
          {deployMsg ? <div className="rounded border border-emerald-400/30 bg-emerald-500/10 px-2.5 py-1.5 text-[11px] text-emerald-200">{deployMsg}</div> : null}

          {/* Team Cards */}
          <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-3">
            {(res.team ?? []).map((m) => (
              <div key={m.name} className="rounded-lg border border-white/10 bg-black/30 p-2.5">
                <div className="font-bold text-cyan-200">{m.name}</div>
                <div className="text-[10px] font-medium text-white">{m.nickname}</div>
                <div className="mt-1 text-[10px] text-slate-400">{m.focus}</div>
              </div>
            ))}
          </div>

          {/* Evolution Controls */}
          <div className="flex flex-wrap items-center gap-2 rounded-lg border border-cyan-500/20 bg-cyan-500/5 p-2.5">
            <Sparkles className="size-3.5 text-cyan-300" />
            <input
              value={evolveFocus}
              onChange={(e) => setEvolveFocus(e.target.value)}
              placeholder={res.nextIterationQueries?.[0] || 'Siguiente hipótesis o molécula a profundizar...'}
              className="min-w-[200px] flex-1 rounded border border-white/15 bg-[#0f131c] px-2 py-1 text-[11px] text-white"
            />
            <Button type="button" size="xs" disabled={Boolean(jobId)} onClick={() => void evolveLab(res.labId)}>
              Profundizar → v{(res.iteration || 1) + 1}
            </Button>
          </div>

          {/* Dossier Preview */}
          <details open className="rounded-lg border border-white/10 bg-black/40 p-3">
            <summary className="cursor-pointer font-semibold text-white">📄 Dossier Científico Traducido &amp; Matriz Multi-País</summary>
            <pre className="mt-2 max-h-80 overflow-auto whitespace-pre-wrap font-mono text-[10px] text-slate-200">
              {res.dossier}
            </pre>
          </details>
        </div>
      ) : null}

      {/* Saved Labs */}
      {labs.length > 0 ? (
        <div className="rounded-xl border border-white/10 bg-[#090d16] p-3">
          <div className="mb-2 font-semibold text-white">Laboratorios Guardados ({labs.length})</div>
          <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
            {labs.slice(0, 6).map((l) => (
              <div key={l.labId} className="flex min-w-0 items-center justify-between gap-2 overflow-hidden rounded-lg border border-white/10 bg-black/30 p-2">
                <div className="min-w-0">
                  <div className="truncate font-semibold text-cyan-200">{l.labName} (v{l.iteration})</div>
                  <div className="truncate text-[10px] text-slate-400">{l.papersCount} citas · {l.teamSize} bots · {l.deployed ? '✅ Desplegado' : 'Borrador'}</div>
                </div>
                <div className="flex shrink-0 gap-1">
                  <Button type="button" size="xs" variant="outline" disabled={Boolean(jobId)} onClick={() => void evolveLab(l.labId)}>
                    +v{l.iteration + 1}
                  </Button>
                  <Button type="button" size="xs" variant="outline" onClick={() => void deployTeam(l.labId)}>
                    Desplegar
                  </Button>
                  <Button type="button" size="xs" variant="outline" title="Eliminar laboratorio" onClick={() => void deleteLab(l.labId)}>
                    <Trash2 className="size-3 text-rose-300" />
                  </Button>
                </div>
              </div>
            ))}
          </div>
        </div>
      ) : null}
    </div>
  )
}
