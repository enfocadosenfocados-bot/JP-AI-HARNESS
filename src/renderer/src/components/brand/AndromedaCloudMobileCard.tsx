import React, { useCallback, useEffect, useState } from 'react'
import QRCode from 'qrcode'
import { ChevronDown, ChevronUp, Cloud, Copy, Laptop, QrCode, RefreshCw, Smartphone, Zap } from 'lucide-react'
import {
  bridgeFetch,
  connectCloudByLicense,
  getBridgeConfig,
  setBridgeConnection,
  type BridgeConnectionConfig
} from '@/lib/andromeda-bridge'

export function AndromedaCloudMobileCard(): React.JSX.Element {
  const [cfg, setCfg] = useState<BridgeConnectionConfig>(() => getBridgeConfig())
  const [licenseKey, setLicenseKey] = useState('')
  const [busy, setBusy] = useState(false)
  const [statusMsg, setStatusMsg] = useState('')
  const [statusTone, setStatusTone] = useState<'ok' | 'err' | 'info'>('info')
  const [pairUrl, setPairUrl] = useState('')
  const [qrDataUrl, setQrDataUrl] = useState('')
  const [copied, setCopied] = useState(false)

  // Direct Cloud URL + Token connect
  const [directOpen, setDirectOpen] = useState(false)
  const [directUrl, setDirectUrl] = useState(
    () => (cfg.mode === 'cloud' && cfg.url ? cfg.url : 'https://app.andromeda-os.com')
  )
  const [directToken, setDirectToken] = useState(() => (cfg.mode === 'cloud' ? cfg.token || '' : ''))
  const [directBusy, setDirectBusy] = useState(false)

  const refreshPair = useCallback(async () => {
    try {
      const r = await bridgeFetch('/mobile/pair')
      const d = (await r.json()) as { ok?: boolean; mobileUrl?: string }
      if (d.ok && d.mobileUrl) {
        setPairUrl(d.mobileUrl)
      }
    } catch {
      // bridge offline
    }
  }, [])

  useEffect(() => {
    const onChanged = (): void => {
      const next = getBridgeConfig()
      setCfg(next)
      void refreshPair()
    }
    window.addEventListener('andromeda:bridge-changed', onChanged)
    void refreshPair()
    return () => window.removeEventListener('andromeda:bridge-changed', onChanged)
  }, [refreshPair])

  const handleConnectCloud = async (): Promise<void> => {
    if (!licenseKey.trim() || busy) return
    setBusy(true)
    setStatusTone('info')
    setStatusMsg('Conectando con tu instancia Cloud 24/7...')
    try {
      const res = await connectCloudByLicense(licenseKey)
      if (res.ok) {
        setCfg(getBridgeConfig())
        setStatusTone('ok')
        setStatusMsg(`Conectado a Cloud 24/7 (${res.slug || 'tenant'}) — ${res.url}`)
        if (res.mobileUrl) setPairUrl(res.mobileUrl)
      } else {
        setStatusTone('err')
        setStatusMsg(`Error: ${res.error || 'No se pudo conectar'}`)
      }
    } catch (err) {
      setStatusTone('err')
      setStatusMsg(`Error de red: ${String(err)}`)
    } finally {
      setBusy(false)
    }
  }

  const handleConnectDirect = async (): Promise<void> => {
    const cleanUrl = directUrl.trim().replace(/\/+$/, '')
    if (!cleanUrl || directBusy) return
    setDirectBusy(true)
    setStatusTone('info')
    setStatusMsg(`Probando conexión con ${cleanUrl}...`)
    try {
      const headers: Record<string, string> = {}
      const tok = directToken.trim()
      if (tok) {
        headers['X-Andromeda-Token'] = tok
        headers['Authorization'] = `Bearer ${tok}`
      }
      const t0 = performance.now()
      const r = await fetch(`${cleanUrl}/health`, { method: 'GET', headers })
      const ms = Math.round(performance.now() - t0)
      if (!r.ok) {
        setStatusTone('err')
        setStatusMsg(`El servidor respondió HTTP ${r.status} (${ms} ms). Verifica la URL o token.`)
        return
      }
      const d = (await r.json()) as { ok?: boolean }
      if (!d?.ok) {
        setStatusTone('err')
        setStatusMsg(`Respuesta inesperada desde ${cleanUrl} (${ms} ms).`)
        return
      }
      // Verify token against protected /activity/live if token provided
      if (tok) {
        const authCheck = await fetch(`${cleanUrl}/activity/live`, { method: 'GET', headers })
        if (authCheck.status === 401) {
          setStatusTone('err')
          setStatusMsg(`Token inválido (HTTP 401). Verifica tu ANDROMEDA_ACCESS_TOKEN.`)
          return
        }
      }
      setBridgeConnection({
        mode: 'cloud',
        url: cleanUrl,
        token: tok,
        slug: 'cloud-24-7',
        mobileUrl: `${cleanUrl}/mobile${tok ? `?token=${encodeURIComponent(tok)}` : ''}`
      })
      setCfg(getBridgeConfig())
      setStatusTone('ok')
      setStatusMsg(`Conectado en ${ms} ms · Cloud 24/7 activo (${cleanUrl})`)
      window.dispatchEvent(new Event('andromeda:activity-refresh'))
    } catch (err) {
      setStatusTone('err')
      setStatusMsg(`Error de red conectando a ${cleanUrl}: ${err instanceof Error ? err.message : String(err)}`)
    } finally {
      setDirectBusy(false)
    }
  }

  const handleSwitchLocal = (): void => {
    setBridgeConnection({ mode: 'local' })
    setCfg(getBridgeConfig())
    setStatusTone('info')
    setStatusMsg('Modo Local restaurado (127.0.0.1:4849).')
    window.dispatchEvent(new Event('andromeda:activity-refresh'))
  }

  const handleCopyMobile = async (): Promise<void> => {
    const target = pairUrl || cfg.mobileUrl
    if (!target) return
    try {
      await navigator.clipboard.writeText(target)
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    } catch {
      // ignore clipboard restrictions
    }
  }

  const activeMobileUrl = pairUrl || cfg.mobileUrl

  useEffect(() => {
    let cancelled = false
    if (!activeMobileUrl) {
      setQrDataUrl('')
      return
    }
    QRCode.toDataURL(activeMobileUrl, { width: 160, margin: 1, color: { dark: '#020617', light: '#ffffff' } })
      .then((uri) => {
        if (!cancelled) setQrDataUrl(uri)
      })
      .catch(() => {
        if (!cancelled) setQrDataUrl('')
      })
    return () => {
      cancelled = true
    }
  }, [activeMobileUrl])

  return (
    <div className="grid grid-cols-1 gap-3 rounded-xl border border-cyan-500/30 bg-[#090f1d] p-3 md:grid-cols-2">
      {/* Cloud 1-Click + Direct Server */}
      <div className="space-y-2">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-1.5 text-xs font-bold text-cyan-200">
            <Cloud className="size-4 text-cyan-400" />
            <span>Modo Cloud 24/7 (1-Clic, sin VPS ni SSH)</span>
          </div>
          <span
            className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
              cfg.mode === 'cloud'
                ? 'border border-emerald-400/50 bg-emerald-500/20 text-emerald-300'
                : 'border border-slate-500/40 bg-slate-700/40 text-slate-200'
            }`}
          >
            {cfg.mode === 'cloud' ? `CLOUD 24/7 · ${cfg.slug || 'ONLINE'}` : 'LOCAL · 127.0.0.1:4849'}
          </span>
        </div>
        <p className="text-[11px] text-slate-400">
          Pega tu clave <code className="text-cyan-300">ANDR-CLOUD-...</code> o{' '}
          <code className="text-cyan-300">ANDR-AGENCY-...</code> para correr todo el harness 24/7 en la nube aunque
          apagues tu PC.
        </p>
        <div className="flex items-center gap-1.5 rounded-md border border-emerald-500/25 bg-emerald-950/25 px-2 py-1 text-[10.5px] text-emerald-200">
          <Zap className="size-3.5 shrink-0 text-emerald-400" />
          <span>
            Tu app de escritorio corre a <strong>60 FPS con la GPU de tu PC</strong> mientras tus bots y tareas trabajan
            24/7 en la nube — sin abrir VPS ni noVNC.
          </span>
        </div>
        <div className="flex gap-1.5">
          <input
            value={licenseKey}
            onChange={(e) => setLicenseKey(e.target.value)}
            placeholder="ANDR-CLOUD-XXXX-XXXX..."
            className="min-w-0 flex-1 rounded border border-white/15 bg-[#0f131c] px-2.5 py-1.5 text-xs text-white"
          />
          <button
            type="button"
            disabled={busy || !licenseKey.trim()}
            onClick={() => void handleConnectCloud()}
            className="shrink-0 rounded bg-gradient-to-r from-cyan-500 to-emerald-500 px-3 py-1.5 text-[11px] font-bold text-slate-950 disabled:opacity-50"
          >
            {busy ? 'Conectando...' : 'Conectar Cloud'}
          </button>
        </div>

        {/* Expandable Direct Server Connect */}
        <div className="rounded-lg border border-white/10 bg-[#0c1322]">
          <button
            type="button"
            onClick={() => setDirectOpen((v) => !v)}
            className="flex w-full items-center justify-between px-2.5 py-1.5 text-[11px] font-semibold text-slate-200 transition hover:bg-white/5"
          >
            <span>Conexión Directa a tu Servidor Cloud (URL + Token)</span>
            {directOpen ? <ChevronUp className="size-3.5" /> : <ChevronDown className="size-3.5" />}
          </button>
          {directOpen ? (
            <div className="space-y-1.5 border-t border-white/10 p-2.5">
              <input
                value={directUrl}
                onChange={(e) => setDirectUrl(e.target.value)}
                placeholder="https://app.andromeda-os.com"
                className="w-full rounded border border-white/15 bg-[#0f131c] px-2.5 py-1.5 font-mono text-[11px] text-white"
              />
              <input
                type="password"
                value={directToken}
                onChange={(e) => setDirectToken(e.target.value)}
                placeholder="Token de acceso (ANDROMEDA_ACCESS_TOKEN)"
                className="w-full rounded border border-white/15 bg-[#0f131c] px-2.5 py-1.5 font-mono text-[11px] text-white"
              />
              <button
                type="button"
                disabled={directBusy || !directUrl.trim()}
                onClick={() => void handleConnectDirect()}
                className="w-full rounded border border-emerald-400/50 bg-emerald-500/20 px-3 py-1.5 text-[11px] font-bold text-emerald-100 transition hover:bg-emerald-500/30 disabled:opacity-50"
              >
                {directBusy ? 'Probando latencia...' : 'Probar y Conectar Cloud 24/7'}
              </button>
            </div>
          ) : null}
        </div>

        <div className="flex items-center gap-2">
          {cfg.mode === 'cloud' ? (
            <button
              type="button"
              onClick={handleSwitchLocal}
              className="flex items-center gap-1 rounded border border-white/15 bg-white/5 px-2.5 py-1 text-[11px] text-slate-200 hover:bg-white/10"
            >
              <Laptop className="size-3.5" /> Volver a Local
            </button>
          ) : null}
          <span className="truncate font-mono text-[10px] text-slate-400">{cfg.url}</span>
        </div>
        {statusMsg ? (
          <div
            className={`text-[11px] ${
              statusTone === 'err' ? 'text-rose-300' : statusTone === 'ok' ? 'text-emerald-300' : 'text-cyan-200'
            }`}
          >
            {statusMsg}
          </div>
        ) : null}
      </div>

      {/* Mobile PWA Pairing */}
      <div className="space-y-2 border-t border-white/10 pt-2 md:border-l md:border-t-0 md:pl-3 md:pt-0">
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-1.5 text-xs font-bold text-emerald-200">
            <Smartphone className="size-4 text-emerald-400" />
            <span>App Móvil PWA (iOS & Android)</span>
          </div>
          <button
            type="button"
            onClick={() => void refreshPair()}
            className="rounded border border-white/15 bg-white/5 p-1 text-slate-300 hover:bg-white/10"
            title="Actualizar enlace móvil"
          >
            <RefreshCw className="size-3" />
          </button>
        </div>
        <p className="text-[11px] text-slate-400">
          Escanea el QR o abre el enlace en tu celular y pulsa <strong>Agregar a pantalla de inicio</strong> para
          controlar voz, Guía Maestro, Super Empresas, Research y Cyber Lab.
        </p>
        <div className="flex items-center gap-3">
          {qrDataUrl ? (
            <img
              src={qrDataUrl}
              alt="QR App Móvil ANDROMEDA OS"
              className="size-20 shrink-0 rounded-lg border border-cyan-400/40 bg-white p-1"
            />
          ) : (
            <div className="flex size-20 shrink-0 items-center justify-center rounded-lg border border-white/10 bg-black/30 text-slate-500">
              <QrCode className="size-7" />
            </div>
          )}
          <div className="min-w-0 flex-1 space-y-1.5">
            <div className="truncate rounded border border-white/10 bg-black/40 px-2 py-1 font-mono text-[10px] text-cyan-200">
              {activeMobileUrl || 'Inicia el bridge o conecta Cloud para generar QR'}
            </div>
            <button
              type="button"
              disabled={!activeMobileUrl}
              onClick={() => void handleCopyMobile()}
              className="flex items-center gap-1 rounded border border-emerald-400/40 bg-emerald-500/15 px-2.5 py-1 text-[11px] font-semibold text-emerald-200 hover:bg-emerald-500/25 disabled:opacity-50"
            >
              <Copy className="size-3.5" /> {copied ? 'Enlace copiado' : 'Copiar enlace móvil'}
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
