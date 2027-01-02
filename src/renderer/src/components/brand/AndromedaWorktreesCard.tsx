import { useState } from 'react'
import { GitBranch, GitMerge, Loader2, Trash2 } from 'lucide-react'

interface WorktreeItem {
  path: string
  head: string
  branch: string
  isMain: boolean
  isAgent: boolean
  dirtyFiles: number
}

interface AndromedaWorktreesCardProps {
  bridgeFetch: (path: string, init?: RequestInit) => Promise<Response>
  useWorktrees: boolean
  onToggleUseWorktrees: (v: boolean) => void
  defaultRepoPath?: string
}

export function AndromedaWorktreesCard({
  bridgeFetch,
  useWorktrees,
  onToggleUseWorktrees,
  defaultRepoPath = ''
}: AndromedaWorktreesCardProps): React.JSX.Element {
  const [repoPath, setRepoPath] = useState(defaultRepoPath)
  const [rolesText, setRolesText] = useState('backend, frontend, qa')
  const [items, setItems] = useState<WorktreeItem[]>([])
  const [diffText, setDiffText] = useState('')
  const [msg, setMsg] = useState('')
  const [busy, setBusy] = useState(false)

  const refresh = async (pathVal = repoPath): Promise<void> => {
    if (!pathVal.trim()) return
    setBusy(true)
    setMsg('')
    try {
      const r = await bridgeFetch(`/worktrees/list?repoPath=${encodeURIComponent(pathVal.trim())}`)
      const d = (await r.json().catch(() => ({}))) as { ok?: boolean; worktrees?: WorktreeItem[]; error?: string }
      if (!r.ok || !d.ok) setMsg(d.error || `Repo inválido (HTTP ${r.status})`)
      else setItems(d.worktrees || [])
    } catch (err) {
      setMsg(`Error: ${err instanceof Error ? err.message : String(err)}`)
    } finally {
      setBusy(false)
    }
  }

  const createBatch = async (): Promise<void> => {
    if (!repoPath.trim()) {
      setMsg('Ingresa la ruta del repositorio Git.')
      return
    }
    setBusy(true)
    setMsg('')
    try {
      const roles = rolesText.split(',').map((s) => s.trim()).filter(Boolean)
      const r = await bridgeFetch('/worktrees/create', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ repoPath: repoPath.trim(), roles })
      })
      const d = (await r.json().catch(() => ({}))) as { ok?: boolean; created?: Array<unknown>; error?: string }
      if (!r.ok || !d.ok) setMsg(d.error || `No se pudieron crear worktrees (HTTP ${r.status})`)
      else setMsg(`Creados ${d.created?.length || 0} worktrees aislados`)
      await refresh(repoPath)
    } catch (err) {
      setMsg(`Error: ${err instanceof Error ? err.message : String(err)}`)
    } finally {
      setBusy(false)
    }
  }

  const viewDiff = async (wtPath: string): Promise<void> => {
    try {
      const r = await bridgeFetch('/worktrees/diff', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ worktreePath: wtPath })
      })
      const d = (await r.json().catch(() => ({}))) as { ok?: boolean; statusShort?: string; diff?: string; error?: string }
      setDiffText(r.ok && d.ok ? [d.statusShort, d.diff].filter(Boolean).join('\n\n') || '(Sin cambios)' : d.error || `Error HTTP ${r.status}`)
    } catch (err) {
      setDiffText(`Error: ${err instanceof Error ? err.message : String(err)}`)
    }
  }

  const mergeOne = async (branch: string): Promise<void> => {
    setBusy(true)
    try {
      const r = await bridgeFetch('/worktrees/merge', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ repoPath: repoPath.trim(), branch, removeAfter: true })
      })
      const d = (await r.json().catch(() => ({}))) as { ok?: boolean; conflict?: boolean; error?: string }
      if (!r.ok || !d.ok) setMsg(d.conflict ? `Conflicto abortado limpiamente: ${d.error}` : d.error || `Error en merge (HTTP ${r.status})`)
      else setMsg(`Rama ${branch} mergeada y limpiada OK`)
      await refresh(repoPath)
    } catch (err) {
      setMsg(`Error: ${err instanceof Error ? err.message : String(err)}`)
    } finally {
      setBusy(false)
    }
  }

  const removeOne = async (wt: WorktreeItem): Promise<void> => {
    setBusy(true)
    try {
      const r = await bridgeFetch('/worktrees/remove', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ repoPath: repoPath.trim(), worktreePath: wt.path, branch: wt.branch, deleteBranch: true })
      })
      const d = (await r.json().catch(() => ({}))) as { ok?: boolean; error?: string }
      if (!r.ok || d.ok === false) {
        setMsg(`Error: ${d.error || `HTTP ${r.status}`}`)
        return
      }
      setMsg(`Worktree ${wt.branch} eliminado.`)
      await refresh(repoPath)
    } catch (err) {
      setMsg(`Error: ${err instanceof Error ? err.message : String(err)}`)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="mt-3 rounded-lg border border-emerald-400/30 bg-[#0b1020] p-3">
      <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
        <label className="flex cursor-pointer items-center gap-2 text-xs font-semibold text-emerald-200">
          <input
            type="checkbox"
            checked={useWorktrees}
            onChange={(e) => onToggleUseWorktrees(e.target.checked)}
            className="accent-emerald-400"
          />
          <GitBranch className="size-3.5" />
          Aislar cada agente en su propio Git Worktree paralelo
        </label>
      </div>

      <div className="mb-2 grid grid-cols-1 gap-1.5 sm:grid-cols-3">
        <input
          value={repoPath}
          onChange={(e) => setRepoPath(e.target.value)}
          placeholder="Ruta del repo Git..."
          className="rounded border border-white/10 bg-[#0f131c] px-2.5 py-1 text-xs text-white"
        />
        <input
          value={rolesText}
          onChange={(e) => setRolesText(e.target.value)}
          placeholder="Roles: backend, frontend, qa"
          className="rounded border border-white/10 bg-[#0f131c] px-2.5 py-1 text-xs text-white"
        />
        <div className="flex gap-1.5">
          <button
            type="button"
            disabled={busy}
            onClick={() => void createBatch()}
            className="flex-1 rounded bg-emerald-500 px-2 py-1 text-xs font-bold text-black hover:bg-emerald-400 disabled:opacity-50"
          >
            {busy ? <Loader2 className="mx-auto size-3 animate-spin" /> : 'Crear Worktrees'}
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={() => void refresh()}
            className="rounded bg-white/10 px-2.5 py-1 text-xs font-semibold text-white hover:bg-white/20"
          >
            Listar
          </button>
        </div>
      </div>

      {msg ? <div className="mb-1.5 text-[11px] text-amber-200">{msg}</div> : null}

      {items.length > 0 ? (
        <div className="space-y-1">
          {items.map((wt) => (
            <div key={wt.path} className="flex flex-wrap items-center justify-between gap-2 rounded border border-white/10 bg-[#060a14] px-2.5 py-1.5 text-[11px]">
              <div className="min-w-0">
                <strong className="text-cyan-200">{wt.branch || '(detached)'}</strong>{' '}
                <span className="text-slate-400">({wt.dirtyFiles} dirty)</span>
              </div>
              <div className="flex items-center gap-1">
                <button type="button" onClick={() => void viewDiff(wt.path)} className="rounded bg-white/10 px-2 py-0.5 text-[10px] text-white">
                  Diff
                </button>
                {!wt.isMain ? (
                  <>
                    <button
                      type="button"
                      onClick={() => void mergeOne(wt.branch)}
                      className="inline-flex items-center gap-0.5 rounded bg-emerald-500/25 px-2 py-0.5 text-[10px] text-emerald-200"
                    >
                      <GitMerge className="size-3" /> Merge
                    </button>
                    <button
                      type="button"
                      onClick={() => void removeOne(wt)}
                      className="rounded bg-rose-500/20 px-1.5 py-0.5 text-[10px] text-rose-200"
                    >
                      <Trash2 className="size-3" />
                    </button>
                  </>
                ) : null}
              </div>
            </div>
          ))}
        </div>
      ) : null}

      {diffText ? (
        <pre className="mt-2 max-h-36 overflow-auto rounded border border-white/10 bg-[#050811] p-2 font-mono text-[10px] text-emerald-100">
          {diffText}
        </pre>
      ) : null}
    </div>
  )
}
