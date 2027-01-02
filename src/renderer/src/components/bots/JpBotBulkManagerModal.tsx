import React, { useMemo, useState } from 'react'
import { createPortal } from 'react-dom'
import { Check, Eye, Filter, Loader2, Trash2, Users, X } from 'lucide-react'
import { toast } from 'sonner'
import { Button } from '@/components/ui/button'
import { callBotRpc } from '@/lib/bot-hosts'
import { refreshBotHost } from '@/lib/bot-catalog'
import { callBotGroupRpc } from '@/lib/bot-group-rpc'
import { refreshBotGroups } from '@/lib/bot-group-list'
import type { Bot } from '../../../../shared/bot-types'
import type { BotGroup } from '../../../../shared/bots/bot-group'

export function JpBotBulkManagerModal({
  bots,
  groups,
  onClose
}: {
  bots: readonly Bot[]
  groups: readonly BotGroup[]
  onClose: () => void
}): React.JSX.Element {
  const [tab, setTab] = useState<'delete' | 'groups'>('delete')
  const [selectedBotIds, setSelectedBotIds] = useState<Set<string>>(() => new Set())
  const [filterGroupId, setFilterGroupId] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  // Group editor state
  const [selectedGroupId, setSelectedGroupId] = useState<string>(groups[0]?.id ?? '')
  const [showOnlyGroupMembers, setShowOnlyGroupMembers] = useState<boolean>(true)
  const activeGroup = useMemo(
    () => groups.find((g) => g.id === selectedGroupId) ?? groups[0] ?? null,
    [groups, selectedGroupId]
  )
  const [groupMemberIds, setGroupMemberIds] = useState<Set<string>>(
    () => new Set(activeGroup?.members.map((m) => m.botId) ?? [])
  )

  const activeFilterGroup = useMemo(
    () => (filterGroupId ? (groups.find((g) => g.id === filterGroupId) ?? null) : null),
    [groups, filterGroupId]
  )

  const botGroupNamesMap = useMemo(() => {
    const map = new Map<string, string[]>()
    for (const g of groups) {
      for (const m of g.members) {
        const arr = map.get(m.botId) ?? []
        arr.push(g.name)
        map.set(m.botId, arr)
      }
    }
    return map
  }, [groups])

  const visibleDeleteBots = useMemo(() => {
    if (!activeFilterGroup) return bots
    const memberIds = new Set(activeFilterGroup.members.map((m) => m.botId))
    return bots.filter((b) => memberIds.has(b.id))
  }, [bots, activeFilterGroup])

  const visibleGroupBots = useMemo(() => {
    if (!activeGroup || !showOnlyGroupMembers) return bots
    return bots.filter((b) => groupMemberIds.has(b.id))
  }, [bots, activeGroup, showOnlyGroupMembers, groupMemberIds])

  const selectGroupForEdit = (g: BotGroup): void => {
    setSelectedGroupId(g.id)
    setGroupMemberIds(new Set(g.members.map((m) => m.botId)))
    setShowOnlyGroupMembers(true)
  }

  const toggleBot = (id: string): void => {
    setSelectedBotIds((prev) => {
      const next = new Set(prev)
      if (next.has(id)) next.delete(id)
      else next.add(id)
      return next
    })
  }

  const handleFilterByGroup = (g: BotGroup): void => {
    if (filterGroupId === g.id) {
      setFilterGroupId(null)
      setSelectedBotIds(new Set())
      return
    }
    const existingIds = new Set(bots.map((b) => b.id))
    const memberIds = g.members.map((m) => m.botId).filter((id) => existingIds.has(id))
    setFilterGroupId(g.id)
    setSelectedBotIds(new Set(memberIds))
  }

  const deleteSelectedBots = async (): Promise<void> => {
    if (selectedBotIds.size === 0) return
    setBusy(true)
    try {
      const targets = bots.filter((b) => selectedBotIds.has(b.id))
      const hosts = new Set<string>()
      for (const bot of targets) {
        await callBotRpc(bot, 'bots.delete', { botId: bot.id })
        hosts.add(bot.hostId)
      }
      for (const hostId of hosts) {
        await refreshBotHost(hostId as Bot['hostId'])
      }
      await refreshBotGroups()
      toast.success(`${targets.length} bot(s) eliminados`)
      setSelectedBotIds(new Set())
      setFilterGroupId(null)
      onClose()
    } catch (err) {
      toast.error(`Error eliminando bots: ${err instanceof Error ? err.message : String(err)}`)
    } finally {
      setBusy(false)
    }
  }

  const saveGroupMembers = async (): Promise<void> => {
    if (!activeGroup) return
    setBusy(true)
    try {
      const localIds = [...groupMemberIds].filter((id) =>
        bots.some((b) => b.id === id && b.hostId === activeGroup.hostId)
      )
      await callBotGroupRpc(activeGroup, 'bots.groups.update', {
        groupId: activeGroup.id,
        revision: activeGroup.revision,
        name: activeGroup.name,
        botIds: localIds
      })
      await refreshBotGroups()
      toast.success(`Grupo "${activeGroup.name}" actualizado (${localIds.length} bots)`)
      onClose()
    } catch (err) {
      toast.error(`Error actualizando grupo: ${err instanceof Error ? err.message : String(err)}`)
    } finally {
      setBusy(false)
    }
  }

  return createPortal(
    <div className="dark andromeda-dark-scope fixed inset-0 z-[1000] flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm">
      <div className="flex max-h-[85vh] w-full max-w-xl flex-col overflow-hidden rounded-xl border border-emerald-500/35 bg-[#0d111a] text-slate-100 shadow-2xl">
        <div className="flex items-center justify-between border-b border-white/10 px-4 py-3">
          <div className="flex items-center gap-2 text-sm font-semibold text-white">
            <Users className="size-4 text-emerald-400" />
            Gestor Rápido de Bots y Grupos
          </div>
          <Button
            variant="ghost"
            size="icon-xs"
            onClick={onClose}
            className="text-slate-300 hover:bg-white/10 hover:text-white"
            aria-label="Cerrar"
          >
            <X className="size-4" />
          </Button>
        </div>

        <div className="flex gap-1.5 border-b border-white/10 bg-[#090d16] px-4 py-2 text-xs">
          <button
            type="button"
            onClick={() => setTab('delete')}
            className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 font-medium transition ${
              tab === 'delete'
                ? 'bg-rose-500/20 text-rose-200 ring-1 ring-rose-500/45'
                : 'text-slate-300 hover:bg-white/10 hover:text-white'
            }`}
          >
            <Trash2 className="size-3.5" />
            Eliminar Bots ({bots.length})
          </button>
          <button
            type="button"
            onClick={() => setTab('groups')}
            className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 font-medium transition ${
              tab === 'groups'
                ? 'bg-emerald-500/20 text-emerald-200 ring-1 ring-emerald-500/45'
                : 'text-slate-300 hover:bg-white/10 hover:text-white'
            }`}
          >
            <Users className="size-3.5" />
            Añadir / Quitar Bots en Grupos ({groups.length})
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-4 text-xs">
          {tab === 'delete' ? (
            <>
              <div className="mb-2 flex flex-wrap items-center gap-1.5">
                <button
                  type="button"
                  onClick={() => {
                    setFilterGroupId(null)
                    setSelectedBotIds(new Set())
                  }}
                  className={`inline-flex items-center gap-1 rounded-md border px-2.5 py-1 text-[11px] font-medium transition ${
                    activeFilterGroup === null
                      ? 'border-cyan-400/60 bg-cyan-500/20 text-cyan-200'
                      : 'border-white/15 bg-[#121927] text-slate-200 hover:border-white/30 hover:bg-white/10'
                  }`}
                >
                  <Eye className="size-3" />
                  Todos ({bots.length})
                </button>
                {groups.map((g) => {
                  const isActive = activeFilterGroup?.id === g.id
                  const existingCount = g.members.filter((m) => bots.some((b) => b.id === m.botId)).length
                  return (
                    <button
                      key={g.id}
                      type="button"
                      onClick={() => handleFilterByGroup(g)}
                      className={`inline-flex items-center gap-1 rounded-md border px-2.5 py-1 text-[11px] font-medium transition ${
                        isActive
                          ? 'border-emerald-400/70 bg-emerald-500/25 text-emerald-100 ring-1 ring-emerald-400/40'
                          : 'border-white/15 bg-[#121927] text-slate-200 hover:border-emerald-400/40 hover:bg-emerald-500/10'
                      }`}
                    >
                      <Filter className="size-3" />
                      {g.name} ({existingCount})
                    </button>
                  )
                })}
              </div>

              <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-1.5">
                  <button
                    type="button"
                    onClick={() => setSelectedBotIds(new Set(visibleDeleteBots.map((b) => b.id)))}
                    className="rounded-md border border-white/15 bg-slate-800 px-2.5 py-1 text-[11px] font-medium text-slate-100 transition hover:bg-slate-700"
                  >
                    Seleccionar visibles ({visibleDeleteBots.length})
                  </button>
                  <button
                    type="button"
                    onClick={() => setSelectedBotIds(new Set())}
                    className="rounded-md border border-white/15 bg-[#121927] px-2.5 py-1 text-[11px] font-medium text-slate-300 transition hover:bg-white/10 hover:text-white"
                  >
                    Limpiar
                  </button>
                </div>
                {selectedBotIds.size > 0 ? (
                  <span className="text-[11px] font-semibold text-rose-300">
                    {selectedBotIds.size} seleccionado(s)
                  </span>
                ) : null}
              </div>

              {activeFilterGroup ? (
                <div className="mb-2 flex items-center justify-between gap-2 rounded-md border border-emerald-500/35 bg-emerald-950/40 px-2.5 py-1.5 text-[11px] text-emerald-200">
                  <span>
                    Mostrando solo <strong>{visibleDeleteBots.length}</strong> bot(s) de{' '}
                    <strong>{activeFilterGroup.name}</strong>
                  </span>
                  <button
                    type="button"
                    onClick={() => {
                      setFilterGroupId(null)
                      setSelectedBotIds(new Set())
                    }}
                    className="rounded border border-emerald-400/40 bg-emerald-500/15 px-2 py-0.5 text-[10.5px] font-semibold text-emerald-100 hover:bg-emerald-500/25"
                  >
                    Ver todos ({bots.length})
                  </button>
                </div>
              ) : null}

              <div className="max-h-72 space-y-1 overflow-y-auto rounded-lg border border-white/10 bg-[#090d16] p-2">
                {visibleDeleteBots.length === 0 ? (
                  <div className="py-6 text-center text-[11px] text-slate-400">
                    No hay bots en este grupo.
                  </div>
                ) : (
                  visibleDeleteBots.map((b) => {
                    const checked = selectedBotIds.has(b.id)
                    const gNames = botGroupNamesMap.get(b.id) ?? []
                    return (
                      <label
                        key={b.id}
                        data-bot-row="true"
                        data-bot-name={b.name}
                        className={`flex cursor-pointer items-center gap-2 rounded px-2 py-1.5 transition ${
                          checked ? 'bg-rose-500/15 ring-1 ring-rose-500/30' : 'hover:bg-white/5'
                        }`}
                      >
                        <input
                          type="checkbox"
                          checked={checked}
                          onChange={() => toggleBot(b.id)}
                          className="accent-rose-500"
                        />
                        <span className="min-w-0 flex-1 truncate text-slate-100">{b.name}</span>
                        {gNames.length > 0 && !activeFilterGroup ? (
                          <span className="hidden max-w-[140px] truncate rounded bg-white/5 px-1.5 py-0.5 text-[9.5px] text-slate-300 sm:inline">
                            {gNames[0]}
                          </span>
                        ) : null}
                        <span className="shrink-0 text-[10px] text-slate-400">{b.agent}</span>
                      </label>
                    )
                  })
                )}
              </div>
              <div className="mt-3 flex justify-end gap-2">
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={onClose}
                  className="text-slate-300 hover:bg-white/10 hover:text-white"
                >
                  Cancelar
                </Button>
                <Button
                  size="sm"
                  disabled={busy || selectedBotIds.size === 0}
                  onClick={() => void deleteSelectedBots()}
                  className="bg-rose-600 font-semibold text-white hover:bg-rose-500"
                >
                  {busy ? <Loader2 className="mr-1.5 size-3.5 animate-spin" /> : <Trash2 className="mr-1.5 size-3.5" />}
                  Eliminar {selectedBotIds.size} bot(s)
                </Button>
              </div>
            </>
          ) : (
            <>
              {groups.length === 0 ? (
                <p className="text-slate-400">No hay grupos creados todavía.</p>
              ) : (
                <>
                  <div className="mb-2 flex flex-wrap gap-1.5">
                    {groups.map((g) => {
                      const isSelected = activeGroup?.id === g.id
                      return (
                        <button
                          key={g.id}
                          type="button"
                          onClick={() => selectGroupForEdit(g)}
                          className={`inline-flex items-center gap-1 rounded-md border px-2.5 py-1 text-[11px] font-medium transition ${
                            isSelected
                              ? 'border-emerald-400/70 bg-emerald-500/25 text-emerald-100 ring-1 ring-emerald-400/40'
                              : 'border-white/15 bg-[#121927] text-slate-200 hover:border-emerald-400/40 hover:bg-emerald-500/10'
                          }`}
                        >
                          <Users className="size-3" />
                          {g.name} ({g.members.length})
                        </button>
                      )
                    })}
                  </div>
                  {activeGroup ? (
                    <>
                      <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                        <span className="text-[11px] text-slate-300">
                          Grupo: <strong className="text-white">{activeGroup.name}</strong>
                        </span>
                        <div className="flex items-center gap-1">
                          <button
                            type="button"
                            onClick={() => setShowOnlyGroupMembers(true)}
                            className={`rounded-md border px-2 py-0.5 text-[10.5px] font-medium transition ${
                              showOnlyGroupMembers
                                ? 'border-emerald-400/60 bg-emerald-500/20 text-emerald-200'
                                : 'border-white/15 bg-[#121927] text-slate-300 hover:bg-white/10'
                            }`}
                          >
                            Solo miembros ({groupMemberIds.size})
                          </button>
                          <button
                            type="button"
                            onClick={() => setShowOnlyGroupMembers(false)}
                            className={`rounded-md border px-2 py-0.5 text-[10.5px] font-medium transition ${
                              !showOnlyGroupMembers
                                ? 'border-cyan-400/60 bg-cyan-500/20 text-cyan-200'
                                : 'border-white/15 bg-[#121927] text-slate-300 hover:bg-white/10'
                            }`}
                          >
                            Todos los bots ({bots.length})
                          </button>
                        </div>
                      </div>
                      <div className="max-h-72 space-y-1 overflow-y-auto rounded-lg border border-white/10 bg-[#090d16] p-2">
                        {visibleGroupBots.length === 0 ? (
                          <div className="py-6 text-center text-[11px] text-slate-400">
                            Este grupo no tiene miembros seleccionados. Pulsa &quot;Todos los bots&quot; para añadir.
                          </div>
                        ) : (
                          visibleGroupBots.map((b) => {
                            const inGroup = groupMemberIds.has(b.id)
                            return (
                              <label
                                key={b.id}
                                data-group-bot-row="true"
                                className={`flex cursor-pointer items-center gap-2 rounded px-2 py-1.5 transition ${
                                  inGroup ? 'bg-emerald-500/10 ring-1 ring-emerald-500/25' : 'hover:bg-white/5'
                                }`}
                              >
                                <input
                                  type="checkbox"
                                  checked={inGroup}
                                  onChange={() =>
                                    setGroupMemberIds((prev) => {
                                      const next = new Set(prev)
                                      if (next.has(b.id)) next.delete(b.id)
                                      else next.add(b.id)
                                      return next
                                    })
                                  }
                                  className="accent-emerald-400"
                                />
                                <span className="min-w-0 flex-1 truncate text-slate-100">{b.name}</span>
                                <span className="shrink-0 text-[10px] text-slate-400">{b.agent}</span>
                                {inGroup ? <Check className="size-3.5 shrink-0 text-emerald-400" /> : null}
                              </label>
                            )
                          })
                        )}
                      </div>
                      <div className="mt-3 flex justify-end gap-2">
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={onClose}
                          className="text-slate-300 hover:bg-white/10 hover:text-white"
                        >
                          Cancelar
                        </Button>
                        <Button
                          size="sm"
                          disabled={busy}
                          onClick={() => void saveGroupMembers()}
                          className="bg-emerald-500 font-semibold text-black hover:bg-emerald-400"
                        >
                          {busy ? <Loader2 className="mr-1.5 size-3.5 animate-spin" /> : null}
                          Guardar Miembros ({groupMemberIds.size})
                        </Button>
                      </div>
                    </>
                  ) : null}
                </>
              )}
            </>
          )}
        </div>
      </div>
    </div>,
    document.body
  )
}
