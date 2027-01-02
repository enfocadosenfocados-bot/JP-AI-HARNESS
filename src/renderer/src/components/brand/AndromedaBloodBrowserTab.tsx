import React, { useCallback, useEffect, useState } from 'react'
import { Bot, Camera, FileText, Globe, Link2, Play, Plug, RefreshCw, Square, Zap } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { bridgeFetch } from '@/lib/andromeda-bridge'

type BloodStatus = {
  ok?: boolean
  installed?: boolean
  binaryPath?: string
  version?: string
  memoryFootprint?: string
  binarySize?: string
  cdpDaemonRunning?: boolean
  cdpPort?: number
  cdpUrl?: string
  mcpRegistered?: boolean
  skillInstalled?: boolean
}

type RunResult = {
  ok?: boolean
  engine?: string
  action?: string
  url?: string
  output?: string
  error?: string
  latencyMs?: number
  sizeKb?: number
  mimeType?: string
  dataBase64?: string
  tempCleaned?: boolean
}

export function AndromedaBloodBrowserTab(): React.JSX.Element {
  const [status, setStatus] = useState<BloodStatus | null>(null)
  const [url, setUrl] = useState('https://example.com')
  const [action, setAction] = useState<'markdown' | 'html' | 'text' | 'metadata' | 'links' | 'tables' | 'extract' | 'eval' | 'screenshot' | 'pdf'>('markdown')
  const [spec, setSpec] = useState('{"title":"h1","paragraph":"p"}')
  const [script, setScript] = useState('document.title')
  const [fullPage, setFullPage] = useState(false)
  const [busy, setBusy] = useState(false)
  const [daemonBusy, setDaemonBusy] = useState(false)
  const [result, setResult] = useState<RunResult | null>(null)
  const [notice, setNotice] = useState('')
  const [proxyUrl, setProxyUrl] = useState('')
  const [proxySaved, setProxySaved] = useState('')

  const loadStatus = useCallback(async () => {
    try {
      const r = await bridgeFetch(`/blood-browser/status`)
      const d = (await r.json()) as BloodStatus
      setStatus(d)
      try {
        const pr = await bridgeFetch(`/blood-browser/proxy`)
        const pd = (await pr.json()) as { proxyUrl?: string }
        if (pd.proxyUrl) {
          setProxyUrl(pd.proxyUrl)
        }
      } catch {
        /* ignore */
      }
    } catch {
      setStatus({ ok: false, installed: false })
    }
  }, [])

  useEffect(() => {
    void loadStatus()
  }, [loadStatus])

  const runAction = async (): Promise<void> => {
    if (!url.trim()) return
    setBusy(true)
    setResult(null)
    setNotice('')
    try {
      const r = await bridgeFetch(`/blood-browser/run`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          action,
          url: url.trim(),
          spec,
          script,
          fullPage,
          mainOnly: true,
          ...(proxyUrl.trim() ? { proxyUrl: proxyUrl.trim() } : {})
        })
      })
      const d = (await r.json()) as RunResult
      setResult(d)
    } catch (err) {
      setResult({ ok: false, error: err instanceof Error ? err.message : String(err) })
    } finally {
      setBusy(false)
    }
  }

  const toggleDaemon = async (mode: 'start' | 'stop'): Promise<void> => {
    setDaemonBusy(true)
    setNotice('')
    try {
      const r = await bridgeFetch(`/blood-browser/daemon`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ action: mode, port: 9222, mode: 'cdp' })
      })
      const d = (await r.json()) as { ok?: boolean; url?: string; error?: string; message?: string }
      setNotice(
        d.ok
          ? mode === 'start'
            ? `✅ Daemon CDP/HTTP activo en ${d.url ?? 'http://127.0.0.1:9222'} (listo para Playwright/Puppeteer/Agentes)`
            : `🛑 ${d.message ?? 'Daemon detenido'}`
          : `⚠️ ${d.error ?? 'Error controlando daemon'}`
      )
      await loadStatus()
    } catch (err) {
      setNotice(`⚠️ ${err instanceof Error ? err.message : String(err)}`)
    } finally {
      setDaemonBusy(false)
    }
  }

  const registerMcp = async (): Promise<void> => {
    setNotice('')
    try {
      const r = await bridgeFetch(`/blood-browser/register-mcp`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: '{}'
      })
      const d = (await r.json()) as { ok?: boolean; command?: string; error?: string }
      setNotice(
        d.ok
          ? `✅ Blood Browser conectado al Hub MCP y skill /blood-browser instalada (${d.command ?? ''}).`
          : `⚠️ ${d.error ?? 'No se pudo registrar'}`
      )
      await loadStatus()
    } catch (err) {
      setNotice(`⚠️ ${err instanceof Error ? err.message : String(err)}`)
    }
  }

  return (
    <div className="space-y-3 text-xs text-slate-200">
      <div className="rounded-xl border border-rose-500/30 bg-gradient-to-br from-[#160b14] via-[#0b1120] to-[#090d16] p-4">
        <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Zap className="size-4 text-rose-400" />
            <span className="text-sm font-bold text-white">Blood Browser — Navegador Ultra-Ligero para Agentes</span>
            <span className="rounded-full border border-emerald-400/30 bg-emerald-500/10 px-2 py-0.5 text-[10px] font-semibold text-emerald-300">
              {status?.installed ? `v${status.version || '0.1.2'} · ~29 MB RAM` : 'Fallback HTTP'}
            </span>
          </div>
          <Button type="button" size="xs" variant="outline" onClick={() => void loadStatus()}>
            <RefreshCw className="mr-1 size-3" /> Actualizar
          </Button>
        </div>

        <p className="mb-3 text-[11px] leading-relaxed text-slate-300">
          Motor headless escrito en Rust (<strong>sin Chromium</strong>, ~26 MB en disco y <strong>34× menos RAM</strong>). Todos tus agentes (<strong>OpenCode 2, Claude Code, Codex, Antigravity</strong>), <strong>Super Empresas</strong>, <strong>Research Lab</strong> y <strong>Cyber Lab</strong> lo usan vía MCP (<code>andromeda_blood_browse</code>), skill <code>/blood-browser</code> o daemon CDP.
        </p>

        <div className="mb-3 grid grid-cols-2 gap-2 sm:grid-cols-4">
          <div className="rounded-lg border border-white/10 bg-black/30 p-2">
            <div className="text-[10px] text-slate-400">Estado Binario</div>
            <div className="font-semibold text-white">{status?.installed ? 'OK · Instalado' : 'OFF · No encontrado'}</div>
          </div>
          <div className="rounded-lg border border-white/10 bg-black/30 p-2">
            <div className="text-[10px] text-slate-400">Servidor CDP/HTTP</div>
            <div className="font-semibold text-white">
              {status?.cdpDaemonRunning ? `ON · :${status.cdpPort ?? 9222}` : 'OFF · Detenido'}
            </div>
          </div>
          <div className="rounded-lg border border-white/10 bg-black/30 p-2">
            <div className="text-[10px] text-slate-400">Conector MCP</div>
            <div className="font-semibold text-white">{status?.mcpRegistered ? 'OK · Registrado' : 'Pendiente'}</div>
          </div>
          <div className="rounded-lg border border-white/10 bg-black/30 p-2">
            <div className="text-[10px] text-slate-400">Skill Global</div>
            <div className="font-semibold text-white">{status?.skillInstalled ? 'OK · /blood-browser' : 'Pendiente'}</div>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {status?.cdpDaemonRunning ? (
            <Button type="button" size="xs" variant="outline" disabled={daemonBusy} onClick={() => void toggleDaemon('stop')}>
              <Square className="mr-1 size-3 text-rose-400" /> Detener Daemon CDP
            </Button>
          ) : (
            <Button type="button" size="xs" disabled={daemonBusy || !status?.installed} onClick={() => void toggleDaemon('start')}>
              <Play className="mr-1 size-3" /> Iniciar Daemon CDP (:9222)
            </Button>
          )}
          <Button type="button" size="xs" variant="outline" onClick={() => void registerMcp()}>
            <Plug className="mr-1 size-3 text-indigo-300" /> Registrar MCP &amp; Skill /blood-browser
          </Button>
          {status?.binaryPath ? (
            <span className="truncate rounded bg-white/5 px-2 py-1 font-mono text-[10px] text-slate-400">
              {status.binaryPath}
            </span>
          ) : null}
        </div>
        {notice ? <div className="mt-2 rounded-md border border-cyan-500/30 bg-cyan-500/10 px-2.5 py-1.5 text-[11px] text-cyan-200">{notice}</div> : null}
      </div>

      <div className="rounded-xl border border-white/10 bg-[#090d16] p-4">
        <div className="mb-2 flex items-center gap-1.5 font-semibold text-white">
          <Bot className="size-3.5 text-sky-400" /> Probar Extracción / Navegación en Vivo
        </div>
        <div className="mb-2 flex flex-wrap gap-2">
          <input
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            placeholder="https://example.com"
            className="min-w-[220px] flex-1 rounded-md border border-white/15 bg-[#0f131c] px-2.5 py-1.5 text-xs text-white"
          />
          <select
            value={action}
            onChange={(e) => setAction(e.target.value as typeof action)}
            className="rounded-md border border-white/15 bg-[#0f131c] px-2 py-1.5 text-xs text-white"
          >
            <option value="markdown">Markdown limpio (JS)</option>
            <option value="html">HTML renderizado</option>
            <option value="text">Texto plano</option>
            <option value="metadata">Metadata JSON</option>
            <option value="links">Links JSON</option>
            <option value="tables">Tablas JSON</option>
            <option value="extract">Extract JSON (--spec)</option>
            <option value="eval">Eval JS (--script)</option>
            <option value="screenshot">Screenshot PNG</option>
            <option value="pdf">Exportar PDF</option>
          </select>
          <Button type="button" size="sm" disabled={busy || !url.trim()} onClick={() => void runAction()}>
            {busy ? 'Ejecutando...' : 'Ejecutar'}
          </Button>
        </div>

        {action === 'extract' ? (
          <input
            value={spec}
            onChange={(e) => setSpec(e.target.value)}
            placeholder='{"title":"h1","paragraph":"p"}'
            className="mb-2 w-full rounded-md border border-white/15 bg-[#0f131c] px-2.5 py-1 font-mono text-[11px] text-emerald-200"
          />
        ) : null}
        {action === 'eval' ? (
          <input
            value={script}
            onChange={(e) => setScript(e.target.value)}
            placeholder="document.title"
            className="mb-2 w-full rounded-md border border-white/15 bg-[#0f131c] px-2.5 py-1 font-mono text-[11px] text-amber-200"
          />
        ) : null}
        {action === 'screenshot' ? (
          <label className="mb-2 flex items-center gap-1.5 text-[11px] text-slate-300">
            <input type="checkbox" checked={fullPage} onChange={(e) => setFullPage(e.target.checked)} className="accent-rose-400" />
            Captura de página completa (--full-page)
          </label>
        ) : null}

        {result ? (
          <div className="mt-2 rounded-lg border border-white/10 bg-black/50 p-3">
            <div className="mb-2 flex flex-wrap items-center gap-2 text-[10px] text-slate-400">
              <span>{result.ok ? 'OK' : 'ERR'}</span>
              {result.engine ? <span>Motor: <strong className="text-slate-200">{result.engine}</strong></span> : null}
              {result.latencyMs !== undefined ? <span>Latencia: <strong className="text-emerald-300">{result.latencyMs} ms</strong></span> : null}
              {result.sizeKb !== undefined ? <span>Tamaño: <strong className="text-sky-300">{result.sizeKb} KB</strong></span> : null}
              {result.tempCleaned ? <span className="text-emerald-300">Temporal eliminado</span> : null}
            </div>
            {result.error ? (
              <div className="text-rose-300">{result.error}</div>
            ) : result.action === 'screenshot' && result.dataBase64 ? (
              <img
                src={`data:image/png;base64,${result.dataBase64}`}
                alt="Blood Browser capture"
                className="max-h-80 rounded border border-white/15"
              />
            ) : result.action === 'pdf' ? (
              <div className="flex items-center gap-2 text-emerald-200">
                <FileText className="size-4" /> PDF generado ({result.sizeKb} KB) y temporal limpiado automáticamente.
              </div>
            ) : (
              <pre className="max-h-72 overflow-auto whitespace-pre-wrap break-words font-mono text-[11px] text-slate-200">
                {result.output || '(Sin salida)'}
              </pre>
            )}
          </div>
        ) : null}

        <div className="mt-3 flex flex-wrap items-center gap-2 rounded border border-white/10 bg-[#090d16] p-2">
          <input
            value={proxyUrl}
            onChange={(e) => setProxyUrl(e.target.value)}
            placeholder="BYO Proxy opcional (http:// o socks5://host:puerto — sin Cloudflare Workers)"
            className="min-w-[240px] flex-1 rounded border border-white/15 bg-[#0f131c] px-2 py-1 text-[11px] text-white"
          />
          <Button
            type="button"
            size="xs"
            variant="outline"
            onClick={() => {
              void bridgeFetch(`/blood-browser/proxy`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ proxyUrl: proxyUrl.trim() })
              })
                .then((r) => r.json())
                .then((d: { ok?: boolean; enabled?: boolean; error?: string }) => {
                  setProxySaved(d.ok ? (d.enabled ? 'Proxy guardado.' : 'Proxy eliminado.') : `Error: ${d.error || 'inválido'}`)
                })
                .catch((err) => setProxySaved(String(err)))
            }}
          >
            Guardar Proxy
          </Button>
          {proxySaved ? <span className="text-[10px] text-cyan-200">{proxySaved}</span> : null}
        </div>
        <div className="mt-3 flex flex-wrap items-center gap-3 text-[10px] text-slate-400">
          <span className="flex items-center gap-1"><Globe className="size-3" /> Playwright: <code>connectOverCDP(&apos;http://127.0.0.1:9222&apos;)</code></span>
          <span className="flex items-center gap-1"><Link2 className="size-3" /> MCP tool: <code>andromeda_blood_browse</code></span>
          <span className="flex items-center gap-1"><Camera className="size-3" /> CLI: <code>blood-browser --help</code></span>
        </div>
      </div>
    </div>
  )
}
