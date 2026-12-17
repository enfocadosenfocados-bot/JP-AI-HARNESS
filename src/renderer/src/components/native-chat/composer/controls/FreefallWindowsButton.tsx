import React, { useState } from 'react'
import { Check, Copy, Mic, Monitor } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover'

export function FreefallWindowsButton(): React.JSX.Element {
  const [open, setOpen] = useState(false)
  const [status, setStatus] = useState<'idle' | 'checking' | 'online' | 'offline'>('idle')
  const [statusDetail, setStatusDetail] = useState('Pulsa Probar para verificar Freefall Windows.')
  const [copiedCmd, setCopiedCmd] = useState<string | null>(null)

  const checkFreefall = async (): Promise<void> => {
    setStatus('checking')
    try {
      const res = await fetch('http://127.0.0.1:4849/health', { signal: AbortSignal.timeout(1500) })
      if (res.ok) {
        const data = (await res.json()) as { metrics?: { width?: number; height?: number } }
        setStatus('online')
        setStatusDetail(
          `Freefall Windows Bridge activo (${data.metrics?.width ?? 1920}x${data.metrics?.height ?? 1080})`
        )
        return
      }
    } catch {
      // Try Freefall Brain port 8765
    }
    try {
      const res = await fetch('http://127.0.0.1:8765/health', { signal: AbortSignal.timeout(1500) })
      if (res.ok) {
        setStatus('online')
        setStatusDetail('Freefall Brain activo en 127.0.0.1:8765 (Voz + Pantalla listo)')
        return
      }
    } catch {
      // Offline
    }
    setStatus('offline')
    setStatusDetail(
      'Inicia INICIAR_FREEFALL_WINDOWS.bat para activar el servidor local de Voz + Pantalla.'
    )
  }

  const copyCommand = (cmd: string): void => {
    void navigator.clipboard?.writeText(cmd)
    setCopiedCmd(cmd)
    setTimeout(() => setCopiedCmd(null), 1500)
  }

  const commands = [
    {
      label: 'Ejecutar tarea por pantalla (Windows)',
      cmd: 'cd "services/freefall-windows" && uv run freefall run "abre el navegador y revisa mi proyecto"'
    },
    {
      label: 'Diagnóstico Freefall Windows',
      cmd: 'cd "services/freefall-windows" && uv run freefall doctor'
    },
    {
      label: 'Levantar servidor MCP de Freefall',
      cmd: 'cd "services/freefall-windows" && uv run freefall mcp'
    }
  ]

  return (
    <Popover
      open={open}
      onOpenChange={(next) => {
        setOpen(next)
        if (next && status === 'idle') {
          void checkFreefall()
        }
      }}
    >
      <PopoverTrigger asChild>
        <Button
          type="button"
          variant="ghost"
          size="xs"
          title="Freefall Windows — Computer Use (Voz + Pantalla)"
          aria-label="Freefall Windows Computer Use"
          className="gap-1 text-emerald-400 hover:bg-emerald-500/15 hover:text-emerald-300"
        >
          <Monitor className="size-3.5" />
          <Mic className="size-3" />
          <span className="hidden text-[11px] font-medium sm:inline">Freefall</span>
        </Button>
      </PopoverTrigger>
      <PopoverContent side="top" align="end" tone="menu" className="w-80 p-3 text-xs">
        <div className="flex flex-col gap-2.5">
          <div className="flex items-center justify-between">
            <span className="font-bold text-white">🖥️ Freefall Windows (Voz + Pantalla)</span>
            <span
              className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                status === 'online'
                  ? 'bg-emerald-500/20 text-emerald-300'
                  : status === 'checking'
                    ? 'bg-sky-500/20 text-sky-300'
                    : 'bg-amber-500/20 text-amber-300'
              }`}
            >
              {status === 'online' ? 'ACTIVO' : status === 'checking' ? 'VERIFICANDO...' : 'LISTO'}
            </span>
          </div>
          <p className="text-[11px] text-slate-400">{statusDetail}</p>
          <div className="flex flex-col gap-1.5">
            {commands.map((item) => (
              <button
                key={item.label}
                type="button"
                onClick={() => copyCommand(item.cmd)}
                className="flex items-center justify-between rounded-md border border-white/10 bg-white/5 px-2.5 py-1.5 text-left text-[11px] text-slate-200 hover:border-emerald-400/50 hover:bg-emerald-500/10"
              >
                <span>{item.label}</span>
                {copiedCmd === item.cmd ? (
                  <Check className="size-3.5 text-emerald-400" />
                ) : (
                  <Copy className="size-3.5 text-slate-400" />
                )}
              </button>
            ))}
          </div>
          <Button type="button" size="xs" variant="outline" onClick={() => void checkFreefall()}>
            Verificar conexión Freefall Windows
          </Button>
        </div>
      </PopoverContent>
    </Popover>
  )
}
