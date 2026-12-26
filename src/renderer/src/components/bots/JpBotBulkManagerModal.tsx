import React, { useMemo, useState } from 'react'
import { createPortal } from 'react-dom'
import { Check, Loader2, Trash2, Users, X } from 'lucide-react'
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
  const [busy, setBusy] = useState(false)

  // Group editor state
  const [selectedGroupId, setSelectedGroupId] = useState<string>(groups[0]?.id ?? '')
  const activeGroup = useMemo(
    () => groups.find((g) => g.id === selectedGroupId) ?? groups[0] ?? null,
    [groups, selectedGroupId]
  )
  const [groupMemberIds, setGroupMemberIds] = useState<Set<string>>(
    () => new Set(activeGroup?.members.map((m) => m.botId) ?? [])
  )

  const selectGroupForEdit = (g: BotGroup): void => {
    setSelectedGroupId(g.id)
    setGroupMemberIds(new Set(g.members.map((m) => m.botId)))
  }

  const toggleBot = (id: string): void => {
    setSelectedBotIds((prev) => {
      const next = new Set(prev)
      if (next.has(id)) next.delete(id)
      else next.add(id)
      return next
    })
  }

  const selectAllOfGroup = (g: BotGroup): void => {
    setSelectedBotIds((prev) => {
      const next = new Set(prev)
      for (const m of g.members) next.add(m.botId)
      return next
    })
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
      toast.success(`🗑️ ${targets.length} bot(s) eliminados`)
      setSelectedBotIds(new Set())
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
      toast.success(`✅ Grupo "${activeGroup.name}" actualizado (${localIds.length} bots)`)
      onClose()
    } catch (err) {
      toast.error(`Error actualizando grupo: ${err instanceof Error ? err.message : String(err)}`)
    } finally {
      setBusy(false)
    }
  }

  return createPortal(
    <div className="fixed inset-0 z-[1000] flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm">
      <div className="flex max-h-[85vh] w-full max-w-xl flex-col overflow-hidden rounded-xl border border-emerald-500/30 bg-[#0d111a] text-slate-100 shadow-2xl">
        <div className="flex items-center justify-between border-b border-white/10 px-4 py-3">
          <div className="flex items-center gap-2 text-sm font-semibold text-white">
            <Users className="size-4 text-emerald-400" />
            Gestor Rápido de Bots y Grupos
          </div>
          <Button variant="ghost" size="icon-xs" onClick={onClose}>
            <X className="size-4" />
          </Button>
        </div>

        <div className="flex gap-1.5 border-b border-white/10 bg-[#090d16] px-4 py-2 text-xs">
          <button
            type="button"
            onClick={() => setTab('delete')}
            className={`rounded-md px-3 py-1.5 font-medium ${
              tab === 'delete'
                ? 'bg-rose-500/20 text-rose-300 ring-1 ring-rose-500/40'
                : 'text-slate-400 hover:bg-white/5'
            }`}
          >
            🗑️ Eliminar Bots ({bots.length})
          </button>
          <button
            type="button"
            onClick={() => setTab('groups')}
            className={`rounded-md px-3 py-1.5 font-medium ${
              tab === 'groups'
                ? 'bg-emerald-500/20 text-emerald-300 ring-1 ring-emerald-500/40'
                : 'text-slate-400 hover:bg-white/5'
            }`}
          >
            👥 Añadir / Quitar Bots en Grupos ({groups.length})
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-4 text-xs">
          {tab === 'delete' ? (
            <>
              <div className="mb-2 flex flex-wrap items-center gap-1.5">
                <Button
                  type="button"
                  size="xs"
                  variant="outline"
                  onClick={() => setSelectedBotIds(new Set(bots.map((b) => b.id)))}
                >
                  Seleccionar todos
                </Button>
                <Button
                  type="button"
                  size="xs"
                  variant="outline"
                  onClick={() => setSelectedBotIds(new Set())}
                >
                  Limpiar
                </Button>
                {groups.map((g) => (
                  <Button
                    key={g.id}
                    type="button"
                    size="xs"
                    variant="outline"
                    onClick={() => selectAllOfGroup(g)}
                  >
                    + Todos de {g.name}
                  </Button>
                ))}
              </div>
              <div className="max-h-72 space-y-1 overflow-y-auto rounded-lg border border-white/10 bg-[#090d16] p-2">
                {bots.map((b) => {
                  const checked = selectedBotIds.has(b.id)
                  return (
                    <label
                      key={b.id}
                      className="flex cursor-pointer items-center gap-2 rounded px-2 py-1.5 hover:bg-white/5"
                    >
                      <input
                        type="checkbox"
                        checked={checked}
                        onChange={() => toggleBot(b.id)}
                        className="accent-rose-500"
                      />
                      <span className="flex-1 truncate text-slate-100">{b.name}</span>
                      <span className="text-[10px] text-slate-400">{b.agent}</span>
                    </label>
                  )
                })}
              </div>
              <div className="mt-3 flex justify-end gap-2">
                <Button variant="ghost" size="sm" onClick={onClose}>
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
                    {groups.map((g) => (
                      <Button
                        key={g.id}
                        type="button"
                        size="xs"
                        variant={activeGroup?.id === g.id ? 'secondary' : 'outline'}
                        onClick={() => selectGroupForEdit(g)}
                      >
                        {g.name} ({g.members.length})
                      </Button>
                    ))}
                  </div>
                  {activeGroup ? (
                    <>
                      <div className="mb-1.5 text-[11px] text-slate-400">
                        Marca los bots que pertenecen a <strong className="text-white">{activeGroup.name}</strong>:
                      </div>
                      <div className="max-h-72 space-y-1 overflow-y-auto rounded-lg border border-white/10 bg-[#090d16] p-2">
                        {bots.map((b) => {
                          const inGroup = groupMemberIds.has(b.id)
                          return (
                            <label
                              key={b.id}
                              className="flex cursor-pointer items-center gap-2 rounded px-2 py-1.5 hover:bg-white/5"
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
                              <span className="flex-1 truncate text-slate-100">{b.name}</span>
                              {inGroup ? <Check className="size-3.5 text-emerald-400" /> : null}
                            </label>
                          )
                        })}
                      </div>
                      <div className="mt-3 flex justify-end gap-2">
                        <Button variant="ghost" size="sm" onClick={onClose}>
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
