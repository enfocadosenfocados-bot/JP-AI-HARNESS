import { useState } from 'react'
import { ClipboardList, HelpCircle, Loader2, Sparkles, X } from 'lucide-react'
import { useAndromedaI18n } from '@/i18n/andromeda-i18n'

export interface SlashCommandDef {
  command: string
  label: string
  desc: string
  example: string
}

const SLASH_LIST: Array<SlashCommandDef & { descEn: string }> = [
  { command: '/grill-me', label: '/grill-me', desc: '4 preguntas clave antes de construir', descEn: '4 key questions before building', example: '/grill-me ' },
  { command: '/plan', label: '/plan', desc: 'Plan editable antes de ejecutar', descEn: 'Editable plan before executing', example: '/plan ' },
  { command: '/boost', label: '/boost', desc: 'Ciclo Solve → Verify → Fix', descEn: 'Solve → Verify → Fix loop', example: '/boost ' },
  { command: '/goal', label: '/goal', desc: 'Misión autónoma persistente', descEn: 'Persistent autonomous mission', example: '/goal ' },
  { command: '/teamwork', label: '/teamwork', desc: 'Equipo paralelo Org & Swarm', descEn: 'Parallel Org & Swarm team', example: '/teamwork ' },
  { command: '/schedule', label: '/schedule', desc: 'Programar Cron 24/7', descEn: 'Schedule 24/7 Cron job', example: '/schedule cada 60 min ' },
  { command: '/learn', label: '/learn', desc: 'Crear SKILL.md permanente', descEn: 'Create permanent SKILL.md', example: '/learn ' },
  { command: '/compact', label: '/compact', desc: 'Comprimir a Memoria Episódica', descEn: 'Compact to Episodic Memory', example: '/compact' },
  { command: '/swarm-scale', label: '/swarm-scale', desc: 'Enjambre masivo de 6 etapas + Git Worktrees', descEn: '6-stage massive swarm + Git Worktrees', example: '/swarm-scale ' }
]

interface AndromedaSlashBarProps {
  onPick: (insertText: string) => void
  compact?: boolean
}

export function AndromedaSlashBar({ onPick, compact = false }: AndromedaSlashBarProps): React.JSX.Element {
  const { lang } = useAndromedaI18n()
  const isEn = lang !== 'es'
  return (
    <div
      className={`flex items-center gap-1 overflow-x-auto pb-1 ${compact ? 'mb-1.5' : 'mb-2'}`}
      role="toolbar"
      aria-label="Power Slash Commands"
    >
      {SLASH_LIST.map((item) => (
        <button
          key={item.command}
          type="button"
          title={isEn ? item.descEn : item.desc}
          onClick={() => onPick(item.example)}
          className="shrink-0 rounded-full border border-cyan-500/30 bg-cyan-950/35 px-2.5 py-0.5 text-[10.5px] font-semibold text-cyan-200 transition hover:border-emerald-400/60 hover:bg-emerald-500/15 hover:text-emerald-200"
        >
          {item.label}
        </button>
      ))}
    </div>
  )
}

interface GrillQuestion {
  id: string
  question: string
  placeholder?: string
}

interface PlanPreviewStep {
  id: string
  title: string
  tool: string
  rationale?: string
}

interface PlanPreviewData {
  planId: string
  title: string
  summary: string
  suggestedBots: string[]
  steps: PlanPreviewStep[]
  estimatedTokensSaved?: string
}

interface AndromedaPreflightHelperProps {
  goal: string
  contextModule: 'super-company' | 'research' | 'cyber' | 'guide'
  bridgeFetch: (path: string, init?: RequestInit) => Promise<Response>
  onApplyGoal: (enriched: string) => void
  language?: string
}

export function AndromedaPreflightHelper({
  goal,
  contextModule,
  bridgeFetch,
  onApplyGoal,
  language = 'es'
}: AndromedaPreflightHelperProps): React.JSX.Element {
  const [busy, setBusy] = useState<'grill' | 'synth' | 'plan' | null>(null)
  const [questions, setQuestions] = useState<GrillQuestion[]>([])
  const [answers, setAnswers] = useState<Record<string, string>>({})
  const [plan, setPlan] = useState<PlanPreviewData | null>(null)
  const [err, setErr] = useState('')
  const isEn = language.toLowerCase().startsWith('en')

  const openGrill = async (): Promise<void> => {
    setErr('')
    setPlan(null)
    setBusy('grill')
    try {
      const r = await bridgeFetch('/slash/grill-me', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          topic: goal.trim() || (isEn ? 'New autonomous project' : 'Nuevo proyecto autónomo'),
          contextModule,
          language
        })
      })
      const d = (await r.json()) as { ok?: boolean; questions?: GrillQuestion[]; error?: string }
      if (!d.ok) {
        setErr(d.error || 'Error')
        return
      }
      setQuestions(d.questions || [])
      setAnswers({})
    } catch (e) {
      setErr(String(e))
    } finally {
      setBusy(null)
    }
  }

  const applyGrillAnswers = async (): Promise<void> => {
    setErr('')
    setBusy('synth')
    try {
      const r = await bridgeFetch('/slash/grill-me', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          topic: goal.trim() || (isEn ? 'New autonomous project' : 'Nuevo proyecto autónomo'),
          contextModule,
          language,
          answers
        })
      })
      const d = (await r.json()) as { ok?: boolean; enrichedGoal?: string; error?: string }
      if (!d.ok || !d.enrichedGoal) {
        setErr(d.error || 'Error')
        return
      }
      onApplyGoal(d.enrichedGoal)
      setQuestions([])
      setAnswers({})
    } catch (e) {
      setErr(String(e))
    } finally {
      setBusy(null)
    }
  }

  const openPlan = async (): Promise<void> => {
    setErr('')
    setQuestions([])
    setBusy('plan')
    try {
      const r = await bridgeFetch('/slash/plan', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          topic: goal.trim() || (isEn ? 'New autonomous project' : 'Nuevo proyecto autónomo'),
          contextModule,
          language
        })
      })
      const d = (await r.json()) as Partial<PlanPreviewData> & { ok?: boolean; error?: string }
      if (!d.ok) {
        setErr(d.error || 'Error')
        return
      }
      setPlan({
        planId: d.planId || 'plan',
        title: d.title || '',
        summary: d.summary || '',
        suggestedBots: d.suggestedBots || [],
        steps: d.steps || [],
        estimatedTokensSaved: d.estimatedTokensSaved
      })
    } catch (e) {
      setErr(String(e))
    } finally {
      setBusy(null)
    }
  }

  return (
    <div className="my-2 rounded-lg border border-white/10 bg-[#0b1120]/70 p-2.5">
      <div className="flex flex-wrap items-center gap-2">
        <button
          type="button"
          disabled={busy !== null}
          onClick={() => void openGrill()}
          className="inline-flex items-center gap-1.5 rounded-md border border-amber-400/40 bg-amber-500/10 px-2.5 py-1 text-[11px] font-semibold text-amber-200 transition hover:bg-amber-500/20 disabled:opacity-50"
        >
          {busy === 'grill' ? <Loader2 className="size-3 animate-spin" /> : <HelpCircle className="size-3" />}
          {isEn ? 'Interview Me (/grill-me)' : 'Entrevistarme (/grill-me)'}
        </button>
        <button
          type="button"
          disabled={busy !== null}
          onClick={() => void openPlan()}
          className="inline-flex items-center gap-1.5 rounded-md border border-cyan-400/40 bg-cyan-500/10 px-2.5 py-1 text-[11px] font-semibold text-cyan-200 transition hover:bg-cyan-500/20 disabled:opacity-50"
        >
          {busy === 'plan' ? <Loader2 className="size-3 animate-spin" /> : <ClipboardList className="size-3" />}
          {isEn ? 'Preview Plan (/plan)' : 'Previsualizar Plan (/plan)'}
        </button>
        {err ? <span className="text-[11px] text-rose-300">{err}</span> : null}
      </div>

      {questions.length > 0 ? (
        <div className="mt-2.5 space-y-2 rounded-md border border-amber-400/30 bg-[#060a14] p-2.5">
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-bold text-amber-300">
              {isEn ? 'Quick 4-question interview (/grill-me)' : 'Entrevista rápida de 4 preguntas (/grill-me)'}
            </span>
            <button type="button" onClick={() => setQuestions([])} className="text-slate-400 hover:text-white">
              <X className="size-3.5" />
            </button>
          </div>
          {questions.map((q) => (
            <div key={q.id}>
              <label className="mb-1 block text-[11px] text-slate-200">{q.question}</label>
              <input
                value={answers[q.id] || ''}
                onChange={(e) => setAnswers((prev) => ({ ...prev, [q.id]: e.target.value }))}
                placeholder={q.placeholder || ''}
                className="w-full rounded border border-white/10 bg-[#0f1629] px-2 py-1 text-[11px] text-white"
              />
            </div>
          ))}
          <button
            type="button"
            disabled={busy === 'synth'}
            onClick={() => void applyGrillAnswers()}
            className="inline-flex items-center gap-1.5 rounded-md bg-emerald-500 px-3 py-1 text-[11px] font-bold text-black hover:bg-emerald-400 disabled:opacity-50"
          >
            {busy === 'synth' ? <Loader2 className="size-3 animate-spin" /> : <Sparkles className="size-3" />}
            {isEn ? 'Apply Answers to Goal' : 'Aplicar respuestas al objetivo'}
          </button>
        </div>
      ) : null}

      {plan ? (
        <div className="mt-2.5 space-y-1.5 rounded-md border border-cyan-400/30 bg-[#060a14] p-2.5 text-[11px]">
          <div className="flex items-center justify-between">
            <span className="font-bold text-cyan-300">{plan.title}</span>
            <button type="button" onClick={() => setPlan(null)} className="text-slate-400 hover:text-white">
              <X className="size-3.5" />
            </button>
          </div>
          {plan.summary ? <p className="text-slate-300">{plan.summary}</p> : null}
          {plan.suggestedBots.length > 0 ? (
            <div className="flex flex-wrap gap-1">
              {plan.suggestedBots.map((b) => (
                <span key={b} className="rounded bg-white/10 px-1.5 py-0.5 text-[10px] text-emerald-200">
                  {b}
                </span>
              ))}
            </div>
          ) : null}
          <ol className="list-decimal space-y-1 pl-4 text-slate-200">
            {plan.steps.map((st) => (
              <li key={st.id}>
                <strong>{st.title}</strong> <span className="text-cyan-300">({st.tool})</span>
                {st.rationale ? <span className="text-slate-400"> — {st.rationale}</span> : null}
              </li>
            ))}
          </ol>
          <div className="flex items-center gap-2 pt-1">
            <button
              type="button"
              onClick={() => {
                const summaryTxt = `${goal.trim()}\n\n[Plan Aprobado: ${plan.title}]\n${plan.steps.map((s, i) => `${i + 1}. ${s.title}`).join('\n')}`
                onApplyGoal(summaryTxt.trim())
                setPlan(null)
              }}
              className="rounded-md bg-emerald-500 px-3 py-1 text-[11px] font-bold text-black hover:bg-emerald-400"
            >
              {isEn ? 'Approve & Apply Plan' : 'Aprobar y usar plan'}
            </button>
            {plan.estimatedTokensSaved ? <span className="text-[10px] text-emerald-300">{plan.estimatedTokensSaved}</span> : null}
          </div>
        </div>
      ) : null}
    </div>
  )
}
