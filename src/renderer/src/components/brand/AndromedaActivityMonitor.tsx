import React, { useCallback, useEffect, useState } from 'react'
import { createPortal } from 'react-dom'
import {
  Activity,
  AlertTriangle,
  ArrowUpRight,
  CalendarClock,
  CheckCircle2,
  Cpu,
  HardDrive,
  Loader2,
  Play,
  RefreshCw,
  Timer,
  X
} from 'lucide-react'
import { bridgeFetch, getBridgeConfig } from '@/lib/andromeda-bridge'
import { useAndromedaI18n } from '@/i18n/andromeda-i18n'

type LiveTask = {
  id: string
  module: string
  moduleLabel: string
  title: string
  status: string
  progress: number
  phase: string
  elapsedSeconds: number
  etaSeconds: number
  logs: string[]
  summary: string
  createdAt: string
  finishedAt: string
  tabTarget: string
}

type UpcomingSchedule = {
  id: string
  scheduleId: string
  kind: string
  kindLabel: string
  name: string
  intervalHours: number
  runsCount: number
  lastRunAt: string
  nextRunAt: string
  etaUntilRunSeconds: number
  lastStatus: string
  lastSkillsCount: number
  lastRefreshedSkills: Array<{ skillSlug?: string; sources?: number; targetLanguage?: string }>
  tabTarget: string
}

type LiveActivityResponse = {
  ok: boolean
  generatedAt: string
  activeCount: number
  overallProgress: number
  maxEtaSeconds: number
  headline: string
  activeTasks: LiveTask[]
  recentTasks: LiveTask[]
  upcomingSchedules: UpcomingSchedule[]
  system: {
    hostname: string
    cpuCount: number
    load1m: number
    load5m: number
    memUsedGb: number
    memTotalGb: number
    memPercent: number
    uptimeSeconds: number
    activeModel: string
    leanCtxEnabled: boolean
    tenantSlug: string
  }
}

function formatDuration(sec: number): string {
  const s = Math.max(0, Math.round(sec))
  if (s < 60) return `${s}s`
  if (s < 3600) {
    const m = Math.floor(s / 60)
    const r = s % 60
    return r > 0 ? `${m}m ${r}s` : `${m}m`
  }
  const h = Math.floor(s / 3600)
  const m = Math.floor((s % 3600) / 60)
  return m > 0 ? `${h}h ${m}m` : `${h}h`
}

function formatRelativeTime(iso: string, isEs: boolean): string {
  if (!iso) return '—'
  const ts = Date.parse(iso)
  if (!Number.isFinite(ts)) return '—'
  const diff = Math.round((Date.now() - ts) / 1000)
  if (diff < 60) return isEs ? `hace ${Math.max(0, diff)}s` : `${Math.max(0, diff)}s ago`
  if (diff < 3600) return isEs ? `hace ${Math.floor(diff / 60)}m` : `${Math.floor(diff / 60)}m ago`
  if (diff < 86400) return isEs ? `hace ${Math.floor(diff / 3600)}h` : `${Math.floor(diff / 3600)}h ago`
  return isEs ? `hace ${Math.floor(diff / 86400)}d` : `${Math.floor(diff / 86400)}d ago`
}

export function AndromedaActivityMonitor(): React.JSX.Element {
  const { lang } = useAndromedaI18n()
  const isEs = lang === 'es'
  const [open, setOpen] = useState(false)
  const [data, setData] = useState<LiveActivityResponse | null>(null)
  const [offline, setOffline] = useState(false)
  const [triggeringId, setTriggeringId] = useState<string | null>(null)
  const [bridgeMode, setBridgeMode] = useState<'local' | 'cloud'>(() => getBridgeConfig().mode)

  const fetchLive = useCallback(async () => {
    try {
      const r = await bridgeFetch('/activity/live')
      if (!r.ok) {
        setOffline(true)
        return
      }
      const d = (await r.json()) as LiveActivityResponse
      if (d && d.ok) {
        setData(d)
        setOffline(false)
      }
    } catch {
      setOffline(true)
    }
  }, [])

  useEffect(() => {
    const onOpen = (): void => {
      setOpen(true)
      void fetchLive()
    }
    const onRefresh = (): void => {
      void fetchLive()
    }
    const onBridgeChanged = (): void => {
      setBridgeMode(getBridgeConfig().mode)
      void fetchLive()
    }
    window.addEventListener('andromeda:open-activity-monitor', onOpen)
    window.addEventListener('andromeda:activity-refresh', onRefresh)
    window.addEventListener('andromeda:bridge-changed', onBridgeChanged)
    return () => {
      window.removeEventListener('andromeda:open-activity-monitor', onOpen)
      window.removeEventListener('andromeda:activity-refresh', onRefresh)
      window.removeEventListener('andromeda:bridge-changed', onBridgeChanged)
    }
  }, [fetchLive])

  useEffect(() => {
    void fetchLive()
    const hasActive = (data?.activeCount ?? 0) > 0
    const intervalMs = open || hasActive ? 2500 : 12000
    const id = window.setInterval(() => void fetchLive(), intervalMs)
    return () => window.clearInterval(id)
  }, [open, data?.activeCount, fetchLive])

  const openModuleTab = (tabTarget: string): void => {
    setOpen(false)
    window.dispatchEvent(new CustomEvent('andromeda:open-tab', { detail: tabTarget }))
  }

  const triggerRefreshSchedule = async (scheduleId: string): Promise<void> => {
    if (!scheduleId || triggeringId) return
    setTriggeringId(scheduleId)
    try {
      await bridgeFetch('/super-company/refresh-start', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ scheduleId })
      })
      window.dispatchEvent(new Event('andromeda:activity-refresh'))
      await fetchLive()
    } finally {
      setTriggeringId(null)
    }
  }

  const activeCount = data?.activeCount ?? 0
  const overallProgress = data?.overallProgress ?? 0
  const maxEta = data?.maxEtaSeconds ?? 0

  return (
    <>
      <button
        type="button"
        data-activity-monitor-trigger="true"
        onClick={() => {
          setOpen(true)
          void fetchLive()
        }}
        className={`inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded-md border px-1.5 py-0.5 text-[10.5px] font-semibold transition ${
          activeCount > 0
            ? 'animate-pulse border-emerald-400/70 bg-emerald-500/20 text-emerald-200 hover:bg-emerald-500/30'
            : offline
              ? 'border-amber-500/40 bg-amber-500/15 text-amber-200 hover:bg-amber-500/25'
              : 'border-cyan-500/35 bg-cyan-500/10 text-cyan-200 hover:bg-cyan-500/20'
        }`}
        title={
          activeCount > 0
            ? data?.headline || `${activeCount} tarea(s) activa(s)`
            : isEs
              ? 'Centro de Control en Vivo'
              : 'Live Mission Control'
        }
      >
        {activeCount > 0 ? (
          <>
            <Loader2 className="size-3 shrink-0 animate-spin text-emerald-300" />
            <span>
              {activeCount} · {overallProgress}%{maxEta > 0 ? ` · ~${formatDuration(maxEta)}` : ''}
            </span>
          </>
        ) : (
          <>
            <Activity className="size-3 shrink-0 text-cyan-300" />
            <span className="hidden lg:inline">{isEs ? 'Control' : 'Monitor'}</span>
          </>
        )}
      </button>

      {open
        ? createPortal(
            <div
              className="dark andromeda-dark-scope fixed inset-0 z-[1050] flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm"
              onClick={(e) => {
                if (e.target === e.currentTarget) setOpen(false)
              }}
            >
              <div
                data-activity-monitor-modal="true"
                className="flex max-h-[88vh] w-full max-w-3xl flex-col overflow-hidden rounded-2xl border border-cyan-500/35 bg-[#0a0f1a] text-slate-100 shadow-2xl"
              >
                {/* Header */}
                <div className="flex items-center justify-between gap-2 border-b border-white/10 bg-[#0d1424] px-4 py-3">
                  <div className="flex min-w-0 items-center gap-2">
                    <span
                      className={`inline-flex size-7 shrink-0 items-center justify-center rounded-lg ${
                        activeCount > 0
                          ? 'bg-emerald-500/20 text-emerald-300 ring-1 ring-emerald-400/40'
                          : 'bg-cyan-500/15 text-cyan-300 ring-1 ring-cyan-400/30'
                      }`}
                    >
                      <Activity className="size-4" />
                    </span>
                    <div className="min-w-0">
                      <h2 className="truncate text-sm font-bold text-white">
                        {isEs ? 'Centro de Control en Vivo — ANDROMEDA OS' : 'Live Mission Control — ANDROMEDA OS'}
                      </h2>
                      <p className="truncate text-[11px] text-slate-400">
                        {offline
                          ? isEs
                            ? 'Puente temporalmente sin respuesta'
                            : 'Bridge temporarily unreachable'
                          : data?.headline || (isEs ? 'Cargando telemetría...' : 'Loading telemetry...')}
                      </p>
                    </div>
                  </div>
                  <div className="flex shrink-0 items-center gap-1.5">
                    <button
                      type="button"
                      onClick={() => void fetchLive()}
                      className="inline-flex items-center gap-1 rounded-md border border-white/15 bg-white/5 px-2 py-1 text-[11px] font-medium text-slate-200 transition hover:bg-white/10"
                      title={isEs ? 'Actualizar ahora' : 'Refresh now'}
                    >
                      <RefreshCw className="size-3" />
                      <span className="hidden sm:inline">{isEs ? 'Actualizar' : 'Refresh'}</span>
                    </button>
                    <button
                      type="button"
                      onClick={() => setOpen(false)}
                      className="rounded-md p-1 text-slate-300 transition hover:bg-white/10 hover:text-white"
                      aria-label={isEs ? 'Cerrar' : 'Close'}
                    >
                      <X className="size-4" />
                    </button>
                  </div>
                </div>

                {/* System telemetry strip */}
                <div className="grid grid-cols-2 gap-2 border-b border-white/10 bg-[#070b13] px-4 py-2.5 text-[11px] sm:grid-cols-4">
                  <div className="rounded-lg border border-white/10 bg-[#0e1526] px-2.5 py-1.5">
                    <div className="text-[10px] text-slate-400">{isEs ? 'Tareas Activas' : 'Active Tasks'}</div>
                    <div className={`font-bold ${activeCount > 0 ? 'text-emerald-300' : 'text-slate-100'}`}>
                      {activeCount > 0
                        ? `${activeCount} · ${overallProgress}%${maxEta > 0 ? ` (~${formatDuration(maxEta)})` : ''}`
                        : isEs
                          ? '0 · En reposo'
                          : '0 · Idle'}
                    </div>
                  </div>
                  <div className="rounded-lg border border-white/10 bg-[#0e1526] px-2.5 py-1.5">
                    <div className="flex items-center gap-1 text-[10px] text-slate-400">
                      <HardDrive className="size-3" /> RAM
                    </div>
                    <div className="font-bold text-slate-100">
                      {data?.system?.memTotalGb
                        ? `${data.system.memUsedGb}/${data.system.memTotalGb} GB (${data.system.memPercent}%)`
                        : '—'}
                    </div>
                  </div>
                  <div className="rounded-lg border border-white/10 bg-[#0e1526] px-2.5 py-1.5">
                    <div className="flex items-center gap-1 text-[10px] text-slate-400">
                      <Cpu className="size-3" /> CPU ({data?.system?.cpuCount ?? '—'} vCPU)
                    </div>
                    <div className="font-bold text-slate-100">
                      {data?.system ? `load ${data.system.load1m.toFixed(2)}` : '—'}
                    </div>
                  </div>
                  <div className="rounded-lg border border-white/10 bg-[#0e1526] px-2.5 py-1.5">
                    <div className="text-[10px] text-slate-400">{isEs ? 'Modo / Uptime' : 'Mode / Uptime'}</div>
                    <div className={`font-bold ${bridgeMode === 'cloud' ? 'text-emerald-300' : 'text-cyan-200'}`}>
                      {bridgeMode === 'cloud' ? 'Cloud 24/7' : 'Local'} · {formatDuration(data?.system?.uptimeSeconds ?? 0)}
                    </div>
                  </div>
                </div>

                {/* Body */}
                <div className="flex-1 space-y-4 overflow-y-auto p-4 text-xs">
                  {/* Running Now */}
                  <section>
                    <h3 className="mb-2 flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-emerald-300">
                      <Loader2 className={`size-3.5 ${activeCount > 0 ? 'animate-spin' : ''}`} />
                      {isEs ? `En Ejecución Ahora (${activeCount})` : `Running Now (${activeCount})`}
                    </h3>
                    {activeCount === 0 ? (
                      <div className="rounded-lg border border-white/10 bg-[#0d1424] px-3 py-3 text-[11px] text-slate-400">
                        {isEs
                          ? 'No hay tareas ejecutándose en este instante. Cuando lances una Auto-Mejora de Skills, Super Empresa, Research Lab, Cyber Lab, Swarm o Teach-a-Task verás aquí su barra de progreso, ETA y logs en vivo.'
                          : 'No active tasks right now. When you launch a Skill Auto-Refresh, Super Company, Research Lab, Cyber Lab, Swarm, or Teach-a-Task job, its live progress bar, ETA, and logs appear here.'}
                      </div>
                    ) : (
                      <div className="space-y-2">
                        {(data?.activeTasks ?? []).map((task) => (
                          <div
                            key={`${task.module}-${task.id}`}
                            className="rounded-xl border border-emerald-500/40 bg-[#0d1a1f] p-3"
                          >
                            <div className="mb-1.5 flex flex-wrap items-center justify-between gap-2">
                              <div className="min-w-0 flex-1">
                                <div className="flex flex-wrap items-center gap-1.5">
                                  <span className="rounded bg-emerald-500/20 px-1.5 py-0.5 text-[10px] font-bold text-emerald-200">
                                    {task.moduleLabel}
                                  </span>
                                  <strong className="truncate text-white">{task.title}</strong>
                                </div>
                                <div className="mt-0.5 text-[11px] text-emerald-100/90">{task.phase}</div>
                              </div>
                              <div className="flex shrink-0 items-center gap-2 text-[10.5px]">
                                <span className="inline-flex items-center gap-1 rounded bg-black/30 px-2 py-0.5 text-slate-200">
                                  <Timer className="size-3 text-cyan-300" />
                                  {formatDuration(task.elapsedSeconds)}
                                  {task.etaSeconds > 0 ? ` · ETA ~${formatDuration(task.etaSeconds)}` : ''}
                                </span>
                                <span className="font-mono font-bold text-emerald-300">{task.progress}%</span>
                                <button
                                  type="button"
                                  onClick={() => openModuleTab(task.tabTarget)}
                                  className="inline-flex items-center gap-0.5 rounded border border-white/15 bg-white/10 px-2 py-0.5 text-[10px] font-medium text-white hover:bg-white/20"
                                >
                                  {isEs ? 'Abrir' : 'Open'}
                                  <ArrowUpRight className="size-3" />
                                </button>
                              </div>
                            </div>
                            <div className="mb-2 h-2 w-full overflow-hidden rounded-full bg-black/50">
                              <div
                                className="h-full rounded-full bg-gradient-to-r from-cyan-400 to-emerald-400 transition-all duration-300"
                                style={{ width: `${Math.max(3, Math.min(100, task.progress))}%` }}
                              />
                            </div>
                            {task.logs && task.logs.length > 0 ? (
                              <div className="max-h-24 space-y-0.5 overflow-y-auto rounded-md border border-white/10 bg-black/45 p-2 font-mono text-[10px] text-slate-300">
                                {task.logs.map((ln, i) => (
                                  <div key={i} className="break-words">
                                    {ln}
                                  </div>
                                ))}
                              </div>
                            ) : null}
                          </div>
                        ))}
                      </div>
                    )}
                  </section>

                  {/* Upcoming 24/7 Schedules */}
                  <section>
                    <h3 className="mb-2 flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-cyan-300">
                      <CalendarClock className="size-3.5" />
                      {isEs
                        ? `Próximas Tareas Automáticas 24/7 (${data?.upcomingSchedules?.length ?? 0})`
                        : `Upcoming 24/7 Schedules (${data?.upcomingSchedules?.length ?? 0})`}
                    </h3>
                    {(data?.upcomingSchedules ?? []).length === 0 ? (
                      <div className="rounded-lg border border-white/10 bg-[#0d1424] px-3 py-2.5 text-[11px] text-slate-400">
                        {isEs ? 'No hay tareas periódicas programadas.' : 'No scheduled recurring tasks.'}
                      </div>
                    ) : (
                      <div className="space-y-1.5">
                        {(data?.upcomingSchedules ?? []).map((sch) => (
                          <div
                            key={sch.id}
                            className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-white/10 bg-[#0d1424] px-3 py-2"
                          >
                            <div className="min-w-0 flex-1">
                              <div className="flex flex-wrap items-center gap-1.5">
                                <span className="rounded bg-cyan-500/15 px-1.5 py-0.5 text-[10px] font-semibold text-cyan-200">
                                  {sch.kindLabel}
                                </span>
                                <strong className="truncate text-white">{sch.name}</strong>
                                <span className="text-[10.5px] text-slate-400">
                                  {isEs ? `cada ${sch.intervalHours}h · ciclos: ${sch.runsCount}` : `every ${sch.intervalHours}h · cycles: ${sch.runsCount}`}
                                </span>
                              </div>
                              <div className="mt-0.5 flex flex-wrap items-center gap-2 text-[10.5px] text-slate-400">
                                <span>
                                  {isEs ? 'Última:' : 'Last:'} {formatRelativeTime(sch.lastRunAt, isEs)}
                                </span>
                                {sch.etaUntilRunSeconds > 0 ? (
                                  <span className="text-emerald-300">
                                    {isEs ? 'Próxima en' : 'Next in'} {formatDuration(sch.etaUntilRunSeconds)}
                                  </span>
                                ) : null}
                                {sch.lastSkillsCount > 0 ? (
                                  <span className="text-cyan-300">
                                    {sch.lastSkillsCount} skill(s)
                                  </span>
                                ) : null}
                              </div>
                            </div>
                            <div className="flex shrink-0 items-center gap-1.5">
                              {sch.kind === 'skill-refresh' ? (
                                <button
                                  type="button"
                                  disabled={triggeringId === sch.scheduleId}
                                  onClick={() => void triggerRefreshSchedule(sch.scheduleId)}
                                  className="inline-flex items-center gap-1 rounded-md border border-emerald-400/40 bg-emerald-500/15 px-2 py-1 text-[10.5px] font-semibold text-emerald-200 transition hover:bg-emerald-500/25 disabled:opacity-50"
                                >
                                  {triggeringId === sch.scheduleId ? (
                                    <Loader2 className="size-3 animate-spin" />
                                  ) : (
                                    <Play className="size-3" />
                                  )}
                                  {isEs ? 'Refrescar ahora' : 'Run now'}
                                </button>
                              ) : null}
                              <button
                                type="button"
                                onClick={() => openModuleTab(sch.tabTarget)}
                                className="inline-flex items-center gap-0.5 rounded-md border border-white/15 bg-white/5 px-2 py-1 text-[10.5px] text-slate-200 hover:bg-white/10"
                              >
                                {isEs ? 'Ver' : 'View'}
                                <ArrowUpRight className="size-3" />
                              </button>
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </section>

                  {/* Recent History */}
                  <section>
                    <h3 className="mb-2 flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-300">
                      <CheckCircle2 className="size-3.5 text-emerald-400" />
                      {isEs
                        ? `Historial Reciente (${data?.recentTasks?.length ?? 0})`
                        : `Recent History (${data?.recentTasks?.length ?? 0})`}
                    </h3>
                    {(data?.recentTasks ?? []).length === 0 ? (
                      <div className="rounded-lg border border-white/10 bg-[#0d1424] px-3 py-2.5 text-[11px] text-slate-400">
                        {isEs ? 'Sin ejecuciones recientes.' : 'No recent runs.'}
                      </div>
                    ) : (
                      <div className="space-y-1.5">
                        {(data?.recentTasks ?? []).map((task) => {
                          const isErr = task.status === 'error'
                          return (
                            <div
                              key={`${task.module}-${task.id}-hist`}
                              className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-white/10 bg-[#0d1424] px-3 py-1.5"
                            >
                              <div className="flex min-w-0 flex-1 items-center gap-2">
                                {isErr ? (
                                  <AlertTriangle className="size-3.5 shrink-0 text-rose-400" />
                                ) : (
                                  <CheckCircle2 className="size-3.5 shrink-0 text-emerald-400" />
                                )}
                                <span className="shrink-0 rounded bg-white/5 px-1.5 py-0.5 text-[9.5px] font-medium text-slate-300">
                                  {task.moduleLabel}
                                </span>
                                <span className="min-w-0 flex-1 truncate font-medium text-white">{task.title}</span>
                              </div>
                              <div className="flex shrink-0 items-center gap-2 text-[10.5px] text-slate-400">
                                <span className="max-w-[180px] truncate text-slate-300">{task.summary || task.phase}</span>
                                {task.elapsedSeconds > 0 ? <span>{formatDuration(task.elapsedSeconds)}</span> : null}
                                <span>{formatRelativeTime(task.finishedAt || task.createdAt, isEs)}</span>
                              </div>
                            </div>
                          )
                        })}
                      </div>
                    )}
                  </section>
                </div>

                {/* Footer */}
                <div className="flex items-center justify-between gap-2 border-t border-white/10 bg-[#070b13] px-4 py-2 text-[10.5px] text-slate-400">
                  <span className="truncate">
                    {isEs ? 'Modelo activo:' : 'Active model:'}{' '}
                    <code className="text-cyan-300">{data?.system?.activeModel || 'auto'}</code> ·{' '}
                    {data?.system?.leanCtxEnabled ? 'Context Compression: ON' : 'Context Compression: Ready'}
                  </span>
                  <span className="shrink-0">
                    {isEs ? 'Auto-actualización cada 2.5s (activa) / 12s (reposo)' : 'Auto-poll 2.5s (active) / 12s (idle)'}
                  </span>
                </div>
              </div>
            </div>,
            document.body
          )
        : null}
    </>
  )
}
