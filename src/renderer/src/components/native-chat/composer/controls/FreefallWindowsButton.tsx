import React, { useState } from 'react'
import { Camera, Check, Loader2, Mic, Monitor, Play, RefreshCw, Send, X } from 'lucide-react'
import { createPortal } from 'react-dom'
import { Button } from '@/components/ui/button'

const BRIDGE_URL = 'http://127.0.0.1:4849'

type FreefallTaskResponse = {
  ok?: boolean
  report?: string
  actions?: string[]
  doneSummary?: string
  activeWindow?: string
  screenshotPath?: string | null
  stdout?: string
  stderr?: string
  error?: string
}

export function FreefallWindowsButton({
  onSendToChat
}: {
  onSendToChat?: (message: string) => void
}): React.JSX.Element {
  const [open, setOpen] = useState(false)
  const [status, setStatus] = useState<'idle' | 'checking' | 'online' | 'offline'>('idle')
  const [statusDetail, setStatusDetail] = useState('Verificando Freefall Windows...')
  const [prompt, setPrompt] = useState('')
  const [provider, setProvider] = useState('deepseek:deepseek-flash')
  const [mode, setMode] = useState<'autonomous' | 'gui'>('autonomous')
  const [maxTurns, setMaxTurns] = useState(15)
  const [autoSendToChat, setAutoSendToChat] = useState(true)
  const [busy, setBusy] = useState(false)
  const [report, setReport] = useState('')
  const [rawLog, setRawLog] = useState('')
  const [screenshotTs, setScreenshotTs] = useState<number | null>(null)
  const [sentNotice, setSentNotice] = useState(false)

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
            data.activeWindow ? ` · Ventana activa: ${data.activeWindow}` : ''
          }`
        )
        return
      }
    } catch {
      // Offline
    }
    setStatus('offline')
    setStatusDetail(
      'Puente apagado. Abre INICIAR_FREEFALL_WINDOWS.bat o reinicia con INICIAR_JP_AI_HARNESS.bat.'
    )
  }

  const pushReportToChat = (taskPrompt: string, reportText: string): void => {
    if (!onSendToChat || !reportText.trim()) return
    const chatMessage =
      `🖥️ **[Freefall Windows — Resultado de Computer Use]**\n` +
      `**Instrucción ejecutada:** ${taskPrompt}\n\n` +
      `${reportText.trim()}`
    onSendToChat(chatMessage)
    setSentNotice(true)
    window.setTimeout(() => setSentNotice(false), 3000)
  }

  const takeScreenshot = async (): Promise<void> => {
    setBusy(true)
    setReport('Capturando pantalla actual de Windows...')
    try {
      const res = await fetch(`${BRIDGE_URL}/screenshot`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({})
      })
      const data = (await res.json()) as { ok?: boolean; path?: string; bytes?: number; error?: string }
      if (data.ok) {
        setStatus('online')
        setScreenshotTs(Date.now())
        setReport(`📸 Captura guardada (${Math.round((data.bytes ?? 0) / 1024)} KB): ${data.path}`)
      } else {
        setReport(`Error al capturar: ${data.error ?? 'desconocido'}`)
      }
    } catch {
      setStatus('offline')
      setReport('No se pudo conectar a Freefall Windows (127.0.0.1:4849).')
    } finally {
      setBusy(false)
    }
  }

  const runTask = async (): Promise<void> => {
    const clean = prompt.trim()
    if (!clean) return
    setBusy(true)
    setSentNotice(false)
    setReport(`Ejecutando en Windows: "${clean}"...\n(Analizando pantalla, ejecutando acciones y preparando el reporte paso a paso)`)
    setRawLog('')
    try {
      const res = await fetch(`${BRIDGE_URL}/run-task`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ prompt: clean, provider, maxTurns, mode, live: true })
      })
      const data = (await res.json()) as FreefallTaskResponse
      if (data.screenshotPath) {
        setScreenshotTs(Date.now())
      }
      setRawLog([data.stdout?.trim(), data.stderr?.trim()].filter(Boolean).join('\n\n'))
      if (data.report?.trim()) {
        setReport(data.report.trim())
        if (autoSendToChat && onSendToChat) {
          pushReportToChat(clean, data.report.trim())
        }
      } else if (data.ok) {
        const fallback = data.doneSummary || '✅ Tarea ejecutada correctamente en Windows.'
        setReport(fallback)
        if (autoSendToChat && onSendToChat) {
          pushReportToChat(clean, fallback)
        }
      } else {
        setReport(
          `⚠️ ${data.error || data.stderr?.trim() || data.stdout?.trim() || 'Error al ejecutar Freefall.'}`
        )
      }
    } catch {
      setStatus('offline')
      setReport('No se pudo conectar a Freefall Windows (127.0.0.1:4849).')
    } finally {
      setBusy(false)
    }
  }

  const modal =
    open && typeof document !== 'undefined'
      ? createPortal(
          <div
            className="fixed inset-0 z-[9999] flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm"
            onClick={(e) => {
              if (e.target === e.currentTarget && !busy) setOpen(false)
            }}
          >
            <div
              role="dialog"
              aria-label="Freefall Windows Computer Use"
              className="flex max-h-[88vh] w-[min(740px,94vw)] flex-col overflow-hidden rounded-xl border border-white/15 bg-[#0f131c] text-slate-100 shadow-2xl"
            >
              {/* Header */}
              <div className="flex items-center justify-between border-b border-white/10 px-5 py-3.5">
                <div className="flex items-center gap-2.5">
                  <Monitor className="size-4 text-emerald-400" />
                  <span className="text-sm font-bold text-white">
                    Freefall Windows — Computer Use Completo
                  </span>
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-[10px] font-bold ${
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
                <button
                  type="button"
                  onClick={() => setOpen(false)}
                  className="rounded-md p-1 text-slate-400 hover:bg-white/10 hover:text-white"
                  aria-label="Cerrar Freefall Windows"
                >
                  <X className="size-4" />
                </button>
              </div>

              {/* Body */}
              <div className="flex flex-1 flex-col gap-3.5 overflow-y-auto px-5 py-4 text-xs">
                <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-white/10 bg-[#090d16] px-3 py-2">
                  <span className="text-[11px] text-slate-300">{statusDetail}</span>
                  <Button
                    type="button"
                    size="xs"
                    variant="outline"
                    disabled={busy}
                    onClick={() => void checkFreefall()}
                    className="gap-1"
                  >
                    <RefreshCw className="size-3" /> Reconectar
                  </Button>
                </div>

                {/* Settings row */}
                <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
                  <label className="flex flex-col gap-1">
                    <span className="text-[11px] font-medium text-slate-400">Modo de ejecución</span>
                    <select
                      value={mode}
                      onChange={(e) => setMode(e.target.value as 'autonomous' | 'gui')}
                      className="rounded-md border border-white/10 bg-[#090d16] px-2.5 py-1.5 text-xs text-slate-100 outline-none focus:border-emerald-400"
                    >
                      <option value="autonomous">Autónomo Completo (Tools + Descargas + GUI)</option>
                      <option value="gui">Solo Mouse / Teclado Visual</option>
                    </select>
                  </label>
                  <label className="flex flex-col gap-1">
                    <span className="text-[11px] font-medium text-slate-400">Modelo de visión</span>
                    <select
                      value={provider}
                      onChange={(e) => setProvider(e.target.value)}
                      className="rounded-md border border-white/10 bg-[#090d16] px-2.5 py-1.5 text-xs text-slate-100 outline-none focus:border-emerald-400"
                    >
                      <option value="deepseek:deepseek-flash">DeepSeek Flash (Tu API Key de DeepSeek)</option>
                      <option value="openrouter:google/gemini-2.5-flash-lite">Gemini 2.5 Flash Lite (OpenRouter)</option>
                      <option value="openrouter:openai/gpt-4o-mini">GPT-4o Mini (OpenRouter)</option>
                      <option value="openrouter:nvidia/nemotron-3.5-super-vl:free">Nemotron 3.5 VL (Gratis)</option>
                      <option value="openrouter:anthropic/claude-sonnet-4.5">Claude Sonnet 4.5 (OpenRouter)</option>
                    </select>
                  </label>
                  <label className="flex flex-col gap-1">
                    <span className="text-[11px] font-medium text-slate-400">Máximo de pasos en pantalla</span>
                    <select
                      value={maxTurns}
                      onChange={(e) => setMaxTurns(Number(e.target.value))}
                      className="rounded-md border border-white/10 bg-[#090d16] px-2.5 py-1.5 text-xs text-slate-100 outline-none focus:border-emerald-400"
                    >
                      <option value={10}>10 pasos (rápido)</option>
                      <option value={15}>15 pasos (recomendado)</option>
                      <option value={25}>25 pasos (tareas largas)</option>
                    </select>
                  </label>
                </div>

                {/* Large multi-line instruction box */}
                <div className="flex flex-col gap-1.5">
                  <span className="text-[11px] font-medium text-slate-300">
                    Instrucción completa para Freefall (Ctrl + Enter para ejecutar)
                  </span>
                  <textarea
                    rows={4}
                    value={prompt}
                    onChange={(e) => setPrompt(e.target.value)}
                    onKeyDown={(e) => {
                      if ((e.ctrlKey || e.metaKey) && e.key === 'Enter' && !busy) {
                        e.preventDefault()
                        void runTask()
                      }
                    }}
                    placeholder="Ej: Abre YouTube, busca cuál es la estrategia de trading más rentable, revisa los resultados y tráeme al chat el resumen y la explicación paso a paso."
                    className="w-full resize-y rounded-lg border border-white/15 bg-[#090d16] p-3 text-sm leading-relaxed text-white outline-none focus:border-emerald-400"
                  />
                </div>

                {/* Auto-send toggle + action buttons */}
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <label className="flex cursor-pointer items-center gap-2 text-xs text-slate-300">
                    <input
                      type="checkbox"
                      checked={autoSendToChat}
                      onChange={(e) => setAutoSendToChat(e.target.checked)}
                      className="size-3.5 accent-emerald-500"
                    />
                    Enviar resultado completo automáticamente al chat del bot
                  </label>

                  <div className="flex items-center gap-2">
                    <Button
                      type="button"
                      size="sm"
                      variant="outline"
                      disabled={busy}
                      onClick={() => void takeScreenshot()}
                      className="gap-1.5"
                    >
                      <Camera className="size-3.5" /> Capturar Pantalla
                    </Button>
                    <Button
                      type="button"
                      size="sm"
                      disabled={busy || !prompt.trim()}
                      onClick={() => void runTask()}
                      className="gap-1.5 bg-emerald-500 font-semibold text-black hover:bg-emerald-400"
                    >
                      {busy ? <Loader2 className="size-3.5 animate-spin" /> : <Play className="size-3.5" />}
                      {busy ? 'Ejecutando...' : 'Ejecutar tarea completa'}
                    </Button>
                  </div>
                </div>

                {/* Report box */}
                {report ? (
                  <div className="flex flex-col gap-2 rounded-lg border border-emerald-500/25 bg-[#090d16] p-3.5">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-semibold text-emerald-300">
                        Resultado y explicación de Freefall
                      </span>
                      {onSendToChat ? (
                        <Button
                          type="button"
                          size="xs"
                          variant="outline"
                          disabled={busy || !report.trim()}
                          onClick={() => pushReportToChat(prompt.trim() || 'Tarea de Computer Use', report)}
                          className="gap-1 border-emerald-500/40 text-emerald-300 hover:bg-emerald-500/15"
                        >
                          {sentNotice ? <Check className="size-3" /> : <Send className="size-3" />}
                          {sentNotice ? 'Enviado al chat' : 'Enviar al chat ahora'}
                        </Button>
                      ) : null}
                    </div>
                    <div className="max-h-64 overflow-y-auto whitespace-pre-wrap text-xs leading-relaxed text-slate-100">
                      {report}
                    </div>
                  </div>
                ) : null}

                {/* Screenshot preview */}
                {screenshotTs ? (
                  <div className="flex flex-col gap-1.5">
                    <span className="text-[11px] font-medium text-slate-400">Última captura de pantalla</span>
                    <img
                      src={`${BRIDGE_URL}/screenshot-latest?t=${screenshotTs}`}
                      alt="Captura final de Freefall Windows"
                      className="max-h-48 w-full rounded-lg border border-white/10 object-contain bg-black"
                    />
                  </div>
                ) : null}

                {/* Expandable raw technical log */}
                {rawLog ? (
                  <details className="rounded-lg border border-white/10 bg-[#090d16] p-2.5">
                    <summary className="cursor-pointer text-[11px] font-medium text-slate-400 hover:text-slate-200">
                      Ver log técnico de comandos ejecutados
                    </summary>
                    <pre className="mt-2 max-h-40 overflow-auto whitespace-pre-wrap font-mono text-[10px] text-slate-300">
                      {rawLog}
                    </pre>
                  </details>
                ) : null}
              </div>
            </div>
          </div>,
          document.body
        )
      : null

  return (
    <>
      <Button
        type="button"
        variant="ghost"
        size="xs"
        title="Freefall Windows — Computer Use Completo (Voz + Pantalla)"
        aria-label="Freefall Windows Computer Use"
        onClick={() => {
          setOpen(true)
          void checkFreefall()
        }}
        className="gap-1 text-emerald-400 hover:bg-emerald-500/15 hover:text-emerald-300"
      >
        <Monitor className="size-3.5" />
        <Mic className="size-3" />
        <span className="hidden text-[11px] font-medium sm:inline">Freefall</span>
      </Button>
      {modal}
    </>
  )
}
