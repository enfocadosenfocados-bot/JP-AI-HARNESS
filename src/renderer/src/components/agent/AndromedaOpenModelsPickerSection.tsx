import React, { useEffect, useState } from 'react'
import { Check, Download, Sparkles } from 'lucide-react'
import { CommandGroup, CommandItem, CommandSeparator } from '@/components/ui/command'

const BRIDGE_URL = 'http://127.0.0.1:4849'

type ReadyOpenModel = {
  id: string
  label: string
  provider: string
  kind: 'router' | 'cloud-free' | 'ollama'
  sizeLabel: string
  installed: boolean
}

type StatusPayload = {
  ok?: boolean
  selectedModel?: string
  models?: ReadyOpenModel[]
}

export function AndromedaOpenModelsPickerSection({
  query,
  agentId,
  disabled,
  onPickNative
}: {
  query: string
  agentId: string
  disabled?: boolean
  onPickNative?: (modelId: string) => void
}): React.JSX.Element | null {
  const [models, setModels] = useState<ReadyOpenModel[]>([])
  const [selectedId, setSelectedId] = useState<string>('freellmapi/auto-free')

  useEffect(() => {
    let active = true
    const load = async (): Promise<void> => {
      try {
        const ac = new AbortController()
        const timer = window.setTimeout(() => ac.abort(), 1500)
        const r = await fetch(`${BRIDGE_URL}/openmodels/status`, { signal: ac.signal })
        window.clearTimeout(timer)
        if (!r.ok) return
        const data = (await r.json()) as StatusPayload
        if (!active || !data.ok || !Array.isArray(data.models)) return
        const ready = data.models.filter(
          (m) => m.id === 'freellmapi/auto-free' || (m.kind === 'ollama' && m.installed)
        )
        setModels(ready)
        if (data.selectedModel) setSelectedId(data.selectedModel)
      } catch {
        // silent fail when local bridge is offline
      }
    }
    void load()
    const onRefresh = (): void => {
      void load()
    }
    const onSelected = (ev: Event): void => {
      const next = (ev as CustomEvent<string>).detail
      if (next) setSelectedId(next)
    }
    window.addEventListener('andromeda:models-updated', onRefresh)
    window.addEventListener('andromeda:select-model', onSelected)
    return () => {
      active = false
      window.removeEventListener('andromeda:models-updated', onRefresh)
      window.removeEventListener('andromeda:select-model', onSelected)
    }
  }, [])

  const q = query.trim().toLowerCase()
  const filtered = q
    ? models.filter(
        (m) =>
          m.label.toLowerCase().includes(q) ||
          m.id.toLowerCase().includes(q) ||
          m.provider.toLowerCase().includes(q) ||
          'ollama'.includes(q) ||
          'openmodel'.includes(q) ||
          'free'.includes(q)
      )
    : models

  if (filtered.length === 0 && q) return null

  const handleSelect = (modelId: string): void => {
    setSelectedId(modelId)
    void fetch(`${BRIDGE_URL}/openmodels/select`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ modelId })
    }).catch(() => {})
    window.dispatchEvent(new CustomEvent('andromeda:select-model', { detail: modelId }))
    if (onPickNative && (agentId === 'opencode' || agentId === 'opencode2')) {
      onPickNative(modelId)
    }
  }

  return (
    <>
      <CommandSeparator />
      <CommandGroup heading="OpenModel & Ollama ($0 · Listos)">
        {filtered.map((m) => {
          const isCurrent = selectedId === m.id
          return (
            <CommandItem
              key={`andromeda-om-${m.id}`}
              value={`andromeda-om-${m.id}`}
              keywords={[m.label, m.id, m.provider, 'ollama', 'openmodel', 'free']}
              selection="palette"
              disabled={disabled}
              onMouseDown={(event) => event.preventDefault()}
              onSelect={() => handleSelect(m.id)}
            >
              <Sparkles className="mr-1.5 size-3.5 shrink-0 text-cyan-400" />
              <span className="flex min-w-0 flex-1 items-baseline gap-2">
                <span className="min-w-0 truncate">{m.label}</span>
                <span className="min-w-0 shrink-[0.2] truncate text-xs text-muted-foreground">
                  {m.kind === 'router' ? '0 MB · Router Gratuito' : `${m.sizeLabel} · Local`}
                </span>
              </span>
              <span className="flex size-3.5 shrink-0 items-center justify-center">
                {isCurrent ? <Check className="size-3.5 text-emerald-400" /> : null}
              </span>
            </CommandItem>
          )
        })}
        <CommandItem
          value="andromeda-om-manage"
          keywords={['descargar', 'gestionar', 'openmodel', 'ollama', 'modelos']}
          selection="palette"
          disabled={disabled}
          onMouseDown={(event) => event.preventDefault()}
          onSelect={() => {
            window.dispatchEvent(
              new CustomEvent('andromeda:open-tab', { detail: 'openmodel-ollama' })
            )
          }}
        >
          <Download className="mr-1.5 size-3.5 shrink-0 text-emerald-400" />
          <span className="truncate font-medium text-emerald-500">
            + Descargar / Gestionar OpenModel &amp; Ollama…
          </span>
        </CommandItem>
      </CommandGroup>
    </>
  )
}
