import React, { useCallback, useEffect, useRef, useState } from 'react'
import { Maximize2, Minimize2, Play, RotateCcw, Send, Sparkles, Wrench, X } from 'lucide-react'
import { useAndromedaI18n } from '@/i18n/andromeda-i18n'

const BRIDGE_URL = 'http://127.0.0.1:4849'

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

function AndromedaMascotSvg({ size = 44 }: { size?: number }): React.JSX.Element {
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" fill="none" aria-hidden="true">
      <defs>
        <radialGradient id="andrOrb" cx="35%" cy="30%" r="70%">
          <stop offset="0%" stopColor="#67e8f9" />
          <stop offset="48%" stopColor="#6366f1" />
          <stop offset="100%" stopColor="#0f172a" />
        </radialGradient>
        <linearGradient id="andrRing" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="#34d399" />
          <stop offset="50%" stopColor="#38bdf8" />
          <stop offset="100%" stopColor="#a855f7" />
        </linearGradient>
      </defs>
      {/* Orbiting nebula ring */}
      <ellipse cx="32" cy="34" rx="28" ry="10" transform="rotate(-18 32 34)" stroke="url(#andrRing)" strokeWidth="2.5" opacity="0.9" />
      {/* Companion head/body orb */}
      <circle cx="32" cy="31" r="19" fill="url(#andrOrb)" stroke="#67e8f9" strokeWidth="1.5" strokeOpacity="0.6" />
      {/* Glossy visor highlight */}
      <ellipse cx="26" cy="21" rx="8" ry="4" transform="rotate(-15 26 21)" fill="#ffffff" opacity="0.22" />
      {/* Friendly dark visor */}
      <rect x="18" y="25" width="28" height="13" rx="6.5" fill="#060b16" stroke="#38bdf8" strokeWidth="1" strokeOpacity="0.5" />
      {/* Expressive glowing eyes */}
      <circle cx="26" cy="31.5" r="3" fill="#67e8f9" />
      <circle cx="38" cy="31.5" r="3" fill="#34d399" />
      <circle cx="27" cy="30.5" r="1" fill="#ffffff" />
      <circle cx="39" cy="30.5" r="1" fill="#ffffff" />
      {/* Smile spark */}
      <path d="M29 35.2 Q32 37.2 35 35.2" stroke="#93c5fd" strokeWidth="1.4" strokeLinecap="round" fill="none" />
      {/* Antenna star */}
      <line x1="32" y1="12" x2="32" y2="6" stroke="#67e8f9" strokeWidth="2" strokeLinecap="round" />
      <circle cx="32" cy="5.5" r="2.6" fill="#34d399" />
    </svg>
  )
}

export function AndromedaFloatingMascot(): React.JSX.Element {
  const { lang, tA } = useAndromedaI18n()
  const [open, setOpen] = useState(false)
  const [showBubble, setShowBubble] = useState(true)
  const [messages, setMessages] = useState<GuideMessage[]>([])
  const [actionPlan, setActionPlan] = useState<PlanStep[]>([])
  const [tools, setTools] = useState<ToolMeta[]>([])
  const [selectedTool, setSelectedTool] = useState('blood_browser')
  const [toolParamJson, setToolParamJson] = useState('{"action":"status"}')
  const [input, setInput] = useState('')
  const [busy, setBusy] = useState(false)
  const [showToolBar, setShowToolBar] = useState(false)
  const listEndRef = useRef<HTMLDivElement>(null)

  const loadState = useCallback(async () => {
    try {
      const [sr, tr] = await Promise.all([
        fetch(`${BRIDGE_URL}/guide/state`),
        fetch(`${BRIDGE_URL}/guide/tools`)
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
      const resp = await fetch(`${BRIDGE_URL}/guide/chat-stream`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: msg, modelId: 'freellmapi/auto-free', language: lang })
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
      // Fallback to non-stream /guide/chat
      try {
        const r = await fetch(`${BRIDGE_URL}/guide/chat`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ message: msg, modelId: 'freellmapi/auto-free', language: lang })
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
        parsedParams = {}
      }
      const r = await fetch(`${BRIDGE_URL}/guide/execute-step`, {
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
      const r = await fetch(`${BRIDGE_URL}/guide/execute-plan`, {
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
      const r = await fetch(`${BRIDGE_URL}/guide/reset`, {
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
    tA('mascot.q6')
  ]

  return (
    <div className="pointer-events-none fixed bottom-4 right-4 z-[60] flex flex-col items-end gap-2">
      {open ? (
        <section
          aria-label="Andromeda Virtual Assistant"
          className="pointer-events-auto flex max-h-[78vh] w-[400px] max-w-[calc(100vw-2rem)] flex-col overflow-hidden rounded-2xl border border-cyan-400/40 bg-[#070b14]/95 text-xs text-slate-100 shadow-2xl shadow-indigo-950/60 backdrop-blur-xl"
        >
          {/* Header */}
          <div className="flex items-center justify-between gap-2 border-b border-white/10 bg-gradient-to-r from-indigo-950/90 via-slate-900/90 to-cyan-950/90 px-3 py-2.5">
            <div className="flex min-w-0 items-center gap-2">
              <AndromedaMascotSvg size={30} />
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
                title="Minimize"
              >
                <Minimize2 className="size-3.5" />
              </button>
            </div>
          </div>

          {/* Optional Direct 44-Tool Runner */}
          {showToolBar ? (
            <div className="border-b border-white/10 bg-[#0b1222] p-2">
              <div className="mb-1 text-[10px] font-semibold text-cyan-300">{tA('mascot.directTool')} ({tools.length})</div>
              <div className="mb-1 flex gap-1">
                <select
                  value={selectedTool}
                  onChange={(e) => setSelectedTool(e.target.value)}
                  className="min-w-0 flex-1 rounded border border-white/15 bg-[#0f172a] px-2 py-1 text-[11px] text-white"
                >
                  {(tools.length ? tools : [{ tool: 'blood_browser', category: 'Core', desc: '' }]).map((t) => (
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
                {m.text}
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
          <div className="flex gap-1 overflow-x-auto border-t border-white/10 bg-[#090e1a] px-2.5 py-1.5">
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

      {/* Floating Mascot Trigger + Speech Bubble */}
      <div className="pointer-events-auto flex items-end gap-2">
        {!open && showBubble ? (
          <div className="relative max-w-[240px] rounded-2xl border border-cyan-400/40 bg-[#070d1c]/95 px-3 py-2 text-[11px] leading-snug text-cyan-100 shadow-lg backdrop-blur-md">
            <button
              type="button"
              onClick={() => setShowBubble(false)}
              className="absolute -right-1.5 -top-1.5 rounded-full border border-white/20 bg-slate-900 p-0.5 text-slate-300 hover:text-white"
              aria-label="Close"
            >
              <X className="size-2.5" />
            </button>
            <button type="button" onClick={() => setOpen(true)} className="text-left">
              {tA('mascot.bubble')}
            </button>
          </div>
        ) : null}
        <button
          type="button"
          onClick={() => {
            setOpen((v) => !v)
            setShowBubble(false)
          }}
          title={tA('mascot.title')}
          aria-label={tA('mascot.title')}
          className="group relative flex size-14 items-center justify-center rounded-full border border-cyan-400/60 bg-gradient-to-br from-[#0f172a] via-[#1e1b4b] to-[#083344] shadow-lg shadow-cyan-500/30 transition hover:scale-105 hover:border-emerald-400"
        >
          <AndromedaMascotSvg size={44} />
          <span className="absolute bottom-0.5 right-0.5 size-3 rounded-full border-2 border-[#070b14] bg-emerald-400" />
        </button>
      </div>
    </div>
  )
}
