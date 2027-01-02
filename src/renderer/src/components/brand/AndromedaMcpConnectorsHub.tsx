import React, { useCallback, useEffect, useState } from 'react'
import {
  Check,
  Copy,
  Globe,
  KeyRound,
  Loader2,
  Play,
  Plug,
  Plus,
  RefreshCw,
  Server,
  Trash2,
  Upload
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { bridgeFetch } from '@/lib/andromeda-bridge'

type ConnectorItem = {
  slug: string
  name: string
  kind: 'mcp-stdio' | 'mcp-http' | 'rest-api'
  description: string
  config: Record<string, unknown>
  tools: Array<{ name: string; description?: string }>
  toolsCount: number
  lastStatus: string
  lastError: string
  mentionTag: string
}

type ApiKeyItem = {
  keyId: string
  label: string
  keyPrefix: string
  revoked: boolean
  createdAt: string
  lastUsedAt: string
}

type McpConfigInfo = {
  mcpUrl?: string
  openApiUrl?: string
  openAiBaseUrl?: string
  claudeDesktopConfig?: string
  cursorMcpJson?: string
  pythonOpenAiSnippet?: string
  curlMcpSnippet?: string
  toolsCount?: number
}

export function AndromedaMcpConnectorsHub(): React.JSX.Element {
  const [subTab, setSubTab] = useState<'mcp' | 'api' | 'expose'>('mcp')
  const [connectors, setConnectors] = useState<ConnectorItem[]>([])
  const [apiKeys, setApiKeys] = useState<ApiKeyItem[]>([])
  const [configInfo, setConfigInfo] = useState<McpConfigInfo | null>(null)
  const [logs, setLogs] = useState<Array<{ id: number; slug: string; tool_name: string; ok: number; latency_ms: number; summary: string }>>([])
  const [loading, setLoading] = useState(true)
  const [msg, setMsg] = useState('')
  const [busySlug, setBusySlug] = useState<string | null>(null)
  const [copiedKey, setCopiedKey] = useState<string | null>(null)

  // Add MCP form
  const [mcpName, setMcpName] = useState('')
  const [mcpKind, setMcpKind] = useState<'mcp-http' | 'mcp-stdio'>('mcp-http')
  const [mcpUrl, setMcpUrl] = useState('')
  const [mcpCmd, setMcpCmd] = useState('')
  const [mcpArgs, setMcpArgs] = useState('')
  const [claudeJson, setClaudeJson] = useState('')

  // Add REST API form
  const [apiName, setApiName] = useState('')
  const [apiBaseUrl, setApiBaseUrl] = useState('')
  const [apiAuthType, setApiAuthType] = useState<'none' | 'bearer' | 'api-key'>('none')
  const [apiToken, setApiToken] = useState('')
  const [apiEpName, setApiEpName] = useState('get_status')
  const [apiEpMethod, setApiEpMethod] = useState('GET')
  const [apiEpPath, setApiEpPath] = useState('/status')

  // Interactive tool runner
  const [runSlug, setRunSlug] = useState('')
  const [runTool, setRunTool] = useState('')
  const [runArgs, setRunArgs] = useState('{}')
  const [runResult, setRunResult] = useState('')

  // API key creation
  const [newKeyLabel, setNewKeyLabel] = useState('Mi Proyecto Externo')
  const [freshSecret, setFreshSecret] = useState('')

  const loadAll = useCallback(async () => {
    setLoading(true)
    try {
      const [cRes, kRes, cfgRes, lRes] = await Promise.all([
        bridgeFetch(`/connectors`).then((r) => r.json()) as Promise<{ connectors?: ConnectorItem[] }>,
        bridgeFetch(`/api-keys`).then((r) => r.json()) as Promise<{ keys?: ApiKeyItem[] }>,
        bridgeFetch(`/mcp/config`).then((r) => r.json()) as Promise<McpConfigInfo>,
        bridgeFetch(`/connectors/logs`).then((r) => r.json()) as Promise<{ logs?: typeof logs }>
      ])
      setConnectors(cRes.connectors || [])
      setApiKeys(kRes.keys || [])
      setConfigInfo(cfgRes)
      setLogs(lRes.logs || [])
    } catch {
      setMsg('⚠️ Puente local (127.0.0.1:4849) no disponible.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void loadAll()
  }, [loadAll])

  const copyText = (id: string, text: string): void => {
    void navigator.clipboard.writeText(text)
    setCopiedKey(id)
    window.setTimeout(() => setCopiedKey(null), 1800)
  }

  const handleAddMcp = async (): Promise<void> => {
    if (!mcpName.trim()) return
    try {
      const payload =
        mcpKind === 'mcp-http'
          ? { name: mcpName, kind: 'mcp-http', url: mcpUrl }
          : {
              name: mcpName,
              kind: 'mcp-stdio',
              command: mcpCmd,
              args: mcpArgs.split(/\s+/).filter(Boolean)
            }
      const resp = await bridgeFetch(`/connectors/register`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      })
      const r = (await resp.json().catch(() => ({}))) as { ok?: boolean; error?: string }
      setMsg(resp.ok && r.ok ? `OK: Servidor MCP "${mcpName}" registrado.` : `Error: ${r.error || `HTTP ${resp.status}`}`)
      if (resp.ok && r.ok) {
        setMcpName('')
        setMcpUrl('')
        setMcpCmd('')
        setMcpArgs('')
        await loadAll()
      }
    } catch (err) {
      setMsg(`Error: ${err instanceof Error ? err.message : String(err)}`)
    }
  }

  const handleImportClaude = async (): Promise<void> => {
    if (!claudeJson.trim()) return
    try {
      const resp = await bridgeFetch(`/connectors/import-claude`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ json: claudeJson })
      })
      const r = (await resp.json().catch(() => ({}))) as { ok?: boolean; importedCount?: number; error?: string }
      setMsg(resp.ok && r.ok ? `OK: Importados ${r.importedCount} servidor(es) MCP.` : `Error: ${r.error || `HTTP ${resp.status}`}`)
      if (resp.ok && r.ok) {
        setClaudeJson('')
        await loadAll()
      }
    } catch (err) {
      setMsg(`Error: ${err instanceof Error ? err.message : String(err)}`)
    }
  }

  const handleAddApi = async (): Promise<void> => {
    if (!apiName.trim() || !apiBaseUrl.trim()) return
    try {
      const resp = await bridgeFetch(`/connectors/register`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: apiName,
          kind: 'rest-api',
          baseUrl: apiBaseUrl,
          authType: apiAuthType,
          authToken: apiAuthType === 'bearer' ? apiToken : '',
          apiKeyValue: apiAuthType === 'api-key' ? apiToken : '',
          endpoints: [{ name: apiEpName || 'call', method: apiEpMethod, path: apiEpPath || '/' }]
        })
      })
      const r = (await resp.json().catch(() => ({}))) as { ok?: boolean; error?: string }
      setMsg(resp.ok && r.ok ? `OK: API "${apiName}" registrada.` : `Error: ${r.error || `HTTP ${resp.status}`}`)
      if (resp.ok && r.ok) {
        setApiName('')
        setApiBaseUrl('')
        setApiToken('')
        await loadAll()
      }
    } catch (err) {
      setMsg(`Error: ${err instanceof Error ? err.message : String(err)}`)
    }
  }

  const handleTest = async (slug: string): Promise<void> => {
    setBusySlug(slug)
    try {
      const r = (await (
        await bridgeFetch(`/connectors/test`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ slug })
        })
      ).json()) as { ok?: boolean; toolsCount?: number; latencyMs?: number; error?: string }
      setMsg(
        r.ok
          ? `OK: ${slug}: ONLINE · ${r.toolsCount ?? 0} tool(s) descubiertas (${r.latencyMs ?? 0} ms)`
          : `Error: ${slug}: ${r.error || 'Error de conexión'}`
      )
      await loadAll()
    } catch (err) {
      setMsg(`Error: ${slug}: ${err instanceof Error ? err.message : String(err)}`)
    } finally {
      setBusySlug(null)
    }
  }

  const handleDelete = async (slug: string): Promise<void> => {
    try {
      await bridgeFetch(`/connectors/delete`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ slug })
      })
      setMsg(`Eliminado conector ${slug}.`)
      await loadAll()
    } catch (err) {
      setMsg(`Error: ${err instanceof Error ? err.message : String(err)}`)
    }
  }

  const handleRunTool = async (): Promise<void> => {
    if (!runSlug || !runTool) return
    let parsed: Record<string, unknown> = {}
    try {
      parsed = JSON.parse(runArgs || '{}') as Record<string, unknown>
    } catch {
      setRunResult('⚠️ JSON inválido en los argumentos.')
      return
    }
    setBusySlug(`run:${runSlug}`)
    try {
      const r = await (
        await bridgeFetch(`/connectors/call`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ slug: runSlug, tool: runTool, arguments: parsed })
        })
      ).json()
      setRunResult(JSON.stringify(r, null, 2))
      await loadAll()
    } catch (err) {
      setRunResult(`Error: ${err instanceof Error ? err.message : String(err)}`)
    } finally {
      setBusySlug(null)
    }
  }

  const handleCreateKey = async (): Promise<void> => {
    try {
      const resp = await bridgeFetch(`/api-keys/create`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ label: newKeyLabel || 'External Client' })
      })
      const r = (await resp.json().catch(() => ({}))) as { ok?: boolean; apiKey?: string; error?: string }
      if (resp.ok && r.ok && r.apiKey) {
        setFreshSecret(r.apiKey)
        setMsg('OK: API Key creada. Cópiala ahora; se guarda hasheada (SHA-256).')
        await loadAll()
      } else {
        setMsg(`Error: ${r.error || `HTTP ${resp.status}`}`)
      }
    } catch (err) {
      setMsg(`Error: ${err instanceof Error ? err.message : String(err)}`)
    }
  }

  const handleRevokeKey = async (keyId: string): Promise<void> => {
    try {
      await bridgeFetch(`/api-keys/revoke`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ keyId })
      })
      setMsg(`API Key ${keyId} revocada.`)
      await loadAll()
    } catch (err) {
      setMsg(`Error: ${err instanceof Error ? err.message : String(err)}`)
    }
  }

  const mcpList = connectors.filter((c) => c.kind.startsWith('mcp'))
  const apiList = connectors.filter((c) => c.kind === 'rest-api')

  return (
    <div className="flex flex-col gap-4">
      <div className="rounded-xl border border-cyan-500/25 bg-gradient-to-br from-[#0c1424] via-[#09111f] to-[#0a1824] p-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="flex items-center gap-2 text-sm font-bold text-white">
              <Plug className="size-4 text-cyan-300" />
              Conectores MCP &amp; APIs — Estilo Claude Desktop
            </h3>
            <p className="mt-0.5 text-[11px] text-slate-300">
              Conecta ANDROMEDA OS a cualquier servidor MCP (<code>stdio</code> o <code>HTTP</code>) o API REST, e invoca sus herramientas con <code>@slug</code> o <code>/mcp slug.tool</code>. También expone tu Harness como servidor MCP y API OpenAI-compatible.
            </p>
          </div>
          <Button type="button" size="xs" variant="outline" onClick={() => void loadAll()} className="gap-1 border-white/20 text-slate-200">
            <RefreshCw className={`size-3 ${loading ? 'animate-spin' : ''}`} /> Actualizar
          </Button>
        </div>

        <div className="mt-3 flex flex-wrap gap-1.5">
          {(
            [
              ['mcp', `🔌 Servidores MCP (${mcpList.length})`, Server],
              ['api', `🌐 Conectores REST API (${apiList.length})`, Globe],
              ['expose', `🚀 Exponer ANDROMEDA (MCP & API)`, KeyRound]
            ] as const
          ).map(([id, label, Icon]) => (
            <button
              key={id}
              type="button"
              onClick={() => setSubTab(id)}
              className={`flex items-center gap-1.5 rounded-md border px-3 py-1.5 text-[11px] font-semibold transition ${
                subTab === id
                  ? 'border-cyan-400/50 bg-cyan-500/20 text-cyan-200'
                  : 'border-white/10 bg-white/5 text-slate-400 hover:text-white'
              }`}
            >
              <Icon className="size-3.5" /> {label}
            </button>
          ))}
        </div>

        {msg ? (
          <div className="mt-3 rounded-md border border-white/15 bg-black/35 px-3 py-1.5 text-[11px] text-slate-200">{msg}</div>
        ) : null}
      </div>

      {/* Sub-tab 1: MCP Servers */}
      {subTab === 'mcp' ? (
        <div className="grid grid-cols-1 gap-3 lg:grid-cols-2">
          <div className="space-y-2">
            {mcpList.map((c) => (
              <div key={c.slug} className="rounded-lg border border-white/10 bg-[#0b1220] p-3">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <div className="text-xs font-bold text-white">{c.name}</div>
                    <div className="font-mono text-[10px] text-cyan-300">
                      {c.kind} · {c.mentionTag} · {c.toolsCount} tools
                    </div>
                  </div>
                  <span
                    className={`rounded-full border px-2 py-0.5 text-[10px] font-semibold ${
                      c.lastStatus === 'online'
                        ? 'border-emerald-500/40 bg-emerald-500/15 text-emerald-300'
                        : c.lastStatus === 'error'
                          ? 'border-rose-500/40 bg-rose-500/15 text-rose-200'
                          : 'border-white/15 bg-white/5 text-slate-300'
                    }`}
                  >
                    {c.lastStatus}
                  </span>
                </div>
                {c.tools.length > 0 ? (
                  <div className="mt-2 flex flex-wrap gap-1">
                    {c.tools.slice(0, 8).map((t) => (
                      <button
                        key={t.name}
                        type="button"
                        onClick={() => {
                          setRunSlug(c.slug)
                          setRunTool(t.name)
                        }}
                        className="rounded border border-cyan-500/25 bg-cyan-500/10 px-1.5 py-0.5 font-mono text-[10px] text-cyan-200 hover:bg-cyan-500/20"
                      >
                        {t.name}
                      </button>
                    ))}
                  </div>
                ) : null}
                <div className="mt-2.5 flex gap-1.5">
                  <Button type="button" size="xs" disabled={busySlug === c.slug} onClick={() => void handleTest(c.slug)} className="gap-1 bg-cyan-400 font-semibold text-black hover:bg-cyan-300">
                    {busySlug === c.slug ? <Loader2 className="size-3 animate-spin" /> : <Play className="size-3" />}
                    Probar &amp; Descubrir Tools
                  </Button>
                  <Button type="button" size="xs" variant="outline" onClick={() => void handleDelete(c.slug)} className="gap-1 border-rose-500/35 text-rose-200">
                    <Trash2 className="size-3" /> Eliminar
                  </Button>
                </div>
              </div>
            ))}
          </div>

          <div className="space-y-3">
            <div className="rounded-lg border border-white/10 bg-[#0b1220] p-3">
              <div className="mb-2 flex items-center gap-1.5 text-xs font-bold text-white">
                <Plus className="size-3.5 text-emerald-300" /> Nuevo Servidor MCP
              </div>
              <div className="space-y-2">
                <div className="flex gap-2">
                  <input value={mcpName} onChange={(e) => setMcpName(e.target.value)} placeholder="Nombre (ej. Notion MCP)" className="flex-1 rounded border border-white/15 bg-[#0f1729] px-2.5 py-1.5 text-[11px] text-white" />
                  <select value={mcpKind} onChange={(e) => setMcpKind(e.target.value as 'mcp-http' | 'mcp-stdio')} className="rounded border border-white/15 bg-[#0f1729] px-2 py-1.5 text-[11px] text-white">
                    <option value="mcp-http">HTTP JSON-RPC</option>
                    <option value="mcp-stdio">stdio (local)</option>
                  </select>
                </div>
                {mcpKind === 'mcp-http' ? (
                  <input value={mcpUrl} onChange={(e) => setMcpUrl(e.target.value)} placeholder="http://127.0.0.1:4849/mcp" className="w-full rounded border border-white/15 bg-[#0f1729] px-2.5 py-1.5 font-mono text-[11px] text-white" />
                ) : (
                  <div className="flex gap-2">
                    <input value={mcpCmd} onChange={(e) => setMcpCmd(e.target.value)} placeholder="python3 / npx" className="w-32 rounded border border-white/15 bg-[#0f1729] px-2.5 py-1.5 font-mono text-[11px] text-white" />
                    <input value={mcpArgs} onChange={(e) => setMcpArgs(e.target.value)} placeholder="/ruta/server.py --flag" className="flex-1 rounded border border-white/15 bg-[#0f1729] px-2.5 py-1.5 font-mono text-[11px] text-white" />
                  </div>
                )}
                <Button type="button" size="xs" onClick={() => void handleAddMcp()} className="bg-emerald-400 font-bold text-black hover:bg-emerald-300">
                  Guardar Servidor MCP
                </Button>
              </div>
            </div>

            <div className="rounded-lg border border-white/10 bg-[#0b1220] p-3">
              <div className="mb-1.5 flex items-center gap-1.5 text-xs font-bold text-white">
                <Upload className="size-3.5 text-cyan-300" /> Importar JSON estilo Claude Desktop (<code>mcpServers</code>)
              </div>
              <textarea
                rows={4}
                value={claudeJson}
                onChange={(e) => setClaudeJson(e.target.value)}
                placeholder='{"mcpServers":{"mi-mcp":{"url":"http://127.0.0.1:4849/mcp"}}}'
                className="w-full rounded border border-white/15 bg-[#0f1729] p-2 font-mono text-[10px] text-slate-200"
              />
              <Button type="button" size="xs" onClick={() => void handleImportClaude()} className="mt-2 bg-cyan-400 font-semibold text-black hover:bg-cyan-300">
                Importar Configuración Claude
              </Button>
            </div>
          </div>
        </div>
      ) : null}

      {/* Sub-tab 2: REST API Connectors */}
      {subTab === 'api' ? (
        <div className="grid grid-cols-1 gap-3 lg:grid-cols-2">
          <div className="space-y-2">
            {apiList.map((c) => (
              <div key={c.slug} className="rounded-lg border border-white/10 bg-[#0b1220] p-3">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <div className="text-xs font-bold text-white">{c.name}</div>
                    <div className="font-mono text-[10px] text-emerald-300">{String(c.config.baseUrl || '')}</div>
                  </div>
                  <span className="rounded-full border border-white/15 bg-white/5 px-2 py-0.5 text-[10px] text-slate-300">{c.lastStatus}</span>
                </div>
                <div className="mt-2 flex flex-wrap gap-1">
                  {c.tools.map((t) => (
                    <button
                      key={t.name}
                      type="button"
                      onClick={() => {
                        setRunSlug(c.slug)
                        setRunTool(t.name)
                      }}
                      className="rounded border border-emerald-500/25 bg-emerald-500/10 px-1.5 py-0.5 font-mono text-[10px] text-emerald-200"
                    >
                      {t.name}
                    </button>
                  ))}
                </div>
                <div className="mt-2.5 flex gap-1.5">
                  <Button type="button" size="xs" disabled={busySlug === c.slug} onClick={() => void handleTest(c.slug)} className="gap-1 bg-emerald-400 font-semibold text-black">
                    Probar API
                  </Button>
                  <Button type="button" size="xs" variant="outline" onClick={() => void handleDelete(c.slug)} className="gap-1 border-rose-500/35 text-rose-200">
                    Eliminar
                  </Button>
                </div>
              </div>
            ))}
          </div>

          <div className="rounded-lg border border-white/10 bg-[#0b1220] p-3">
            <div className="mb-2 text-xs font-bold text-white">Nuevo Conector REST API</div>
            <div className="space-y-2">
              <input value={apiName} onChange={(e) => setApiName(e.target.value)} placeholder="Nombre (ej. Stripe CRM)" className="w-full rounded border border-white/15 bg-[#0f1729] px-2.5 py-1.5 text-[11px] text-white" />
              <input value={apiBaseUrl} onChange={(e) => setApiBaseUrl(e.target.value)} placeholder="https://api.ejemplo.com" className="w-full rounded border border-white/15 bg-[#0f1729] px-2.5 py-1.5 font-mono text-[11px] text-white" />
              <div className="flex gap-2">
                <select value={apiAuthType} onChange={(e) => setApiAuthType(e.target.value as 'none' | 'bearer' | 'api-key')} className="rounded border border-white/15 bg-[#0f1729] px-2 py-1.5 text-[11px] text-white">
                  <option value="none">Sin Auth</option>
                  <option value="bearer">Bearer Token</option>
                  <option value="api-key">API Key Header</option>
                </select>
                {apiAuthType !== 'none' ? (
                  <input value={apiToken} onChange={(e) => setApiToken(e.target.value)} placeholder="Token / Key" type="password" className="flex-1 rounded border border-white/15 bg-[#0f1729] px-2.5 py-1.5 text-[11px] text-white" />
                ) : null}
              </div>
              <div className="flex gap-2">
                <input value={apiEpName} onChange={(e) => setApiEpName(e.target.value)} placeholder="endpoint_name" className="w-32 rounded border border-white/15 bg-[#0f1729] px-2 py-1.5 font-mono text-[11px] text-white" />
                <select value={apiEpMethod} onChange={(e) => setApiEpMethod(e.target.value)} className="rounded border border-white/15 bg-[#0f1729] px-2 py-1.5 text-[11px] text-white">
                  <option value="GET">GET</option>
                  <option value="POST">POST</option>
                  <option value="PUT">PUT</option>
                  <option value="DELETE">DELETE</option>
                </select>
                <input value={apiEpPath} onChange={(e) => setApiEpPath(e.target.value)} placeholder="/items/{id}" className="flex-1 rounded border border-white/15 bg-[#0f1729] px-2 py-1.5 font-mono text-[11px] text-white" />
              </div>
              <Button type="button" size="xs" onClick={() => void handleAddApi()} className="bg-emerald-400 font-bold text-black hover:bg-emerald-300">
                Guardar API Connector
              </Button>
            </div>
          </div>
        </div>
      ) : null}

      {/* Sub-tab 3: Expose ANDROMEDA as MCP Server & OpenAI API */}
      {subTab === 'expose' ? (
        <div className="space-y-3">
          <div className="rounded-lg border border-amber-500/25 bg-[#0b1220] p-3">
            <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
              <div className="text-xs font-bold text-amber-200">🔑 API Keys Externas (<code>ANDR-API-...</code>, hasheadas con SHA-256)</div>
              <div className="flex gap-2">
                <input value={newKeyLabel} onChange={(e) => setNewKeyLabel(e.target.value)} placeholder="Etiqueta" className="rounded border border-white/15 bg-[#0f1729] px-2 py-1 text-[11px] text-white" />
                <Button type="button" size="xs" onClick={() => void handleCreateKey()} className="bg-amber-400 font-bold text-black hover:bg-amber-300">
                  + Crear Key
                </Button>
              </div>
            </div>
            {freshSecret ? (
              <div className="mb-2 flex items-center justify-between gap-2 rounded border border-emerald-400/40 bg-emerald-500/15 px-3 py-2 font-mono text-[11px] text-emerald-200">
                <span className="truncate">{freshSecret}</span>
                <Button type="button" size="xs" onClick={() => copyText('fresh', freshSecret)} className="gap-1 bg-emerald-400 text-black">
                  {copiedKey === 'fresh' ? <Check className="size-3" /> : <Copy className="size-3" />} Copiar
                </Button>
              </div>
            ) : null}
            <div className="space-y-1">
              {apiKeys.map((k) => (
                <div key={k.keyId} className="flex items-center justify-between rounded border border-white/10 bg-black/25 px-2.5 py-1.5 text-[11px]">
                  <span>
                    <strong className="text-white">{k.label}</strong> <code className="ml-1 text-slate-400">{k.keyPrefix}</code>
                    {k.revoked ? <span className="ml-2 rounded bg-rose-500/20 px-1.5 py-0.5 text-[10px] text-rose-200">Revocada</span> : null}
                  </span>
                  {!k.revoked ? (
                    <Button type="button" size="xs" variant="outline" onClick={() => void handleRevokeKey(k.keyId)} className="border-rose-500/30 text-rose-200">
                      Revocar
                    </Button>
                  ) : (
                    <Button
                      type="button"
                      size="xs"
                      variant="outline"
                      onClick={async () => {
                        try {
                          await bridgeFetch(`/api-keys/delete`, {
                            method: 'POST',
                            headers: { 'Content-Type': 'application/json' },
                            body: JSON.stringify({ keyId: k.keyId })
                          })
                          await loadAll()
                        } catch (e) {
                          setMsg(`Error eliminando key: ${String(e)}`)
                        }
                      }}
                      className="border-slate-600 text-slate-300"
                    >
                      Eliminar
                    </Button>
                  )}
                </div>
              ))}
            </div>
          </div>

          {configInfo ? (
            <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
              {[
                ['claude', 'Claude Desktop / Cursor (.mcp.json)', configInfo.claudeDesktopConfig || ''],
                ['openai', 'OpenAI SDK (Python)', configInfo.pythonOpenAiSnippet || ''],
                ['curl', 'Probar MCP HTTP vía curl', configInfo.curlMcpSnippet || '']
              ].map(([id, title, code]) => (
                <div key={id} className="rounded-lg border border-white/10 bg-[#0b1220] p-3">
                  <div className="mb-1.5 flex items-center justify-between">
                    <span className="text-xs font-bold text-cyan-200">{title}</span>
                    <Button type="button" size="xs" variant="outline" onClick={() => copyText(id, code)} className="gap-1 border-white/15 text-slate-200">
                      {copiedKey === id ? <Check className="size-3 text-emerald-300" /> : <Copy className="size-3" />}
                      {copiedKey === id ? 'Copiado' : 'Copiar'}
                    </Button>
                  </div>
                  <pre className="overflow-x-auto rounded bg-black/40 p-2 font-mono text-[10px] text-slate-200">{code}</pre>
                </div>
              ))}
              <div className="rounded-lg border border-white/10 bg-[#0b1220] p-3 text-[11px] text-slate-300">
                <div className="mb-1 font-bold text-emerald-300">Endpoints Activos ({configInfo.toolsCount ?? 13} MCP Tools)</div>
                <div className="space-y-1 font-mono text-[10px]">
                  <div>MCP HTTP: <span className="text-cyan-300">{configInfo.mcpUrl}</span></div>
                  <div>OpenAI Base: <span className="text-cyan-300">{configInfo.openAiBaseUrl}</span></div>
                  <div>OpenAPI 3.0: <span className="text-cyan-300">{configInfo.openApiUrl}</span></div>
                </div>
              </div>
            </div>
          ) : null}
        </div>
      ) : null}

      {/* Shared Interactive Tool Runner */}
      {subTab !== 'expose' ? (
        <div className="rounded-lg border border-white/10 bg-[#080d18] p-3">
          <div className="mb-2 text-xs font-bold text-white">⚡ Ejecutor Interactivo de Tools / Endpoints</div>
          <div className="flex flex-wrap gap-2">
            <input value={runSlug} onChange={(e) => setRunSlug(e.target.value)} placeholder="slug (ej. github-public-api)" className="w-44 rounded border border-white/15 bg-[#0f1729] px-2 py-1.5 font-mono text-[11px] text-white" />
            <input value={runTool} onChange={(e) => setRunTool(e.target.value)} placeholder="tool / endpoint (ej. get_repo)" className="w-44 rounded border border-white/15 bg-[#0f1729] px-2 py-1.5 font-mono text-[11px] text-white" />
            <input value={runArgs} onChange={(e) => setRunArgs(e.target.value)} placeholder='{"owner":"...","repo":"..."}' className="flex-1 rounded border border-white/15 bg-[#0f1729] px-2 py-1.5 font-mono text-[11px] text-white" />
            <Button type="button" size="xs" onClick={() => void handleRunTool()} disabled={busySlug === `run:${runSlug}`} className="bg-cyan-400 font-bold text-black hover:bg-cyan-300">
              Ejecutar
            </Button>
          </div>
          {runResult ? (
            <pre className="mt-2 max-h-48 overflow-auto rounded bg-black/45 p-2 font-mono text-[10px] text-emerald-200">{runResult}</pre>
          ) : null}
        </div>
      ) : null}

      {/* Recent Logs */}
      {logs.length > 0 ? (
        <div className="rounded-lg border border-white/10 bg-[#0b1220] p-3">
          <div className="mb-1.5 text-[11px] font-bold text-slate-300">Registro reciente de ejecuciones MCP / API ({logs.length})</div>
          <div className="max-h-28 space-y-1 overflow-y-auto font-mono text-[10px]">
            {logs.slice(0, 10).map((l) => (
              <div key={l.id} className={l.ok ? 'text-emerald-300' : 'text-rose-300'}>
                [{l.ok ? 'OK' : 'ERR'}] {l.slug}.{l.tool_name} ({l.latency_ms} ms) — {l.summary}
              </div>
            ))}
          </div>
        </div>
      ) : null}
    </div>
  )
}
