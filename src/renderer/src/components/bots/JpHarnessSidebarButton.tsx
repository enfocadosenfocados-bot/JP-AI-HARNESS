import React, { useState } from 'react'
import { createPortal } from 'react-dom'
import { Brain, Building2, CheckCircle2, Coins, Network, RefreshCw, Sparkles, X } from 'lucide-react'
import { Button } from '@/components/ui/button'

type CouncilProposal = {
  id: string
  title: string
  author: string
  approvals: string[]
  required: number
  status: 'PENDING_REVIEW' | 'APPROVED'
}

type CouncilMessage = {
  role: string
  provider: string
  text: string
}

type OrgNode = {
  id: string
  role: string
  dept: string
  provider: string
  kpi: string
  mandatory?: boolean
}

const DEFAULT_ORG: OrgNode[] = [
  { id: 'ceo', role: 'Coordinator / CEO', dept: 'Executive', provider: 'antigravity', kpi: 'Entrega end-to-end y ROI', mandatory: true },
  { id: 'mon', role: 'Monetization Strategist', dept: 'Revenue', provider: 'claude', kpi: 'MRR, pricing y primer ingreso', mandatory: true },
  { id: 'rev', role: 'Reviewer (Peer Gate)', dept: 'Engineering', provider: 'claude', kpi: 'Aprobación mutua y calidad', mandatory: true },
  { id: 'dev', role: 'Developer (Swarm)', dept: 'Engineering', provider: 'codex', kpi: 'Implementación en worktrees' },
  { id: 'tst', role: 'Tester', dept: 'Engineering', provider: 'gemini', kpi: 'Tests en verde y cero regresiones' },
  { id: 'loop', role: 'Loop & Evolution Engineer', dept: 'Self-Improve', provider: 'antigravity', kpi: 'Karpathy Ratchet KEEP/ROLLBACK' },
  { id: 'skl', role: 'Skill Hunter & Synthesizer', dept: 'Self-Improve', provider: 'gemini', kpi: 'Búsqueda y síntesis de skills' },
  { id: 'sec', role: 'Security & Cost Auditor', dept: 'Governance', provider: 'claude', kpi: 'Cero fugas y control de gasto' },
  { id: 'ux', role: 'Product & UX Architect', dept: 'Growth', provider: 'antigravity', kpi: 'UI oscura cero fricción' },
  { id: 'grw', role: 'Growth & B2B Lead Hunter', dept: 'Growth', provider: 'gemini', kpi: 'Leads B2B y funnels' },
  { id: 'med', role: 'Viral Media Producer', dept: 'Growth', provider: 'antigravity', kpi: 'Tráfico orgánico y CTR' }
]

const DEFAULT_FALLBACK_ORDER = ['claude', 'antigravity', 'codex', 'opencode', 'gemini']

export function JpHarnessSidebarButton(): React.JSX.Element {
  const [open, setOpen] = useState(false)
  const [tab, setTab] = useState<'council' | 'org' | 'fallback' | 'loops'>('council')
  const [topic, setTopic] = useState('SaaS de Agentes Autónomos B2B')
  const [messages, setMessages] = useState<CouncilMessage[]>([
    {
      role: 'Coordinator / CEO',
      provider: 'antigravity',
      text: 'Consejo activo. Dividimos el proyecto en Producto, Monetización y Peer Approval Gate.'
    },
    {
      role: 'Monetization Strategist (Obligatorio)',
      provider: 'claude',
      text: 'Plan de ingresos: Starter $29/mes · Pro $99/mes · Setup DFY B2B $997. Priorizar MVP cobrable en 7 días.'
    },
    {
      role: 'Reviewer',
      provider: 'claude',
      text: 'Ningún cambio se fusiona sin 2 aprobaciones cruzadas y pruebas pasando.'
    }
  ])
  const [proposals, setProposals] = useState<CouncilProposal[]>([
    {
      id: 'prop-1',
      title: 'MVP Monetizable + Fallback Multi-Proveedor',
      author: 'Developer (codex)',
      approvals: [],
      required: 2,
      status: 'PENDING_REVIEW'
    }
  ])
  const [orgNodes, setOrgNodes] = useState<OrgNode[]>(DEFAULT_ORG)
  const [fallbackOrder, setFallbackOrder] = useState<string[]>(() => {
    try {
      const saved = localStorage.getItem('jp_harness_fallback_order')
      return saved ? (JSON.parse(saved) as string[]) : DEFAULT_FALLBACK_ORDER
    } catch {
      return DEFAULT_FALLBACK_ORDER
    }
  })
  const [loopBest, setLoopBest] = useState(64)
  const [loopLog, setLoopLog] = useState<string[]>([
    '[KEEP] Paso 1: Optimización de prompt de monetización (+14 pts → 64)'
  ])

  const startDebate = (): void => {
    const clean = topic.trim() || 'Nuevo Proyecto Monetizable'
    setMessages([
      {
        role: 'Coordinator / CEO',
        provider: 'antigravity',
        text: `Objetivo: "${clean}". Activando Swarm paralelo y organigrama completo.`
      },
      {
        role: 'Monetization Strategist (Obligatorio)',
        provider: 'claude',
        text: `Para "${clean}": oferta SaaS $49-$149/mes + paquete Agencia $1,200. Validar con 10 leads B2B antes de escalar.`
      },
      {
        role: 'Developer',
        provider: 'codex',
        text: `Propongo implementar el core en worktrees paralelos y abrir PR para revisión mutua.`
      },
      {
        role: 'Reviewer',
        provider: 'claude',
        text: `Listo para auditar diff y exigir validación de Monetization Strategist + tests.`
      }
    ])
    setProposals((prev) => [
      {
        id: `prop-${Date.now()}`,
        title: `Plan Ejecutable: ${clean}`,
        author: 'Developer (codex)',
        approvals: [],
        required: 2,
        status: 'PENDING_REVIEW'
      },
      ...prev
    ])
  }

  const approveProposal = (id: string, reviewer: string): void => {
    setProposals((prev) =>
      prev.map((p) => {
        if (p.id !== id || p.approvals.includes(reviewer)) return p
        const nextApprovals = [...p.approvals, reviewer]
        return {
          ...p,
          approvals: nextApprovals,
          status: nextApprovals.length >= p.required ? 'APPROVED' : 'PENDING_REVIEW'
        }
      })
    )
  }

  const moveProvider = (index: number, delta: number): void => {
    const target = index + delta
    if (target < 0 || target >= fallbackOrder.length) return
    const next = [...fallbackOrder]
    const [moved] = next.splice(index, 1)
    next.splice(target, 0, moved)
    setFallbackOrder(next)
    try {
      localStorage.setItem('jp_harness_fallback_order', JSON.stringify(next))
    } catch {
      // ignore storage errors
    }
  }

  const runLoopStep = (): void => {
    const candidate = Math.min(100, loopBest + (Math.random() > 0.3 ? 6 : -3))
    const keep = candidate > loopBest
    if (keep) setLoopBest(candidate)
    setLoopLog((prev) => [
      `[${keep ? 'KEEP' : 'ROLLBACK'}] Iteración #${prev.length + 1}: score=${candidate} (mejor=${keep ? candidate : loopBest})`,
      ...prev
    ])
  }

  return (
    <>
      <Button
        type="button"
        variant="ghost"
        size="icon-xs"
        title="JP AI HARNESS — Consejo Multi-LLM, Monetización y Organigrama"
        aria-label="JP AI HARNESS Council and Org Chart"
        onClick={() => setOpen(true)}
        className="text-sky-400 hover:bg-sky-500/15 hover:text-sky-300"
      >
        <Sparkles className="size-3.5" />
      </Button>

      {open
        ? createPortal(
            <div
              className="fixed inset-0 z-[9999] flex items-center justify-center bg-black/75 p-4 backdrop-blur-xs"
              onClick={() => setOpen(false)}
            >
          <div
            className="flex max-h-[85vh] w-full max-w-4xl flex-col overflow-hidden rounded-xl border border-white/10 bg-[#111622] text-slate-100 shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between border-b border-white/10 px-4 py-3">
              <div className="flex items-center gap-2">
                <Sparkles className="size-4 text-sky-400" />
                <span className="text-sm font-bold tracking-wide">
                  JP AI HARNESS — Consejo Multi-LLM, Monetización & Organigrama
                </span>
              </div>
              <Button
                type="button"
                variant="ghost"
                size="icon-xs"
                onClick={() => setOpen(false)}
                aria-label="Cerrar panel JP AI HARNESS"
              >
                <X className="size-4" />
              </Button>
            </div>

            <div className="flex gap-1 border-b border-white/10 bg-[#0c101a] px-3 py-2 text-xs">
              <button
                type="button"
                onClick={() => setTab('council')}
                className={`flex items-center gap-1.5 rounded-md px-3 py-1.5 font-medium ${tab === 'council' ? 'bg-sky-500/20 text-sky-300' : 'text-slate-400 hover:text-white'}`}
              >
                <Brain className="size-3.5" /> Consejo & Monetización
              </button>
              <button
                type="button"
                onClick={() => setTab('org')}
                className={`flex items-center gap-1.5 rounded-md px-3 py-1.5 font-medium ${tab === 'org' ? 'bg-sky-500/20 text-sky-300' : 'text-slate-400 hover:text-white'}`}
              >
                <Building2 className="size-3.5" /> Organigrama ({orgNodes.length})
              </button>
              <button
                type="button"
                onClick={() => setTab('fallback')}
                className={`flex items-center gap-1.5 rounded-md px-3 py-1.5 font-medium ${tab === 'fallback' ? 'bg-sky-500/20 text-sky-300' : 'text-slate-400 hover:text-white'}`}
              >
                <RefreshCw className="size-3.5" /> Fallback Multi-Proveedor
              </button>
              <button
                type="button"
                onClick={() => setTab('loops')}
                className={`flex items-center gap-1.5 rounded-md px-3 py-1.5 font-medium ${tab === 'loops' ? 'bg-sky-500/20 text-sky-300' : 'text-slate-400 hover:text-white'}`}
              >
                <Network className="size-3.5" /> Karpathy Loops & Swarm
              </button>
            </div>

            <div className="flex-1 overflow-y-auto p-4 text-xs">
              {tab === 'council' ? (
                <div className="flex flex-col gap-3">
                  <div className="flex gap-2">
                    <input
                      value={topic}
                      onChange={(e) => setTopic(e.target.value)}
                      placeholder="Describe el proyecto o idea a debatir y monetizar..."
                      className="flex-1 rounded-md border border-white/10 bg-[#090d16] px-3 py-2 text-xs text-white outline-none focus:border-sky-400"
                    />
                    <Button type="button" size="sm" onClick={startDebate}>
                      Debatir Multi-LLM
                    </Button>
                  </div>

                  <div className="flex flex-col gap-2 rounded-lg border border-white/10 bg-[#090d16] p-3">
                    {messages.map((m, idx) => (
                      <div key={idx} className="rounded-md bg-white/5 p-2.5">
                        <div className="mb-1 flex items-center justify-between">
                          <span className="font-semibold text-sky-300">{m.role}</span>
                          <span className="rounded bg-white/10 px-1.5 py-0.5 text-[10px] text-slate-300">
                            {m.provider}
                          </span>
                        </div>
                        <p className="text-slate-200">{m.text}</p>
                      </div>
                    ))}
                  </div>

                  <div className="flex flex-col gap-2">
                    <div className="flex items-center gap-1.5 font-semibold text-amber-300">
                      <Coins className="size-3.5" /> Peer Approval Gate (Aprobación Mutua entre Agentes)
                    </div>
                    {proposals.map((p) => (
                      <div
                        key={p.id}
                        className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-white/10 bg-white/5 p-3"
                      >
                        <div>
                          <div className="font-semibold text-white">{p.title}</div>
                          <div className="text-[11px] text-slate-400">
                            Autor: {p.author} · Aprobaciones: {p.approvals.length}/{p.required}
                          </div>
                        </div>
                        <div className="flex items-center gap-2">
                          <span
                            className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${p.status === 'APPROVED' ? 'bg-emerald-500/20 text-emerald-300' : 'bg-amber-500/20 text-amber-300'}`}
                          >
                            {p.status}
                          </span>
                          <Button
                            type="button"
                            size="xs"
                            variant="outline"
                            onClick={() => approveProposal(p.id, 'Reviewer')}
                          >
                            <CheckCircle2 className="mr-1 size-3" /> Aprobar (Reviewer)
                          </Button>
                          <Button
                            type="button"
                            size="xs"
                            variant="outline"
                            onClick={() => approveProposal(p.id, 'Monetization Strategist')}
                          >
                            <Coins className="mr-1 size-3" /> Aprobar (Monetization)
                          </Button>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              ) : null}

              {tab === 'org' ? (
                <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
                  {orgNodes.map((n) => (
                    <div
                      key={n.id}
                      className="rounded-lg border border-white/10 bg-white/5 p-3"
                    >
                      <div className="flex items-center justify-between gap-1">
                        <span className="font-semibold text-white">{n.role}</span>
                        {n.mandatory ? (
                          <span className="rounded bg-amber-500/20 px-1.5 py-0.5 text-[10px] text-amber-300">
                            Obligatorio
                          </span>
                        ) : null}
                      </div>
                      <div className="mt-1 text-[11px] text-sky-300">
                        {n.dept} · LLM: {n.provider}
                      </div>
                      <div className="mt-1 text-[11px] text-slate-400">KPI: {n.kpi}</div>
                    </div>
                  ))}
                  <button
                    type="button"
                    onClick={() =>
                      setOrgNodes((prev) => [
                        ...prev,
                        {
                          id: `custom-${Date.now()}`,
                          role: `Swarm Worker #${prev.length + 1}`,
                          dept: 'Swarm',
                          provider: 'codex',
                          kpi: 'Ejecución paralela en worktree'
                        }
                      ])
                    }
                    className="flex items-center justify-center rounded-lg border border-dashed border-white/20 p-3 text-slate-300 hover:border-sky-400 hover:text-sky-300"
                  >
                    + Agregar Bot al Organigrama
                  </button>
                </div>
              ) : null}

              {tab === 'fallback' ? (
                <div className="flex flex-col gap-2">
                  <p className="text-slate-300">
                    Orden automático de salto cuando se agotan todas las cuentas de un proveedor (sin
                    perder el historial del chat):
                  </p>
                  {fallbackOrder.map((prov, idx) => (
                    <div
                      key={prov}
                      className="flex items-center justify-between rounded-lg border border-white/10 bg-white/5 px-3 py-2"
                    >
                      <span className="font-semibold uppercase text-white">
                        #{idx + 1} · {prov}
                      </span>
                      <div className="flex gap-1">
                        <Button
                          type="button"
                          size="xs"
                          variant="outline"
                          disabled={idx === 0}
                          onClick={() => moveProvider(idx, -1)}
                        >
                          ↑
                        </Button>
                        <Button
                          type="button"
                          size="xs"
                          variant="outline"
                          disabled={idx === fallbackOrder.length - 1}
                          onClick={() => moveProvider(idx, 1)}
                        >
                          ↓
                        </Button>
                      </div>
                    </div>
                  ))}
                </div>
              ) : null}

              {tab === 'loops' ? (
                <div className="flex flex-col gap-3">
                  <div className="flex items-center justify-between rounded-lg border border-white/10 bg-white/5 p-3">
                    <div>
                      <div className="font-semibold text-white">
                        Karpathy Ratchet Loop (KEEP / ROLLBACK) + GEPA
                      </div>
                      <div className="text-[11px] text-slate-400">
                        Mejor puntuación actual: {loopBest}/100 · Conectado a gemini-neon-agent-loop
                        y ai-evolution-stack
                      </div>
                    </div>
                    <Button type="button" size="sm" onClick={runLoopStep}>
                      Ejecutar Iteración
                    </Button>
                  </div>
                  <div className="flex flex-col gap-1.5 rounded-lg border border-white/10 bg-[#090d16] p-3 font-mono text-[11px]">
                    {loopLog.map((line, idx) => (
                      <div key={idx} className="text-slate-300">
                        {line}
                      </div>
                    ))}
                  </div>
                </div>
              ) : null}
            </div>
          </div>
        </div>,
            document.body
          )
        : null}
    </>
  )
}
