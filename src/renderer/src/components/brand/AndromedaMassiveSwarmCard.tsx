import React, { useCallback, useEffect, useState } from 'react'
import { Layers, Loader2, Play, RefreshCw, Square, Trash2 } from 'lucide-react'
import { Button } from '@/components/ui/button'

type SwarmRun = {
  run_id: string
  goal: string
  lead_model: string
  helper_model: string
  crews_count: number
  helpers_per_crew: number
  status: string
  progress_pct: number
  grader_accepted: number
  work_steals: number
  requeued_count: number
  final_summary: string
}

type SwarmStatusPayload = {
  ok?: boolean
  run?: SwarmRun
  counts?: {
    announce: number
    assign: number
    notes: number
    subtasks: number
    landed: number
    done: number
    failed: number
    ready: number
    claimed: number
  }
  tables?: {
    announce: { id: number; crew_id: string; author: string; kind: string; message: string }[]
    assign: { id: number; crew_id: string; captain_id: string; statement_title: string; status: string }[]
    notes: { id: number; crew_id: string; subtask_id: string; author: string; note: string }[]
    subtasks: { subtask_id: string; crew_id: string; title: string; status: string; claimed_by: string; verify_passed: number }[]
    landed: { id: number; crew_id: string; helper_id: string; commit_sha: string; summary: string }[]
  }
}

type Props = {
  bridgeFetch: (path: string, init?: RequestInit) => Promise<Response>
  defaultRepoPath?: string
}

export function AndromedaMassiveSwarmCard({ bridgeFetch, defaultRepoPath = '' }: Props): React.JSX.Element {
  const [goal, setGoal] = useState('')
  const [leadModel, setLeadModel] = useState('auto')
  const [helperModel, setHelperModel] = useState('auto')
  const [crewsCount, setCrewsCount] = useState(2)
  const [helpersPerCrew, setHelpersPerCrew] = useState(2)
  const [repoPath, setRepoPath] = useState(defaultRepoPath)
  const [verifyCommand, setVerifyCommand] = useState('')
  const [busy, setBusy] = useState(false)
  const [runs, setRuns] = useState<SwarmRun[]>([])
  const [activeId, setActiveId] = useState('')
  const [detail, setDetail] = useState<SwarmStatusPayload | null>(null)
  const [activeTable, setActiveTable] = useState<'announce' | 'assign' | 'notes' | 'subtasks' | 'landed'>('subtasks')
  const [msg, setMsg] = useState('')

  useEffect(() => {
    if (defaultRepoPath && !repoPath) {
      setRepoPath(defaultRepoPath)
    }
  }, [defaultRepoPath, repoPath])

  const loadRuns = useCallback(async () => {
    try {
      const r = await bridgeFetch('/swarm/massive/runs')
      const d = (await r.json()) as { ok?: boolean; runs?: SwarmRun[] }
      if (d.ok && Array.isArray(d.runs)) {
        setRuns(d.runs)
        if (!activeId && d.runs.length > 0) {
          setActiveId(d.runs[0].run_id)
        }
      }
    } catch {
      /* ignore transient fetch error */
    }
  }, [bridgeFetch, activeId])

  const loadDetail = useCallback(
    async (rid: string) => {
      if (!rid) {
        return
      }
      try {
        const r = await bridgeFetch(`/swarm/massive/status?runId=${encodeURIComponent(rid)}`)
        const d = (await r.json()) as SwarmStatusPayload
        if (d.ok) {
          setDetail(d)
        }
      } catch {
        /* ignore */
      }
    },
    [bridgeFetch]
  )

  useEffect(() => {
    void loadRuns()
  }, [loadRuns])

  useEffect(() => {
    if (!activeId) {
      return
    }
    void loadDetail(activeId)
    const timer = window.setInterval(() => {
      if (detail?.run?.status === 'running' || detail?.run?.status === 'stopping') {
        void loadDetail(activeId)
      }
    }, 2000)
    return () => window.clearInterval(timer)
  }, [activeId, detail?.run?.status, loadDetail])

  const launch = async (): Promise<void> => {
    if (!goal.trim()) {
      return
    }
    setBusy(true)
    setMsg('')
    try {
      const r = await bridgeFetch('/swarm/massive/start', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          goal: goal.trim(),
          leadModel: leadModel.trim() || 'auto',
          helperModel: helperModel.trim() || 'auto',
          crewsCount,
          helpersPerCrew,
          repoPath: repoPath.trim(),
          verifyCommand: verifyCommand.trim(),
          asyncRun: true
        })
      })
      const d = (await r.json()) as { ok?: boolean; runId?: string; error?: string }
      if (d.ok && d.runId) {
        setActiveId(d.runId)
        setMsg(`Enjambre 6 etapas lanzado: ${d.runId}`)
        await loadRuns()
        await loadDetail(d.runId)
      } else {
        setMsg(`Error: ${d.error || 'No se pudo iniciar'}`)
      }
    } finally {
      setBusy(false)
    }
  }

  const stopRun = async (rid: string): Promise<void> => {
    try {
      const r = await bridgeFetch('/swarm/massive/stop', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ runId: rid })
      })
      const d = (await r.json().catch(() => ({}))) as { ok?: boolean; error?: string }
      if (!r.ok || d.ok === false) {
        setMsg(`Error: ${d.error || `HTTP ${r.status}`}`)
        return
      }
      await loadDetail(rid)
    } catch (err) {
      setMsg(`Error: ${err instanceof Error ? err.message : String(err)}`)
    }
  }

  const deleteRun = async (rid: string): Promise<void> => {
    try {
      const r = await bridgeFetch('/swarm/massive/delete', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ runId: rid })
      })
      const d = (await r.json().catch(() => ({}))) as { ok?: boolean; error?: string }
      if (!r.ok || d.ok === false) {
        setMsg(`Error: ${d.error || `HTTP ${r.status}`}`)
        return
      }
      if (activeId === rid) {
        setActiveId('')
        setDetail(null)
      }
      await loadRuns()
    } catch (err) {
      setMsg(`Error: ${err instanceof Error ? err.message : String(err)}`)
    }
  }

  const cur = detail?.run
  const counts = detail?.counts

  return (
    <div className="flex flex-col gap-3 rounded-lg border border-cyan-500/30 bg-[#07101c] p-3 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Layers className="size-4 text-cyan-300" />
          <div>
            <div className="font-bold text-white">Massive Swarm · 6 Etapas (0 trabajo duplicado)</div>
            <div className="text-[10px] text-slate-400">
              1 Lead + Crews + 5 tablas SQL (announce · assign · notes · subtasks · landed) + cola atómica + work stealing + Git Worktrees
            </div>
          </div>
        </div>
        <Button type="button" size="xs" variant="outline" onClick={() => void loadRuns()} className="gap-1">
          <RefreshCw className="size-3" /> Actualizar
        </Button>
      </div>

      <textarea
        value={goal}
        onChange={(e) => setGoal(e.target.value)}
        rows={2}
        placeholder="Objetivo para el enjambre de 6 etapas (ej: Diseñar e implementar módulo de billing SaaS con pruebas pytest)..."
        className="rounded border border-white/15 bg-[#0d1626] px-2.5 py-1.5 text-xs text-white"
      />

      <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
        <label className="flex flex-col gap-0.5 text-[10px] text-slate-300">
          Modelo Líder
          <input
            value={leadModel}
            onChange={(e) => setLeadModel(e.target.value)}
            className="rounded border border-white/10 bg-[#0d1626] px-2 py-1 text-xs text-white"
            placeholder="auto"
          />
        </label>
        <label className="flex flex-col gap-0.5 text-[10px] text-slate-300">
          Modelo Helper
          <input
            value={helperModel}
            onChange={(e) => setHelperModel(e.target.value)}
            className="rounded border border-white/10 bg-[#0d1626] px-2 py-1 text-xs text-white"
            placeholder="auto"
          />
        </label>
        <label className="flex flex-col gap-0.5 text-[10px] text-slate-300">
          Crews (1–60)
          <input
            type="number"
            min={1}
            max={60}
            value={crewsCount}
            onChange={(e) => setCrewsCount(Math.max(1, Math.min(60, Number(e.target.value) || 2)))}
            className="rounded border border-white/10 bg-[#0d1626] px-2 py-1 text-xs text-white"
          />
        </label>
        <label className="flex flex-col gap-0.5 text-[10px] text-slate-300">
          Helpers / Crew (1–16)
          <input
            type="number"
            min={1}
            max={16}
            value={helpersPerCrew}
            onChange={(e) => setHelpersPerCrew(Math.max(1, Math.min(16, Number(e.target.value) || 2)))}
            className="rounded border border-white/10 bg-[#0d1626] px-2 py-1 text-xs text-white"
          />
        </label>
      </div>

      <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
        <input
          value={repoPath}
          onChange={(e) => setRepoPath(e.target.value)}
          placeholder="Ruta repo Git opcional (crea Git Worktrees aislados por helper)"
          className="rounded border border-white/10 bg-[#0d1626] px-2 py-1 text-xs text-white"
        />
        <input
          value={verifyCommand}
          onChange={(e) => setVerifyCommand(e.target.value)}
          placeholder="Comando verificador opcional (ej: pytest -q)"
          className="rounded border border-white/10 bg-[#0d1626] px-2 py-1 text-xs text-white"
        />
      </div>

      <div className="flex flex-wrap items-center gap-2">
        <Button
          type="button"
          size="xs"
          disabled={busy || !goal.trim()}
          onClick={() => void launch()}
          className="gap-1 bg-cyan-400 font-semibold text-black hover:bg-cyan-300"
        >
          {busy ? <Loader2 className="size-3 animate-spin" /> : <Play className="size-3" />}
          Lanzar Enjambre 6 Etapas (/swarm-scale)
        </Button>
        {msg ? <span className="text-[11px] text-cyan-200">{msg}</span> : null}
      </div>

      {runs.length > 0 ? (
        <div className="flex flex-wrap gap-1.5 border-t border-white/10 pt-2">
          {runs.slice(0, 6).map((r) => (
            <button
              key={r.run_id}
              type="button"
              onClick={() => setActiveId(r.run_id)}
              className={`rounded border px-2 py-0.5 text-[10px] ${
                activeId === r.run_id
                  ? 'border-cyan-400 bg-cyan-500/20 text-cyan-100'
                  : 'border-white/10 bg-white/[0.03] text-slate-300'
              }`}
            >
              {r.run_id} · {r.status} ({r.progress_pct}%)
            </button>
          ))}
        </div>
      ) : null}

      {cur && counts ? (
        <div className="space-y-2 rounded border border-white/10 bg-[#050b14] p-2.5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-bold text-white">{cur.run_id}</span>
              <span
                className={`rounded px-1.5 py-0.5 text-[10px] font-semibold ${
                  cur.grader_accepted
                    ? 'bg-emerald-500/20 text-emerald-300'
                    : cur.status === 'running'
                      ? 'bg-cyan-500/20 text-cyan-200'
                      : 'bg-amber-500/20 text-amber-200'
                }`}
              >
                {cur.status} · Grader: {cur.grader_accepted ? 'ACCEPTED' : 'PENDING'}
              </span>
              <span className="text-[10px] text-slate-400">
                steals={cur.work_steals} · requeued={cur.requeued_count}
              </span>
            </div>
            <div className="flex gap-1">
              {cur.status === 'running' ? (
                <Button type="button" size="xs" variant="outline" onClick={() => void stopRun(cur.run_id)} className="gap-1">
                  <Square className="size-3" /> Stop
                </Button>
              ) : null}
              <Button type="button" size="xs" variant="outline" onClick={() => void deleteRun(cur.run_id)} className="gap-1 text-rose-300">
                <Trash2 className="size-3" />
              </Button>
            </div>
          </div>

          <div className="flex flex-wrap gap-1">
            {(['announce', 'assign', 'notes', 'subtasks', 'landed'] as const).map((tbl) => (
              <button
                key={tbl}
                type="button"
                onClick={() => setActiveTable(tbl)}
                className={`rounded border px-2 py-0.5 text-[10px] font-mono ${
                  activeTable === tbl
                    ? 'border-emerald-400/60 bg-emerald-500/20 text-emerald-200'
                    : 'border-white/10 text-slate-400'
                }`}
              >
                {tbl} ({counts[tbl]})
              </button>
            ))}
          </div>

          <div className="max-h-48 overflow-y-auto rounded border border-white/10 bg-[#090f1d] p-2 font-mono text-[10px] text-slate-200">
            {activeTable === 'announce'
              ? (detail?.tables?.announce || []).map((a) => (
                  <div key={a.id} className="mb-1 border-b border-white/5 pb-1">
                    [{a.crew_id}/{a.author}/{a.kind}] {a.message}
                  </div>
                ))
              : null}
            {activeTable === 'assign'
              ? (detail?.tables?.assign || []).map((a) => (
                  <div key={a.id} className="mb-1 border-b border-white/5 pb-1">
                    [{a.crew_id}] ({a.status}) {a.captain_id}: {a.statement_title}
                  </div>
                ))
              : null}
            {activeTable === 'notes'
              ? (detail?.tables?.notes || []).map((n) => (
                  <div key={n.id} className="mb-1 border-b border-white/5 pb-1">
                    [{n.crew_id}/{n.author}] {n.note}
                  </div>
                ))
              : null}
            {activeTable === 'subtasks'
              ? (detail?.tables?.subtasks || []).map((s) => (
                  <div key={s.subtask_id} className="mb-1 border-b border-white/5 pb-1">
                    [{s.crew_id}] ({s.status}{s.claimed_by ? ` · ${s.claimed_by}` : ''}) {s.title}
                  </div>
                ))
              : null}
            {activeTable === 'landed'
              ? (detail?.tables?.landed || []).map((l) => (
                  <div key={l.id} className="mb-1 border-b border-white/5 pb-1">
                    [{l.crew_id}/{l.helper_id}]{l.commit_sha ? ` [${l.commit_sha}]` : ''} {l.summary}
                  </div>
                ))
              : null}
          </div>
        </div>
      ) : null}
    </div>
  )
}
