import React, { useCallback, useEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import {
  ArrowLeftRight,
  Maximize2,
  Minimize2,
  Play,
  RotateCcw,
  Send,
  Sparkles,
  Wrench,
  Circle,
  X
} from 'lucide-react'
import { useAndromedaI18n } from '@/i18n/andromeda-i18n'
import { bridgeFetch } from '@/lib/andromeda-bridge'
import { AndromedaSlashBar } from '@/components/brand/AndromedaSlashBar'
import { AndromedaTeachTaskPanel } from '@/components/brand/AndromedaTeachTaskPanel'
const TOOL_PRESETS: Record<string, string> = {
  app_factory: '{"action":"radar","regions":["US","CN","JP"],"limit":6}',
  marketplace_store: '{"action":"discover"}',
  mobile_device_agent: '{"action":"status"}',
  outcome_engine: '{"action":"list"}',
  super_company: '{"goal":"Agencia B2B de automatización WhatsApp para clínicas"}',
  research_lab_start: '{"topic":"solid-state sodium-ion batteries"}',
  cyber_search_repos: '{"query":"OWASP"}',
  security_audit: '{"target":"."}',
  openmodel_manage: '{"action":"status"}',
  token_saver_status: '{}',
  mcp_connectors: '{"action":"list"}',
  cron_schedule: '{"action":"list"}',
  council_debate: '{"preset":"monetizacion","question":"Mejor pricing para SaaS B2B"}',
  vault_secrets: '{"action":"list"}',
  finance_summary: '{}',
  massive_swarm_scale: '{"goal":"Diseñar API billing SaaS","crews":2,"helpers":2}',
  episodic_memory_export: '{"action":"list"}',
  git_worktrees_create: '{"action":"list"}'
}

const SIDE_STORAGE_KEY = 'andromeda.mascot.side'

type GuideMessage = {
  id: string
  role: 'user' | 'assistant'
  text: string
}

type PlanStep = {
  id: string
  title: string
  tool: string
  reason?: string
  status?: string
  resultSummary?: string
}

type ToolMeta = { tool: string; category: string; desc: string }

function renderFormattedText(text: string): React.ReactNode {
  const parts = text.split(/(\*\*[^*]+\*\*)/g)
  return parts.map((part, idx) => {
    if (part.startsWith('**') && part.endsWith('**') && part.length > 4) {
      return (
        <strong key={idx} className="font-semibold text-white">
          {part.slice(2, -2)}
        </strong>
      )
    }
    return part
  })
}

function AndromedaMascotSvg({ size = 52 }: { size?: number }): React.JSX.Element {
  return (
    <svg width={size} height={size} viewBox="0 0 72 72" fill="none" aria-hidden="true">
      <defs>
        <radialGradient id="andrHead" cx="35%" cy="28%" r="72%">
          <stop offset="0%" stopColor="#a5f3fc" />
          <stop offset="45%" stopColor="#6366f1" />
          <stop offset="100%" stopColor="#0f172a" />
        </radialGradient>
        <linearGradient id="andrBody" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="#38bdf8" />
          <stop offset="55%" stopColor="#4f46e5" />
          <stop offset="100%" stopColor="#1e1b4b" />
        </linearGradient>
        <linearGradient id="andrRing" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="#34d399" />
          <stop offset="50%" stopColor="#38bdf8" />
          <stop offset="100%" stopColor="#c084fc" />
        </linearGradient>
      </defs>
      {/* Back orbit ring */}
      <path
        d="M8 42 C12 29, 60 22, 64 31"
        stroke="url(#andrRing)"
        strokeWidth="2.4"
        strokeLinecap="round"
        opacity="0.65"
      />
      {/* Antenna star */}
      <line x1="36" y1="14" x2="36" y2="7" stroke="#67e8f9" strokeWidth="2.2" strokeLinecap="round" />
      <circle cx="36" cy="5.5" r="3" fill="#34d399" />
      <circle cx="35" cy="4.5" r="1" fill="#ecfeff" />
      {/* Cute floating arms */}
      <ellipse cx="18" cy="49" rx="4.2" ry="6.2" transform="rotate(24 18 49)" fill="url(#andrBody)" stroke="#67e8f9" strokeWidth="1" />
      <ellipse cx="54" cy="49" rx="4.2" ry="6.2" transform="rotate(-24 54 49)" fill="url(#andrBody)" stroke="#67e8f9" strokeWidth="1" />
      {/* Soft hover thruster glow */}
      <ellipse cx="36" cy="64" rx="10" ry="3.2" fill="#22d3ee" opacity="0.45" />
      {/* Compact rounded robot torso */}
      <path
        d="M24 41 C24 38, 48 38, 48 41 L46 57 C45.5 60.5, 26.5 60.5, 26 57 Z"
        fill="url(#andrBody)"
        stroke="#67e8f9"
        strokeWidth="1.2"
      />
      {/* Glowing chest core star */}
      <circle cx="36" cy="49.5" r="4.6" fill="#060b16" stroke="#38bdf8" strokeWidth="1.1" />
      <path
        d="M36 46.2 L37 48.6 L39.5 49.5 L37 50.4 L36 52.8 L35 50.4 L32.5 49.5 L35 48.6 Z"
        fill="#34d399"
      />
      {/* Companion head */}
      <rect
        x="17"
        y="14"
        width="38"
        height="28"
        rx="14"
        fill="url(#andrHead)"
        stroke="#a5f3fc"
        strokeWidth="1.5"
        strokeOpacity="0.85"
      />
      {/* Glossy head highlight */}
      <ellipse cx="29" cy="19.5" rx="8.5" ry="2.8" transform="rotate(-10 29 19.5)" fill="#ffffff" opacity="0.28" />
      {/* Side ear pods */}
      <rect x="13.5" y="24" width="4" height="9" rx="2" fill="#38bdf8" />
      <rect x="54.5" y="24" width="4" height="9" rx="2" fill="#34d399" />
      {/* Friendly dark visor */}
      <rect
        x="21.5"
        y="22"
        width="29"
        height="14.5"
        rx="7.2"
        fill="#050a14"
        stroke="#38bdf8"
        strokeWidth="1.1"
        strokeOpacity="0.7"
      />
      {/* Expressive glowing eyes */}
      <circle cx="30" cy="29" r="3.4" fill="#67e8f9" />
      <circle cx="42" cy="29" r="3.4" fill="#34d399" />
      <circle cx="31.1" cy="27.8" r="1.2" fill="#ffffff" />
      <circle cx="43.1" cy="27.8" r="1.2" fill="#ffffff" />
      {/* Cute cheek blushes */}
      <ellipse cx="25.5" cy="32.2" rx="2" ry="1" fill="#f472b6" opacity="0.55" />
      <ellipse cx="46.5" cy="32.2" rx="2" ry="1" fill="#f472b6" opacity="0.55" />
      {/* Happy smile */}
      <path
        d="M32.8 33 Q36 35.6 39.2 33"
        stroke="#bae6fd"
        strokeWidth="1.6"
        strokeLinecap="round"
        fill="none"
      />
      {/* Front nebula ring sweep */}
      <path
        d="M64 31 C68 41, 20 55, 8 42"
        stroke="url(#andrRing)"
        strokeWidth="2.6"
        strokeLinecap="round"
        opacity="0.92"
      />
    </svg>
  )
}

export function AndromedaFloatingMascot(): React.JSX.Element | null {
  const { lang, tA } = useAndromedaI18n()
  const [open, setOpen] = useState(false)
  const [showBubble, setShowBubble] = useState(true)
  const [side, setSide] = useState<'right' | 'left'>(() => {
    if (typeof window === 'undefined') return 'right'
    return window.localStorage.getItem(SIDE_STORAGE_KEY) === 'left' ? 'left' : 'right'
  })
  const [messages, setMessages] = useState<GuideMessage[]>([])
  const [actionPlan, setActionPlan] = useState<PlanStep[]>([])
  const [tools, setTools] = useState<ToolMeta[]>([])
  const [selectedTool, setSelectedTool] = useState('blood_browser')
  const [toolParamJson, setToolParamJson] = useState('{"action":"status"}')
  const [toolSearch, setToolSearch] = useState('')
  const [input, setInput] = useState('')
  const [busy, setBusy] = useState(false)
  const [showToolBar, setShowToolBar] = useState(false)
  const [showTeachPanel, setShowTeachPanel] = useState(false)
  const [teachRecBadge, setTeachRecBadge] = useState<{ recording: boolean; elapsedSeconds: number; stepsCount: number }>({ recording: false, elapsedSeconds: 0, stepsCount: 0 })
  const listEndRef = useRef<HTMLDivElement>(null)

  const toggleSide = (): void => {
    setSide((prev) => {
      const next = prev === 'right' ? 'left' : 'right'
      try {
        window.localStorage.setItem(SIDE_STORAGE_KEY, next)
      } catch {
        // ignore storage errors
      }
      return next
    })
  }

  const loadState = useCallback(async () => {
    try {
      const [sr, tr] = await Promise.all([
        bridgeFetch(`/guide/state`),
        bridgeFetch(`/guide/tools`)
      ])
      const sd = (await sr.json()) as { ok?: boolean; state?: { messages?: GuideMessage[]; actionPlan?: PlanStep[] } }
      const td = (await tr.json()) as { ok?: boolean; tools?: ToolMeta[] }
      if (sd.ok && sd.state) {
        setMessages(sd.state.messages ?? [])
        setActionPlan(sd.state.actionPlan ?? [])
      }
      if (td.ok && td.tools) {
        setTools(td.tools)
      }
    } catch {
      // bridge starting up
    }
  }, [])

  // Populate tool count immediately on mount
  useEffect(() => {
    void (async () => {
      try {
        const tr = await bridgeFetch(`/guide/tools`)
        const td = (await tr.json()) as { ok?: boolean; tools?: ToolMeta[] }
        if (td.ok && td.tools) {
          setTools(td.tools)
        }
      } catch {
        // bridge starting up
      }
    })()
  }, [])

  useEffect(() => {
    if (open) {
      void loadState()
    }
  }, [open, loadState])

  useEffect(() => {
    if (open) {
      listEndRef.current?.scrollIntoView({ behavior: 'smooth' })
    }
  }, [messages, open])

  const sendMessage = async (textOverride?: string): Promise<void> => {
    const msg = (textOverride ?? input).trim()
    if (!msg || busy) return
    setInput('')
    setBusy(true)
    const userMsg: GuideMessage = { id: `u_${Date.now()}`, role: 'user', text: msg }
    const botId = `a_${Date.now()}`
    setMessages((prev) => [...prev, userMsg, { id: botId, role: 'assistant', text: '...' }])

    try {
      const resp = await bridgeFetch(`/guide/chat-stream`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: msg, modelId: 'auto', language: lang })
      })
      if (!resp.ok || !resp.body) {
        throw new Error(`HTTP ${resp.status}`)
      }
      const reader = resp.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''
      let acc = ''
      while (true) {
        const chunk = await reader.read()
        if (chunk.done) break
        buffer += decoder.decode(chunk.value, { stream: true })
        const lines = buffer.split('\n')
        buffer = lines.pop() ?? ''
        for (const ln of lines) {
          if (!ln.startsWith('data:')) continue
          const raw = ln.slice(5).trim()
          if (!raw || raw === '[DONE]') continue
          try {
            const ev = JSON.parse(raw) as {
              type?: string
              delta?: string
              reply?: string
              state?: { messages?: GuideMessage[]; actionPlan?: PlanStep[] }
            }
            if (ev.type === 'token' && ev.delta) {
              acc += ev.delta
              setMessages((prev) => prev.map((m) => (m.id === botId ? { ...m, text: acc } : m)))
            } else if (ev.type === 'error') {
              setMessages((prev) => prev.map((m) => (m.id === botId ? { ...m, text: `Error: ${ev.reply || 'SSE error'}` } : m)))
            } else if (ev.type === 'done') {
              if (ev.state?.messages) setMessages(ev.state.messages)
              if (ev.state?.actionPlan) setActionPlan(ev.state.actionPlan)
            }
          } catch {
            // ignore partial JSON line
          }
        }
      }
    } catch {
      try {
        const r = await bridgeFetch(`/guide/chat`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ message: msg, modelId: 'auto', language: lang })
        })
        const d = (await r.json()) as { state?: { messages?: GuideMessage[]; actionPlan?: PlanStep[] } }
        if (d.state?.messages) setMessages(d.state.messages)
        if (d.state?.actionPlan) setActionPlan(d.state.actionPlan)
      } catch {
        setMessages((prev) =>
          prev.map((m) => (m.id === botId ? { ...m, text: 'Bridge offline. Start ANDROMEDA OS bridge on :4849.' } : m))
        )
      }
    } finally {
      setBusy(false)
    }
  }

  const runDirectTool = async (): Promise<void> => {
    if (busy) return
    setBusy(true)
    try {
      let parsedParams: Record<string, unknown> = {}
      try {
        parsedParams = JSON.parse(toolParamJson || '{}') as Record<string, unknown>
      } catch {
        setMessages((prev) => [...prev, { id: `err_${Date.now()}`, role: 'assistant', text: lang === 'es' ? 'JSON de parámetros inválido. Revisa la sintaxis.' : 'Invalid JSON params. Please check syntax.' }])
        return
      }
      const r = await bridgeFetch(`/guide/execute-step`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ tool: selectedTool, params: parsedParams })
      })
      const d = (await r.json()) as { state?: { messages?: GuideMessage[]; actionPlan?: PlanStep[] } }
      if (d.state?.messages) setMessages(d.state.messages)
      if (d.state?.actionPlan) setActionPlan(d.state.actionPlan)
    } catch {
      // ignore
    } finally {
      setBusy(false)
    }
  }

  const executeAllPlan = async (): Promise<void> => {
    if (busy) return
    setBusy(true)
    try {
      const r = await bridgeFetch(`/guide/execute-plan`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: '{}'
      })
      const d = (await r.json()) as { state?: { messages?: GuideMessage[]; actionPlan?: PlanStep[] } }
      if (d.state?.messages) setMessages(d.state.messages)
      if (d.state?.actionPlan) setActionPlan(d.state.actionPlan)
    } catch {
      // ignore
    } finally {
      setBusy(false)
    }
  }

  const resetChat = async (): Promise<void> => {
    try {
      const r = await bridgeFetch(`/guide/reset`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ language: lang })
      })
      const d = (await r.json()) as { state?: { messages?: GuideMessage[]; actionPlan?: PlanStep[] } }
      if (d.state?.messages) setMessages(d.state.messages)
      setActionPlan([])
    } catch {
      // ignore
    }
  }

  const openFullSuite = (): void => {
    setOpen(false)
    window.dispatchEvent(new CustomEvent('andromeda:open-tab', { detail: 'guide' }))
  }

  const quickActions = [
    tA('mascot.q1'),
    tA('mascot.q2'),
    tA('mascot.q3'),
    tA('mascot.q4'),
    tA('mascot.q5'),
    tA('mascot.q6'),
    tA('mascot.q7'),
    tA('mascot.q8'),
    tA('mascot.q9'),
    tA('mascot.q10')
  ]

  if (typeof document === 'undefined') {
    return null
  }

  const anchorClass = side === 'right' ? 'right-5 items-end' : 'left-5 items-start'
  const triggerRowClass = side === 'right' ? 'flex-row' : 'flex-row-reverse'

  return createPortal(
    <div
      data-andromeda-mascot="true"
      className={`pointer-events-none fixed bottom-11 z-[10050] flex flex-col gap-2 ${anchorClass}`}
    >
      {open ? (
        <section
          aria-label="Andromeda Virtual Assistant"
          className="dark andromeda-dark-scope pointer-events-auto flex max-h-[74vh] w-[400px] max-w-[calc(100vw-2rem)] flex-col overflow-hidden rounded-2xl border border-cyan-400/50 bg-[#070b14]/95 text-xs text-slate-100 shadow-2xl shadow-cyan-950/60 backdrop-blur-xl"
        >
          {/* Header */}
          <div className="flex items-center justify-between gap-2 border-b border-white/10 bg-gradient-to-r from-indigo-950/90 via-slate-900/90 to-cyan-950/90 px-3 py-2.5">
            <div className="flex min-w-0 items-center gap-2">
              <AndromedaMascotSvg size={34} />
              <div className="min-w-0">
                <div className="truncate text-[12px] font-bold text-white">{tA('mascot.title')}</div>
                <div className="truncate text-[10px] text-cyan-300">
                  {tools.length > 0 ? `${tools.length} tools` : tA('mascot.subtitle')} · {lang.toUpperCase()}
                </div>
              </div>
            </div>
            <div className="flex shrink-0 items-center gap-1">
              <button
                type="button"
                onClick={toggleSide}
                className="rounded-md border border-white/15 bg-white/5 p-1 text-slate-200 hover:bg-white/15"
                title={side === 'right' ? (lang === 'es' ? 'Mover a la izquierda' : 'Move left') : (lang === 'es' ? 'Mover a la derecha' : 'Move right')}
                aria-label={side === 'right' ? (lang === 'es' ? 'Mover a la izquierda' : 'Move left') : (lang === 'es' ? 'Mover a la derecha' : 'Move right')}
              >
                <ArrowLeftRight className="size-3.5" />
              </button>
              <button
                type="button"
                onClick={() => setShowToolBar((v) => !v)}
                className="rounded-md border border-white/15 bg-white/5 p-1 text-slate-200 hover:bg-white/15"
                title={tA('mascot.directTool')}
              >
                <Wrench className="size-3.5" />
              </button>
              <button
                type="button"
                onClick={() => void resetChat()}
                className="rounded-md border border-white/15 bg-white/5 p-1 text-slate-200 hover:bg-white/15"
                title={tA('mascot.reset')}
              >
                <RotateCcw className="size-3.5" />
              </button>
              <button
                type="button"
                onClick={openFullSuite}
                className="rounded-md border border-cyan-400/35 bg-cyan-500/15 p-1 text-cyan-200 hover:bg-cyan-500/25"
                title={tA('mascot.openSuite')}
              >
                <Maximize2 className="size-3.5" />
              </button>
              <button
                type="button"
                onClick={() => setOpen(false)}
                className="rounded-md border border-white/15 bg-white/5 p-1 text-slate-200 hover:bg-white/15"
                title={lang === "es" ? "Minimizar" : "Minimize"}
              >
                <Minimize2 className="size-3.5" />
              </button>
            </div>
          </div>

          {/* 1-Click Teach a Task Studio */}
          <div className="border-b border-white/10 bg-gradient-to-r from-[#1f0d1b] via-[#131126] to-[#0c1a24] px-2.5 py-1.5">
            <button
              type="button"
              data-andromeda-teach-toggle="true"
              onClick={() => setShowTeachPanel((v) => !v)}
              className={`flex w-full items-center justify-between gap-2 rounded-lg border px-2.5 py-1.5 text-[11px] font-bold transition ${
                teachRecBadge.recording
                  ? 'border-rose-400/70 bg-rose-600/30 text-rose-100'
                  : 'border-rose-500/40 bg-rose-500/15 text-rose-200 hover:bg-rose-500/25'
              }`}
            >
              <span className="inline-flex items-center gap-1.5 truncate">
                <Circle className={`size-2.5 shrink-0 ${teachRecBadge.recording ? 'animate-pulse fill-rose-400 text-rose-400' : 'fill-rose-400 text-rose-400'}`} />
                {teachRecBadge.recording
                  ? `REC ${String(Math.floor(teachRecBadge.elapsedSeconds / 60)).padStart(2, '0')}:${String(teachRecBadge.elapsedSeconds % 60).padStart(2, '0')} · ${teachRecBadge.stepsCount} ${lang === 'es' ? (teachRecBadge.stepsCount === 1 ? 'paso' : 'pasos') : (teachRecBadge.stepsCount === 1 ? 'step' : 'steps')}`
                  : lang === 'es'
                    ? 'Grabar y Enseñar Tarea (1 clic)'
                    : 'Record & Teach Task (1 click)'}
              </span>
              <span className="shrink-0 rounded bg-white/10 px-1.5 py-0.5 text-[9.5px] font-semibold text-cyan-200">
                {showTeachPanel ? (lang === 'es' ? 'Ocultar' : 'Hide') : '24/7'}
              </span>
            </button>
          </div>
          {showTeachPanel ? <AndromedaTeachTaskPanel onRecordingStateChange={setTeachRecBadge} /> : null}
          {!showTeachPanel ? (<>

          {/* Optional Direct 55-Tool Runner */}
          {showToolBar ? (
            <div className="border-b border-white/10 bg-[#0b1222] p-2">
              <div className="mb-1 text-[10px] font-semibold text-cyan-300">
                {tA('mascot.directTool')} ({tools.length})
              </div>
              <div className="mb-1 flex gap-1">
                <select
                  value={selectedTool}
                  onChange={(e) => {
                    const next = e.target.value
                    setSelectedTool(next)
                    if (TOOL_PRESETS[next]) setToolParamJson(TOOL_PRESETS[next])
                  }}
                  className="min-w-0 flex-1 rounded border border-white/15 bg-[#0f172a] px-2 py-1 text-[11px] text-white"
                >
                  {(tools.length ? tools : [{ tool: 'blood_browser', category: 'Core', desc: '' }])
                    .filter((t) => !toolSearch.trim() || `${t.tool} ${t.category} ${t.desc}`.toLowerCase().includes(toolSearch.toLowerCase()))
                    .map((t) => (
                    <option key={t.tool} value={t.tool}>
                      {t.tool} · {t.category}
                    </option>
                  ))}
                </select>
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => void runDirectTool()}
                  className="rounded bg-emerald-600 px-2.5 py-1 text-[10px] font-bold text-white hover:bg-emerald-500 disabled:opacity-50"
                >
                  {tA('mascot.runTool')}
                </button>
              </div>
              <input
                value={toolSearch}
                onChange={(e) => setToolSearch(e.target.value)}
                placeholder={lang === "es" ? "Filtrar 55 herramientas..." : "Filter 55 tools..."}
                className="w-full rounded border border-white/10 bg-[#0b1222] px-2 py-1 text-[10px] text-cyan-100"
              />
              <div className="flex flex-wrap gap-1">
                {([["app-factory", "App Factory"], ["marketplace", "Marketplace"], ["practical-guide", lang === "es" ? "Guía Práctica" : "Practical Guide"]] as const).map(([tid, lbl]) => (
                  <button key={tid} type="button" onClick={() => { setOpen(false); window.dispatchEvent(new CustomEvent("andromeda:open-tab", { detail: tid })) }} className="rounded border border-cyan-500/30 bg-cyan-500/10 px-1.5 py-0.5 text-[9.5px] font-semibold text-cyan-200 hover:bg-cyan-500/20">{lbl}</button>
                ))}
              </div>
              <input
                value={toolParamJson}
                onChange={(e) => setToolParamJson(e.target.value)}
                placeholder='{"action":"status"}'
                className="w-full rounded border border-white/15 bg-[#0f172a] px-2 py-1 font-mono text-[10px] text-emerald-200"
              />
            </div>
          ) : null}

          {/* Messages */}
          <div className="flex-1 space-y-2 overflow-y-auto p-3">
            {messages.length === 0 ? (
              <div className="rounded-xl border border-cyan-500/20 bg-cyan-500/10 p-2.5 text-[11px] text-cyan-100">
                {tA('mascot.bubble')}
              </div>
            ) : null}
            {messages.map((m) => (
              <div
                key={m.id}
                className={`rounded-xl px-3 py-2 text-[11px] leading-relaxed whitespace-pre-wrap ${
                  m.role === 'user'
                    ? 'ml-8 border border-emerald-500/30 bg-emerald-500/15 text-emerald-50'
                    : 'mr-4 border border-white/10 bg-white/[0.04] text-slate-100'
                }`}
              >
                {renderFormattedText(m.text)}
              </div>
            ))}

            {/* Executable Action Plan */}
            {actionPlan.length > 0 ? (
              <div className="space-y-1.5 rounded-xl border border-indigo-400/35 bg-indigo-950/35 p-2.5">
                <div className="flex items-center justify-between gap-2">
                  <span className="flex items-center gap-1 text-[10px] font-bold text-indigo-200">
                    <Sparkles className="size-3" /> Plan ({actionPlan.length})
                  </span>
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => void executeAllPlan()}
                    className="flex items-center gap-1 rounded-md bg-gradient-to-r from-cyan-500 to-emerald-500 px-2 py-1 text-[10px] font-bold text-slate-950 disabled:opacity-50"
                  >
                    <Play className="size-3" /> {tA('mascot.runAll')}
                  </button>
                </div>
                {actionPlan.map((step) => (
                  <div key={step.id} className="rounded-lg border border-white/10 bg-black/30 px-2 py-1.5 text-[10px]">
                    <div className="font-semibold text-white">
                      {step.status === 'done' ? '[OK] ' : ''}
                      {step.title} <span className="font-mono text-cyan-300">({step.tool})</span>
                    </div>
                    {step.resultSummary ? <div className="mt-0.5 line-clamp-2 text-emerald-300">{step.resultSummary}</div> : null}
                  </div>
                ))}
              </div>
            ) : null}
            <div ref={listEndRef} />
          </div>

          {/* Quick Starters */}
          <div className="flex flex-wrap gap-1.5 border-t border-white/10 bg-[#090e1a] px-2.5 py-1.5">
            {quickActions.map((q) => (
              <button
                key={q}
                type="button"
                disabled={busy}
                onClick={() => void sendMessage(q)}
                className="shrink-0 rounded-full border border-cyan-500/30 bg-cyan-500/10 px-2.5 py-0.5 text-[10px] text-cyan-200 transition hover:bg-cyan-500/20 disabled:opacity-50"
              >
                {q}
              </button>
            ))}
          </div>

          {/* Power Slash Commands */}
          <div className="border-t border-white/10 bg-[#060a14] px-2 pt-1.5">
            <AndromedaSlashBar
              compact
              onPick={(txt) => setInput((prev) => (txt === '/compact' ? '/compact' : `${txt}${prev}`))}
            />
          </div>

          </>) : null}

          {/* Input */}
          <form
            onSubmit={(e) => {
              e.preventDefault()
              void sendMessage()
            }}
            className="flex items-center gap-1.5 border-t border-white/10 bg-[#060a14] p-2"
          >
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder={tA('mascot.placeholder')}
              className="min-w-0 flex-1 rounded-lg border border-white/15 bg-[#0f172a] px-2.5 py-1.5 text-[11px] text-white outline-none focus:border-cyan-400"
            />
            <button
              type="submit"
              disabled={busy || !input.trim()}
              className="flex items-center gap-1 rounded-lg bg-gradient-to-r from-indigo-500 to-cyan-500 px-3 py-1.5 text-[11px] font-bold text-white transition hover:opacity-90 disabled:opacity-50"
            >
              <Send className="size-3.5" />
            </button>
          </form>
        </section>
      ) : null}

      {/* Floating Mascot Trigger + High-Contrast Speech Bubble */}
      <div className={`pointer-events-auto flex items-end gap-3 ${triggerRowClass}`}>
        {!open && showBubble ? (
          <div className="relative mb-2 max-w-[260px] rounded-2xl border border-cyan-300/70 bg-[#070d1c]/95 px-3.5 py-2.5 text-[11.5px] font-medium leading-snug text-cyan-50 shadow-[0_8px_28px_rgba(6,182,212,0.35)] backdrop-blur-md">
            <button
              type="button"
              onClick={() => setShowBubble(false)}
              className="absolute -right-1.5 -top-1.5 rounded-full border border-white/25 bg-slate-900 p-0.5 text-slate-200 hover:bg-slate-800 hover:text-white"
              aria-label="Close"
            >
              <X className="size-3" />
            </button>
            <button type="button" onClick={() => setOpen(true)} className="text-left hover:text-cyan-200">
              {tA('mascot.bubble')}
            </button>
          </div>
        ) : null}
        <button
          type="button"
          data-andromeda-mascot-trigger="true"
          onClick={() => {
            setOpen((v) => !v)
            setShowBubble(false)
          }}
          title={tA('mascot.title')}
          aria-label={tA('mascot.title')}
          className="group relative flex size-16 items-center justify-center rounded-full border-2 border-cyan-300/80 bg-gradient-to-br from-[#0f172a] via-[#1e1b4b] to-[#083344] shadow-[0_0_24px_rgba(34,211,238,0.55)] transition duration-200 hover:scale-105 hover:border-emerald-300"
        >
          <AndromedaMascotSvg size={52} />
          <span className="absolute right-0.5 top-0.5 size-3.5 rounded-full border-2 border-[#070b14] bg-emerald-400 shadow-[0_0_8px_rgba(52,211,153,0.9)]" />
          <span className="pointer-events-none absolute -bottom-2 left-1/2 -translate-x-1/2 rounded-full border border-cyan-300/70 bg-[#070b14] px-2 py-0.5 text-[9px] font-bold tracking-wide text-cyan-200 shadow">
            Andromeda
          </span>
        </button>
      </div>
    </div>,
    document.body
  )
}
