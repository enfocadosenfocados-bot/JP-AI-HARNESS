import React, { useState } from 'react'
import { Camera, Loader2, Mic, Monitor, Play } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover'

const BRIDGE_URL = 'http://127.0.0.1:4849'

export function FreefallWindowsButton(): React.JSX.Element {
  const [open, setOpen] = useState(false)
  const [status, setStatus] = useState<'idle' | 'checking' | 'online' | 'offline'>('idle')
  const [statusDetail, setStatusDetail] = useState('Verificando Freefall Windows...')
  const [prompt, setPrompt] = useState('')
  const [provider, setProvider] = useState('deepseek:deepseek-flash')
  const [busy, setBusy] = useState(false)
  const [output, setOutput] = useState<string>('')

  const checkFreefall = async (): Promise<void> => {
    setStatus('checking')
    try {
      const res = await fetch(`${BRIDGE_URL}/health`, { signal: AbortSignal.timeout(2000) })
      if (res.ok) {
        const data = (await res.json()) as {
          metrics?: { width?: number; height?: number }
          activeWindow?: string
        }
        setStatus('online')
        setStatusDetail(
          `Conectado (${data.metrics?.width ?? 1920}x${data.metrics?.height ?? 1080})${
            data.activeWindow ? ` · Ventana: ${data.activeWindow}` : ''
          }`
        )
        return
      }
    } catch {
      // Offline
    }
    setStatus('offline')
    setStatusDetail(
      'Puente apagado. Reinicia con INICIAR_JP_AI_HARNESS.bat o abre INICIAR_FREEFALL_WINDOWS.bat.'
    )
  }

  const takeScreenshot = async (): Promise<void> => {
    setBusy(true)
    setOutput('Capturando pantalla de Windows...')
    try {
      const res = await fetch(`${BRIDGE_URL}/screenshot`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({})
      })
      const data = (await res.json()) as { ok?: boolean; path?: string; bytes?: number; error?: string }
      if (data.ok) {
        setStatus('online')
        setOutput(`📸 Captura guardada (${Math.round((data.bytes ?? 0) / 1024)} KB):\n${data.path}`)
      } else {
        setOutput(`Error al capturar: ${data.error ?? 'desconocido'}`)
      }
    } catch {
      setStatus('offline')
      setOutput('No se pudo conectar a Freefall Windows (127.0.0.1:4849).')
    } finally {
      setBusy(false)
    }
  }

  const runTask = async (): Promise<void> => {
    const clean = prompt.trim()
    if (!clean) return
    setBusy(true)
    setOutput(`Ejecutando Freefall Windows: "${clean}"...`)
    try {
      const res = await fetch(`${BRIDGE_URL}/run-task`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ prompt: clean, provider })
      })
      const data = (await res.json()) as {
        ok?: boolean
        stdout?: string
        stderr?: string
        error?: string
      }
      if (data.ok) {
        setOutput(data.stdout?.trim() || '✅ Tarea ejecutada correctamente en Windows.')
      } else {
        setOutput(
          `⚠️ ${data.error || data.stderr?.trim() || data.stdout?.trim() || 'Error al ejecutar Freefall.'}`
        )
      }
    } catch {
      setStatus('offline')
      setOutput('No se pudo conectar a Freefall Windows (127.0.0.1:4849).')
    } finally {
      setBusy(false)
    }
  }

  return (
    <Popover
      open={open}
      onOpenChange={(next) => {
        setOpen(next)
        if (next) {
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
      <PopoverContent side="top" align="end" tone="menu" className="z-[9999] w-96 p-3 text-xs">
        <div className="flex flex-col gap-2.5">
          <div className="flex items-center justify-between">
            <span className="font-bold text-white">🖥️ Freefall Windows (Computer Use)</span>
            <span
              className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                status === 'online'
                  ? 'bg-emerald-500/20 text-emerald-300'
                  : status === 'checking'
                    ? 'bg-sky-500/20 text-sky-300'
                    : 'bg-red-500/20 text-red-300'
              }`}
            >
              {status === 'online' ? 'ONLINE' : status === 'checking' ? 'VERIFICANDO...' : 'OFFLINE'}
            </span>
          </div>
          <p className="text-[11px] text-slate-400">{statusDetail}</p>

          <select
            value={provider}
            onChange={(e) => setProvider(e.target.value)}
            className="rounded-md border border-white/10 bg-[#090d16] px-2 py-1 text-[11px] text-slate-200 outline-none focus:border-emerald-400"
          >
            <option value="deepseek:deepseek-flash">DeepSeek Flash (Tu API Key de DeepSeek)</option>
            <option value="openrouter:google/gemini-2.5-flash-lite">Gemini 2.5 Flash Lite (OpenRouter)</option>
            <option value="openrouter:openai/gpt-4o-mini">GPT-4o Mini (OpenRouter)</option>
            <option value="openrouter:nvidia/nemotron-3.5-super-vl:free">Nemotron 3.5 VL (Gratis)</option>
            <option value="openrouter:anthropic/claude-sonnet-4.5">Claude Sonnet 4.5 (OpenRouter)</option>
          </select>

          <div className="flex gap-1.5">
            <input
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && !busy) void runTask()
              }}
              placeholder="Ej: abre el navegador y busca..."
              className="flex-1 rounded-md border border-white/10 bg-[#090d16] px-2.5 py-1.5 text-xs text-white outline-none focus:border-emerald-400"
            />
            <Button
              type="button"
              size="xs"
              disabled={busy || !prompt.trim()}
              onClick={() => void runTask()}
              className="gap-1 bg-emerald-500 text-black hover:bg-emerald-400"
            >
              {busy ? <Loader2 className="size-3 animate-spin" /> : <Play className="size-3" />}
              Ejecutar
            </Button>
          </div>

          <div className="flex gap-1.5">
            <Button
              type="button"
              size="xs"
              variant="outline"
              disabled={busy}
              onClick={() => void takeScreenshot()}
              className="flex-1 gap-1"
            >
              <Camera className="size-3" /> Capturar Pantalla
            </Button>
            <Button
              type="button"
              size="xs"
              variant="outline"
              disabled={busy}
              onClick={() => void checkFreefall()}
            >
              Reconectar
            </Button>
          </div>

          {output ? (
            <pre className="max-h-36 overflow-auto whitespace-pre-wrap rounded-md border border-white/10 bg-[#090d16] p-2 font-mono text-[10px] text-slate-200">
              {output}
            </pre>
          ) : null}
        </div>
      </PopoverContent>
    </Popover>
  )
}
