import React, { useEffect, useState } from 'react'
import {
  CheckCircle2,
  Circle,
  Clock,
  Loader2,
  PauseCircle,
  Play,
  Plus,
  Square,
  Trash2,
  XCircle
} from 'lucide-react'
import { bridgeFetch } from '@/lib/andromeda-bridge'
import { useAndromedaI18n } from '@/i18n/andromeda-i18n'

type TeachStep = {
  index: number
  action: string
  target?: string
  value?: string
  note?: string
  hitlReason?: string
  redacted?: boolean
}

type TeachSession = {
  sessionId: string
  name: string
  slug: string
  mode: string
  elapsedSeconds?: number
  steps: TeachStep[]
}

type TeachTask = {
  id: string
  slug: string
  name: string
  mode: string
  stepsCount: number
  scheduleEnabled?: boolean
  intervalHours?: number
  lastStatus?: string
  runsCount?: number
}

type RunResult = {
  ok?: boolean
  runId?: string
  taskId?: string
  status?: string
  pausedStep?: number | null
  hitlReason?: string
  passedSteps?: number
  totalSteps?: number
  error?: string | null
}

export function AndromedaTeachTaskPanel({
  onRecordingStateChange
}: {
  onRecordingStateChange?: (info: { recording: boolean; elapsedSeconds: number; stepsCount: number }) => void
}): React.JSX.Element {
  const { lang } = useAndromedaI18n()
  const es = lang === 'es'

  const [recording, setRecording] = useState(false)
  const [session, setSession] = useState<TeachSession | null>(null)
  const [tasks, setTasks] = useState<TeachTask[]>([])
  const [pausedRuns, setPausedRuns] = useState<Array<{ runId: string; taskName?: string; taskSlug?: string; hitlReason?: string }>>([])
  const [busy, setBusy] = useState(false)
  const [statusMsg, setStatusMsg] = useState('')
  const [lastRun, setLastRun] = useState<RunResult | null>(null)

  const [taskName, setTaskName] = useState('')
  const [targetUrl, setTargetUrl] = useState('')
  const [mode, setMode] = useState<'hybrid' | 'browser_guided' | 'desktop_visual'>('hybrid')

  const [stepAct, setStepAct] = useState('navigate')
  const [stepTarget, setStepTarget] = useState('')
  const [stepValue, setStepValue] = useState('')
  const [intervalHours, setIntervalHours] = useState(24)
  const [elapsed, setElapsed] = useState(0)

  const refresh = async (): Promise<void> => {
    try {
      const [stR, lsR] = await Promise.all([
        bridgeFetch('/teach-task/status').then((r) => r.json()),
        bridgeFetch('/teach-task/list').then((r) => r.json())
      ])
      const isRec = Boolean(stR.recording && stR.session)
      setRecording(isRec)
      setSession(isRec ? stR.session : null)
      if (isRec) {
        setElapsed(Number(stR.session.elapsedSeconds || 0))
      } else {
        setElapsed(0)
      }
      setTasks(Array.isArray(lsR.tasks) ? lsR.tasks : [])
      setPausedRuns(Array.isArray(lsR.pausedRuns) ? lsR.pausedRuns : [])
      if (onRecordingStateChange) {
        onRecordingStateChange({
          recording: isRec,
          elapsedSeconds: isRec ? Number(stR.session.elapsedSeconds || 0) : 0,
          stepsCount: isRec ? Number((stR.session.steps || []).length) : 0
        })
      }
    } catch {
      // ignore offline transient
    }
  }

  useEffect(() => {
    void refresh()
  }, [])

  useEffect(() => {
    if (!recording) return
    const t = window.setInterval(() => {
      setElapsed((prev) => {
        const next = prev + 1
        if (onRecordingStateChange && session) {
          onRecordingStateChange({ recording: true, elapsedSeconds: next, stepsCount: session.steps.length })
        }
        return next
      })
    }, 1000)
    return () => window.clearInterval(t)
  }, [recording, session?.steps.length])

  const fmt = (sec: number): string => {
    const m = String(Math.floor(sec / 60)).padStart(2, '0')
    const s = String(sec % 60).padStart(2, '0')
    return `${m}:${s}`
  }

  const startRec = async (): Promise<void> => {
    const name = taskName.trim() || (es ? 'Tarea Visual 24/7' : 'Visual Task 24/7')
    setBusy(true)
    setLastRun(null)
    try {
      const res = await bridgeFetch('/teach-task/start', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name, targetUrl: targetUrl.trim(), mode, language: lang })
      }).then((r) => r.json())
      if (res.ok) {
        setStatusMsg(es ? `Grabando "${name}" — añade pasos y guarda 24/7.` : `Recording "${name}" — add steps & save 24/7.`)
        await refresh()
      } else {
        setStatusMsg(res.error || 'Error')
      }
    } finally {
      setBusy(false)
    }
  }

  const addStep = async (overrideAction?: string): Promise<void> => {
    const act = overrideAction || stepAct
    setBusy(true)
    try {
      const body: Record<string, unknown> = { action: act, target: stepTarget.trim(), value: stepValue.trim() }
      if (act === 'assert') {
        body.assertOp = 'contains'
        body.assertExpected = stepValue.trim() || stepTarget.trim()
      }
      if (act === 'hitl_pause') {
        body.hitlReason = stepTarget.trim() || stepValue.trim() || (es ? 'Aprobar 2FA / Login' : 'Approve 2FA / Login')
      }
      const res = await bridgeFetch('/teach-task/record-step', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body)
      }).then((r) => r.json())
      if (res.ok) {
        setStepTarget('')
        setStepValue('')
        setStatusMsg(
          es
            ? `Paso #${res.stepsCount} (${act}) grabado${res.redacted ? ' · secreto ocultado' : ''}.`
            : `Step #${res.stepsCount} (${act}) recorded${res.redacted ? ' · secret redacted' : ''}.`
        )
        await refresh()
      } else {
        setStatusMsg(res.error || 'Error')
      }
    } finally {
      setBusy(false)
    }
  }

  const stopAndCompile = async (): Promise<void> => {
    setBusy(true)
    try {
      const resp = await bridgeFetch('/teach-task/stop-and-compile', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ intervalHours, autoSchedule: intervalHours > 0 })
      })
      const res = await resp.json().catch(() => ({}))
      if (resp.status === 409) {
        setRecording(false)
        setSession(null)
        setElapsed(0)
        setStatusMsg(es ? 'Sesión reiniciada (no había grabación activa).' : 'Session reset (no active recording).')
        await refresh()
      } else if (res.ok) {
        setTaskName('')
        setTargetUrl('')
        setStatusMsg(
          es
            ? `Compilada "${res.task?.name}" + SKILL.md${intervalHours > 0 ? ` · cada ${intervalHours}h` : ''}.`
            : `Compiled "${res.task?.name}" + SKILL.md${intervalHours > 0 ? ` · every ${intervalHours}h` : ''}.`
        )
        await refresh()
      } else {
        setStatusMsg(res.error || 'Error')
      }
    } catch (e) {
      setStatusMsg(String(e))
    } finally {
      setBusy(false)
    }
  }

  const runTask = async (taskId: string): Promise<void> => {
    setBusy(true)
    setStatusMsg(es ? 'Ejecutando flujo...' : 'Replaying workflow...')
    try {
      const res = (await bridgeFetch('/teach-task/run', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ taskId })
      }).then((r) => r.json())) as RunResult
      setLastRun(res)
      if (res.status === 'paused_hitl') {
        setStatusMsg(es ? `PAUSADO HITL: ${res.hitlReason}` : `PAUSED HITL: ${res.hitlReason}`)
      } else if (res.status === 'completed') {
        setStatusMsg(es ? `PASS ${res.passedSteps}/${res.totalSteps}` : `PASS ${res.passedSteps}/${res.totalSteps}`)
      } else {
        setStatusMsg(res.error || (es ? 'Falló una verificación' : 'Assertion failed'))
      }
      await refresh()
    } finally {
      setBusy(false)
    }
  }

  const resumeHitl = async (runId: string): Promise<void> => {
    setBusy(true)
    try {
      const res = (await bridgeFetch('/teach-task/resume', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ runId, approvalNote: es ? 'Aprobado desde Popup Flotante' : 'Approved in Floating Popup' })
      }).then((r) => r.json())) as RunResult
      setLastRun(res)
      setStatusMsg(es ? `HITL reanudado: ${res.status} (${res.passedSteps}/${res.totalSteps})` : `HITL resumed: ${res.status} (${res.passedSteps}/${res.totalSteps})`)
      await refresh()
    } finally {
      setBusy(false)
    }
  }

  const toggleSchedule = async (tk: TeachTask): Promise<void> => {
    const nextEnabled = !tk.scheduleEnabled
    await bridgeFetch('/teach-task/schedule', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ taskId: tk.id, intervalHours: tk.intervalHours || 24, enabled: nextEnabled })
    })
    await refresh()
  }

  const cancelRec = async (): Promise<void> => {
    setBusy(true)
    try {
      await bridgeFetch('/teach-task/cancel', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' })
      setRecording(false)
      setSession(null)
      setElapsed(0)
      setStatusMsg(es ? 'Grabación cancelada.' : 'Recording cancelled.')
      await refresh()
    } catch (e) {
      setStatusMsg(String(e))
    } finally {
      setBusy(false)
    }
  }

  const delTask = async (taskId: string): Promise<void> => {
    try {
      await bridgeFetch('/teach-task/delete', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ taskId })
      })
      await refresh()
    } catch (e) {
      setStatusMsg(String(e))
    }
  }

  return (
    <div className="min-h-[190px] max-h-[380px] flex-1 space-y-2.5 overflow-x-hidden overflow-y-auto border-b border-rose-500/30 bg-[#120b16] p-3 text-[11px] text-slate-100">
      {recording && session ? (
        <div className="space-y-2">
          <div className="flex items-center justify-between gap-2 rounded-md border border-rose-500/50 bg-rose-950/60 px-2 py-1">
            <span className="inline-flex items-center gap-1.5 font-bold text-rose-200">
              <Circle className="size-2.5 animate-pulse fill-rose-400 text-rose-400" />
              REC {fmt(elapsed)} · {session.steps.length} {es ? (session.steps.length === 1 ? 'paso' : 'pasos') : (session.steps.length === 1 ? 'step' : 'steps')}
            </span>
            <span className="truncate text-[10px] text-rose-100/80">{session.name}</span>
          </div>

          <div className="flex flex-wrap gap-1">
            {[
              { id: 'navigate', label: '+ URL' },
              { id: 'click', label: '+ Click' },
              { id: 'type', label: es ? '+ Escribir' : '+ Type' },
              { id: 'extract', label: es ? '+ Extraer' : '+ Extract' },
              { id: 'assert', label: es ? '+ Verificar' : '+ Assert' },
              { id: 'hitl_pause', label: '+ HITL 2FA' }
            ].map((p) => (
              <button
                key={p.id}
                type="button"
                onClick={() => setStepAct(p.id)}
                className={`rounded-full border px-2 py-0.5 text-[10px] font-semibold ${
                  stepAct === p.id
                    ? 'border-cyan-400 bg-cyan-500/25 text-cyan-100'
                    : 'border-white/15 bg-slate-900 text-slate-300 hover:bg-slate-800'
                }`}
              >
                {p.label}
              </button>
            ))}
          </div>

          <div className="flex gap-1">
            <input
              value={stepTarget}
              onChange={(e) => setStepTarget(e.target.value)}
              placeholder={stepAct === 'navigate' ? 'https://...' : stepAct === 'hitl_pause' ? (es ? 'Motivo 2FA' : '2FA reason') : es ? 'Target / selector' : 'Target / selector'}
              className="min-w-0 flex-1 rounded border border-white/15 bg-slate-950 px-2 py-1 text-[10.5px] text-white"
            />
            <input
              value={stepValue}
              onChange={(e) => setStepValue(e.target.value)}
              placeholder={stepAct === 'extract' ? 'json:feed.entry' : stepAct === 'assert' ? (es ? 'esperado' : 'expected') : es ? 'valor' : 'value'}
              className="min-w-0 flex-1 rounded border border-white/15 bg-slate-950 px-2 py-1 text-[10.5px] text-white"
            />
            <button
              type="button"
              disabled={busy}
              onClick={() => void addStep()}
              className="inline-flex shrink-0 items-center rounded bg-cyan-500 px-2 py-1 font-bold text-slate-950 hover:bg-cyan-400 disabled:opacity-50"
            >
              <Plus className="size-3.5" />
            </button>
          </div>

          {session.steps.length > 0 ? (
            <div className="max-h-20 space-y-1 overflow-auto rounded bg-slate-950/70 p-1.5">
              {session.steps.map((s) => (
                <div key={s.index} className="truncate text-[10px] text-slate-300">
                  <strong className="text-cyan-300">#{s.index}</strong> [{s.action}] {s.target || ''} {s.value ? `= ${s.value}` : ''}
                </div>
              ))}
            </div>
          ) : null}

          <div className="flex items-center gap-1.5">
            <select
              value={intervalHours}
              onChange={(e) => setIntervalHours(Number(e.target.value))}
              className="rounded border border-white/15 bg-slate-950 px-2 py-1 text-[10.5px] text-white"
            >
              <option value={1}>{es ? 'Cada 1h' : 'Every 1h'}</option>
              <option value={6}>{es ? 'Cada 6h' : 'Every 6h'}</option>
              <option value={24}>{es ? 'Cada 24h' : 'Every 24h'}</option>
              <option value={168}>{es ? 'Cada 7 días' : 'Every 7d'}</option>
              <option value={0}>{es ? 'Solo manual' : 'Manual only'}</option>
            </select>
            <button
              type="button"
              disabled={busy}
              onClick={() => void cancelRec()}
              className="inline-flex shrink-0 items-center justify-center rounded border border-rose-400/50 bg-rose-950/60 px-2 py-1 font-semibold text-rose-200 hover:bg-rose-900/70 disabled:opacity-50"
            >
              {es ? 'Cancelar' : 'Cancel'}
            </button>
            <button
              type="button"
              disabled={busy || session.steps.length === 0}
              onClick={() => void stopAndCompile()}
              className="inline-flex flex-1 items-center justify-center gap-1 rounded bg-emerald-500 px-2 py-1 font-bold text-slate-950 hover:bg-emerald-400 disabled:opacity-50"
            >
              <Square className="size-3 fill-slate-950" />
              {es ? 'Guardar 24/7 + SKILL.md' : 'Save 24/7 + SKILL.md'}
            </button>
          </div>
        </div>
      ) : (
        <div className="space-y-1.5">
          <div className="flex gap-1.5">
            <input
              value={taskName}
              onChange={(e) => setTaskName(e.target.value)}
              placeholder={es ? 'Nombre (ej. Monitor Precios)' : 'Task name (e.g. Price Watch)'}
              className="min-w-0 flex-1 rounded border border-white/15 bg-slate-950 px-2 py-1 text-[10.5px] text-white"
            />
            <select
              value={mode}
              onChange={(e) => setMode(e.target.value as 'hybrid' | 'browser_guided' | 'desktop_visual')}
              className="rounded border border-white/15 bg-slate-950 px-1.5 py-1 text-[10px] text-white"
            >
              <option value="hybrid">{es ? 'Híbrido' : 'Hybrid'}</option>
              <option value="browser_guided">{es ? 'Navegador' : 'Browser'}</option>
              <option value="desktop_visual">{es ? 'Escritorio' : 'Desktop'}</option>
            </select>
          </div>
          <div className="flex gap-1.5">
            <input
              value={targetUrl}
              onChange={(e) => setTargetUrl(e.target.value)}
              placeholder="https://... (opcional)"
              className="min-w-0 flex-1 rounded border border-white/15 bg-slate-950 px-2 py-1 text-[10.5px] text-white"
            />
            <button
              type="button"
              disabled={busy}
              onClick={() => void startRec()}
              className="inline-flex shrink-0 items-center gap-1 rounded bg-gradient-to-r from-rose-600 to-orange-500 px-2.5 py-1 font-bold text-white hover:opacity-90 disabled:opacity-50"
            >
              {busy ? <Loader2 className="size-3 animate-spin" /> : <Circle className="size-2.5 fill-white text-white" />}
              {es ? 'Grabar (1 Clic)' : 'Record (1 Click)'}
            </button>
          </div>
        </div>
      )}

      {statusMsg ? (
        <div className="flex items-center justify-between gap-2 rounded border border-cyan-500/30 bg-cyan-950/40 px-2 py-1 text-[10px] text-cyan-200">
          <span className="min-w-0 break-words">{statusMsg}</span>
          {lastRun?.status === 'paused_hitl' && lastRun.runId ? (
            <button
              type="button"
              onClick={() => void resumeHitl(lastRun.runId!)}
              className="shrink-0 rounded bg-amber-400 px-2 py-0.5 font-bold text-slate-950 hover:bg-amber-300"
            >
              {es ? 'Aprobar HITL' : 'Approve HITL'}
            </button>
          ) : null}
        </div>
      ) : null}

      {pausedRuns.length > 0 ? (
        <div className="space-y-1 rounded border border-amber-400/40 bg-amber-500/10 p-2">
          <div className="text-[10px] font-bold text-amber-200">
            {es ? `HITL pendiente (${pausedRuns.length})` : `Pending HITL (${pausedRuns.length})`}
          </div>
          {pausedRuns.map((pr) => (
            <div key={pr.runId} className="flex items-center justify-between gap-2 text-[10px]">
              <span className="min-w-0 truncate text-amber-100">{pr.taskName || pr.taskSlug || pr.runId}</span>
              <button
                type="button"
                disabled={busy}
                onClick={() => void resumeHitl(pr.runId)}
                className="shrink-0 rounded bg-amber-400 px-2 py-0.5 font-bold text-slate-950 hover:bg-amber-300"
              >
                {es ? 'Aprobar' : 'Approve'}
              </button>
            </div>
          ))}
        </div>
      ) : null}

      {tasks.length > 0 ? (
        <div className="space-y-1">
          {tasks.map((tk) => (
            <div key={tk.id} className="flex items-center justify-between gap-1.5 rounded border border-white/10 bg-slate-950/80 px-2 py-1">
              <div className="min-w-0 flex-1 truncate">
                <span className="inline-flex items-center gap-1 font-semibold text-white">
                  {tk.lastStatus === 'completed' ? (
                    <CheckCircle2 className="size-3 shrink-0 text-emerald-400" />
                  ) : tk.lastStatus === 'paused_hitl' ? (
                    <PauseCircle className="size-3 shrink-0 text-amber-400" />
                  ) : tk.lastStatus === 'failed' ? (
                    <XCircle className="size-3 shrink-0 text-rose-400" />
                  ) : null}
                  {tk.name}
                </span>
                <span className="ml-1 text-[9.5px] text-slate-400">
                  {tk.stepsCount}p {tk.scheduleEnabled ? `· ${tk.intervalHours}h` : ''}
                </span>
              </div>
              <div className="flex shrink-0 items-center gap-1">
                <button
                  type="button"
                  title={es ? 'Ejecutar' : 'Run'}
                  onClick={() => void runTask(tk.id)}
                  className="rounded bg-emerald-600 px-1.5 py-0.5 text-[9.5px] font-bold text-white hover:bg-emerald-500"
                >
                  <Play className="size-2.5" />
                </button>
                <button
                  type="button"
                  title={tk.scheduleEnabled ? '24/7 ON' : '24/7 OFF'}
                  onClick={() => void toggleSchedule(tk)}
                  className={`rounded px-1.5 py-0.5 text-[9.5px] font-bold ${
                    tk.scheduleEnabled ? 'bg-cyan-500/25 text-cyan-200' : 'bg-slate-800 text-slate-400'
                  }`}
                >
                  <Clock className="size-2.5" />
                </button>
                <button
                  type="button"
                  title={es ? 'Eliminar' : 'Delete'}
                  onClick={() => void delTask(tk.id)}
                  className="rounded bg-rose-700/80 px-1.5 py-0.5 text-white hover:bg-rose-600"
                >
                  <Trash2 className="size-2.5" />
                </button>
              </div>
            </div>
          ))}
        </div>
      ) : null}
    </div>
  )
}
