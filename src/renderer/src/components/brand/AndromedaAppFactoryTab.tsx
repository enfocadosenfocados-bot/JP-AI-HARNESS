import React, { useEffect, useState } from 'react'
import {
  BarChart3,
  Bot,
  CheckCircle2,
  Code2,
  DollarSign,
  Film,
  Globe,
  MessageSquare,
  Rocket,
  Search,
  Smartphone,
  Sparkles,
  Target,
  Trash2,
  Upload
} from 'lucide-react'
import { bridgeFetch } from '@/lib/andromeda-bridge'
import { useAndromedaI18n } from '@/i18n/andromeda-i18n'

type SubTab = 'radar' | 'forums' | 'revenue' | 'factory' | 'mobile'

interface IntelSource {
  id: string
  name: string
  tier: string
  regions: string[]
  url: string
  accessMode: string
  note: string
}

interface WinnerApp {
  rank: number
  countryCode: string
  country: string
  name: string
  translatedName: string
  developer: string
  category: string
  url: string
  growthScore: number
  indieScore: number
  arbitrageTarget: string
}

interface PainPoint {
  platform: string
  title: string
  translatedTitle: string
  url: string
  engagement: number
  profitabilityScore: number
  urgencyScore: number
  willingnessToPay: number
  appConcept: string
}

interface ScaffoldedApp {
  slug: string
  name: string
  stack: string
  description: string
  targetMarket: string
  monetization: string
  monthlyGoalUsd: number
  files: string[]
  openApis: string[]
  projectDir: string
}

interface OutcomeItem {
  id: string
  appSlug: string
  title: string
  metricName: string
  targetValue: number
  currentValue: number
  unit: string
  progressPct: number
  status: string
  workedCount?: number
  failedCount?: number
  experiments?: Array<{
    id: string
    weekNum: number
    channel: string
    hypothesis: string
    metricDelta: number
    verdict: string
    lesson: string
  }>
}

const I18N_COPY: Record<
  string,
  {
    title: string
    subtitle: string
    tRadar: string
    tForums: string
    tRevenue: string
    tFactory: string
    tMobile: string
    scanBtn: string
    mineBtn: string
    calcBtn: string
    buildBtn: string
    launchBtn: string
  }
> = {
  es: {
    title: 'ANDROMEDA App Factory · Creación de Apps',
    subtitle:
      'Radar global (EE. UU. / Europa / Asia / LATAM), minería de foros, arquitecto financiero, Andromeda iOS Native & Expo, Agentes Móviles y Outcome Engine',
    tRadar: 'Radar Global & Arbitraje',
    tForums: 'Dolores en Foros',
    tRevenue: 'Meta de Ganancias',
    tFactory: 'Fábrica & Apps Listas',
    tMobile: 'Agentes Móviles & Outcomes',
    scanBtn: 'Escanear Apps Ganadoras',
    mineBtn: 'Buscar Dolores Rentables',
    calcBtn: 'Calcular Plan Financiero',
    buildBtn: 'Generar App Real',
    launchBtn: 'Lanzar Super Empresa + Outcome'
  },
  en: {
    title: 'ANDROMEDA App Factory',
    subtitle:
      'Global winning-app radar (US / EU / Asia / LATAM), forum pain-point mining, revenue architect, Andromeda iOS Native & Expo builder, Mobile Agents & Outcome Engine',
    tRadar: 'Global Radar & Arbitrage',
    tForums: 'Forum Pain Points',
    tRevenue: 'Revenue Goal',
    tFactory: 'Builder & Ready Apps',
    tMobile: 'Mobile Agents & Outcomes',
    scanBtn: 'Scan Winning Apps',
    mineBtn: 'Mine Pain Points',
    calcBtn: 'Calculate Revenue Plan',
    buildBtn: 'Generate Real App',
    launchBtn: 'Launch Super Company + Outcome'
  },
  pt: {
    title: 'ANDROMEDA App Factory',
    subtitle: 'Radar global de apps, mineração de fóruns, plano financeiro, builder iOS/Expo, Agentes Móveis e Outcome Engine',
    tRadar: 'Radar Global',
    tForums: 'Dores em Fóruns',
    tRevenue: 'Meta Financeira',
    tFactory: 'Fábrica & Apps',
    tMobile: 'Agentes Móveis & Outcomes',
    scanBtn: 'Escanear Apps',
    mineBtn: 'Buscar Dores',
    calcBtn: 'Calcular Plano',
    buildBtn: 'Gerar App',
    launchBtn: 'Lançar Super Empresa'
  },
  fr: {
    title: 'ANDROMEDA App Factory',
    subtitle: 'Radar mondial d’apps, douleurs forums, architecte financier, builder iOS/Expo, Agents Mobiles et Outcome Engine',
    tRadar: 'Radar Mondial',
    tForums: 'Forums',
    tRevenue: 'Objectif Revenus',
    tFactory: 'Fabrique & Apps',
    tMobile: 'Agents Mobiles & Outcomes',
    scanBtn: 'Scanner les Apps',
    mineBtn: 'Analyser les Forums',
    calcBtn: 'Calculer le Plan',
    buildBtn: 'Générer l’App',
    launchBtn: 'Lancer Super Entreprise'
  },
  de: {
    title: 'ANDROMEDA App Factory',
    subtitle: 'Globales App-Radar, Foren-Analyse, Umsatzziel-Architekt, iOS/Expo-Builder, Mobile Agents & Outcome Engine',
    tRadar: 'Globales Radar',
    tForums: 'Foren-Probleme',
    tRevenue: 'Umsatzziel',
    tFactory: 'App-Fabrik',
    tMobile: 'Mobile Agents & Outcomes',
    scanBtn: 'Apps scannen',
    mineBtn: 'Probleme finden',
    calcBtn: 'Plan berechnen',
    buildBtn: 'App generieren',
    launchBtn: 'Super Company starten'
  },
  zh: {
    title: 'ANDROMEDA 应用工厂',
    subtitle: '全球爆款雷达（美国/欧洲/亚洲/拉美）、论坛痛点挖掘、营收测算、iOS/Expo 生成器、移动端代理与成果引擎',
    tRadar: '全球雷达与套利',
    tForums: '论坛痛点',
    tRevenue: '营收目标',
    tFactory: '应用构建器',
    tMobile: '移动代理与成果',
    scanBtn: '扫描热门应用',
    mineBtn: '挖掘痛点',
    calcBtn: '计算变现方案',
    buildBtn: '生成真实应用',
    launchBtn: '启动超级企业'
  },
  ja: {
    title: 'ANDROMEDA アプリ工場',
    subtitle: '世界トレンドレーダー、フォーラム課題抽出、収益設計、iOS/Expo生成、モバイルエージェント＆成果エンジン',
    tRadar: '世界レーダー',
    tForums: 'フォーラム課題',
    tRevenue: '収益目標',
    tFactory: 'アプリ生成',
    tMobile: 'モバイル＆成果',
    scanBtn: 'アプリをスキャン',
    mineBtn: '課題を抽出',
    calcBtn: '収益計画を作成',
    buildBtn: 'アプリを生成',
    launchBtn: 'スーパー企業起動'
  }
}

export function AndromedaAppFactoryTab({
  onOpenTab
}: {
  onOpenTab?: (tabId: string) => void
}): React.JSX.Element {
  const { lang } = useAndromedaI18n()
  const copy = I18N_COPY[lang] || I18N_COPY.en

  const [subTab, setSubTab] = useState<SubTab>('radar')
  const [statusMsg, setStatusMsg] = useState<string>('')
  const [busy, setBusy] = useState<boolean>(false)

  // Radar state
  const [regions, setRegions] = useState<string[]>(['US', 'ASIA', 'EU'])
  const [excludeGiants, setExcludeGiants] = useState<boolean>(true)
  const [sources, setSources] = useState<IntelSource[]>([])
  const [winners, setWinners] = useState<WinnerApp[]>([])
  const [arbitrageResult, setArbitrageResult] = useState<Record<string, unknown> | null>(null)
  const [importText, setImportText] = useState<string>('')
  const [importSource, setImportSource] = useState<string>('AppMagic Export')

  // Forum miner state
  const [niche, setNiche] = useState<string>('dental clinic booking')
  const [painPoints, setPainPoints] = useState<PainPoint[]>([])

  // Revenue goal state
  const [monthlyGoal, setMonthlyGoal] = useState<string>('5000')
  const [budgetUsd, setBudgetUsd] = useState<string>('500')
  const [targetMarket, setTargetMarket] = useState<string>('US & LATAM')
  const [revPlan, setRevPlan] = useState<Record<string, unknown> | null>(null)

  // Factory / Builder state
  const [appName, setAppName] = useState<string>('')
  const [appStack, setAppStack] = useState<string>('expo_rn')
  const [appDesc, setAppDesc] = useState<string>('')
  const [openApis, setOpenApis] = useState<Array<{ name: string; category: string; auth: string; desc: string }>>([])
  const [apiQuery, setApiQuery] = useState<string>('')
  const [projects, setProjects] = useState<ScaffoldedApp[]>([])
  const [selectedProject, setSelectedProject] = useState<Record<string, unknown> | null>(null)

  // Mobile agents & Outcome Engine
  const [mobileStatus, setMobileStatus] = useState<Record<string, unknown> | null>(null)
  const [outcomes, setOutcomes] = useState<OutcomeItem[]>([])
  const [sprintPlan, setSprintPlan] = useState<Record<string, unknown> | null>(null)
  const [expOutcomeId, setExpOutcomeId] = useState<string>('')
  const [expChannel, setExpChannel] = useState<string>('TikTok Organic')
  const [expHypothesis, setExpHypothesis] = useState<string>('')
  const [expDelta, setExpDelta] = useState<string>('450')
  const [expVerdict, setExpVerdict] = useState<'worked' | 'failed' | 'inconclusive'>('worked')

  const refreshInitial = async (): Promise<void> => {
    try {
      const [srcRes, projRes, apiRes, mobRes, outRes] = await Promise.all([
        bridgeFetch('/app-factory/sources').then((r) => r.json()),
        bridgeFetch('/app-factory/projects').then((r) => r.json()),
        bridgeFetch('/app-factory/public-apis').then((r) => r.json()),
        bridgeFetch('/mobile-agents/status').then((r) => r.json()),
        bridgeFetch('/outcome-engine/outcomes').then((r) => r.json())
      ])
      if (srcRes.ok) setSources(srcRes.sources || [])
      if (projRes.ok) setProjects(projRes.apps || [])
      if (apiRes.ok) setOpenApis(apiRes.apis || [])
      if (mobRes.ok) setMobileStatus(mobRes)
      if (outRes.ok) {
        const list = outRes.outcomes || []
        setOutcomes(list)
        if (!expOutcomeId && list[0]?.id) setExpOutcomeId(list[0].id)
      }
    } catch {
      // ignore initial offline race
    }
  }

  useEffect(() => {
    void refreshInitial()
  }, [])

  const toggleRegion = (r: string): void => {
    setRegions((prev) => (prev.includes(r) ? prev.filter((x) => x !== r) : [...prev, r]))
  }

  const runRadar = async (): Promise<void> => {
    setBusy(true)
    setStatusMsg('Scanning live App Store charts across selected regions...')
    try {
      const res = await bridgeFetch('/app-factory/radar', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ regions, excludeGiants, limitPerCountry: 8, language: lang })
      }).then((r) => r.json())
      if (res.ok) {
        setWinners(res.winners || [])
        setStatusMsg(`Radar complete: ${res.totalWinners} non-giant opportunities found.`)
      } else {
        setStatusMsg(res.error || 'Radar failed')
      }
    } catch (e) {
      setStatusMsg(String(e))
    } finally {
      setBusy(false)
    }
  }

  const runArbitrage = async (w: WinnerApp): Promise<void> => {
    setBusy(true)
    setStatusMsg(`Generating original differentiation blueprint for ${w.translatedName}...`)
    try {
      const res = await bridgeFetch('/app-factory/arbitrage', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          appName: w.translatedName || w.name,
          sourceRegion: w.countryCode,
          targetRegion: w.countryCode === 'CN' || w.countryCode === 'JP' ? 'LATAM' : 'EU',
          category: w.category,
          language: lang
        })
      }).then((r) => r.json())
      if (res.ok) {
        setArbitrageResult(res)
        setAppName(String(res.suggestedOriginalBrand || ''))
        setAppDesc(`Original differentiated alternative to ${w.translatedName} (${w.countryCode} → ${res.targetRegion}).`)
        setStatusMsg(`Blueprint ready for ${res.suggestedOriginalBrand}.`)
      }
    } finally {
      setBusy(false)
    }
  }

  const runImport = async (): Promise<void> => {
    if (!importText.trim()) return
    setBusy(true)
    try {
      const res = await bridgeFetch('/app-factory/import-intel', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ sourceName: importSource, rawText: importText })
      }).then((r) => r.json())
      if (res.ok) {
        setStatusMsg(`Imported ${res.importedCount} indie apps from ${res.source} (${res.giantsFiltered} giants filtered).`)
        setImportText('')
      } else {
        setStatusMsg(res.error || 'Import error')
      }
    } finally {
      setBusy(false)
    }
  }

  const runForumMiner = async (): Promise<void> => {
    setBusy(true)
    setStatusMsg(`Mining profitable pain points for "${niche}"...`)
    try {
      const res = await bridgeFetch('/app-factory/forum-pain-points', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ niche, limit: 10, language: lang })
      }).then((r) => r.json())
      if (res.ok) {
        setPainPoints(res.painPoints || [])
        setStatusMsg(`Found ${res.totalPainPoints} ranked pain points.`)
      } else {
        setStatusMsg(res.error || 'Mining error')
      }
    } finally {
      setBusy(false)
    }
  }

  const runRevenuePlan = async (): Promise<void> => {
    setBusy(true)
    try {
      const res = await bridgeFetch('/app-factory/revenue-plan', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          monthlyGoalUsd: Number(monthlyGoal) || 5000,
          budgetUsd: Number(budgetUsd) || 500,
          targetMarket,
          stack: appStack,
          language: lang
        })
      }).then((r) => r.json())
      if (res.ok) {
        setRevPlan(res)
        setStatusMsg(`Unit economics calculated for $${Number(monthlyGoal).toLocaleString()}/mo target.`)
      } else {
        setStatusMsg(res.error || 'Plan error')
      }
    } finally {
      setBusy(false)
    }
  }

  const runScaffold = async (): Promise<void> => {
    if (!appName.trim()) {
      setStatusMsg('Enter an app name first.')
      return
    }
    setBusy(true)
    try {
      const res = await bridgeFetch('/app-factory/scaffold', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: appName,
          stack: appStack,
          description: appDesc,
          targetMarket,
          monthlyGoalUsd: Number(monthlyGoal) || 5000
        })
      }).then((r) => r.json())
      if (res.ok) {
        setStatusMsg(`Generated '${res.app.slug}' (${res.filesWritten} files).`)
        await refreshInitial()
      } else {
        setStatusMsg(res.error || 'Scaffold failed')
      }
    } finally {
      setBusy(false)
    }
  }

  const viewProject = async (slug: string): Promise<void> => {
    const res = await bridgeFetch(`/app-factory/projects/${encodeURIComponent(slug)}`).then((r) => r.json())
    if (res.ok) setSelectedProject(res)
  }

  const removeProject = async (slug: string): Promise<void> => {
    const res = await bridgeFetch('/app-factory/projects/delete', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ slug })
    }).then((r) => r.json())
    if (res.ok) {
      setSelectedProject(null)
      await refreshInitial()
    }
  }

  const launchSuperCo = async (slug: string): Promise<void> => {
    setBusy(true)
    try {
      const res = await bridgeFetch('/app-factory/launch-super-company', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ slug, language: lang })
      }).then((r) => r.json())
      if (res.ok) {
        setStatusMsg(res.message)
        await refreshInitial()
        if (onOpenTab) onOpenTab('super-company')
      }
    } finally {
      setBusy(false)
    }
  }

  const createQaAndAd = async (slug: string, action: 'plan' | 'ad'): Promise<void> => {
    setBusy(true)
    try {
      const ep = action === 'plan' ? '/mobile-agents/plan' : '/mobile-agents/motion-ad'
      const body = action === 'plan' ? { appSlug: slug, platform: 'android', recordVideo: true } : { appSlug: slug, language: lang }
      const res = await bridgeFetch(ep, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body)
      }).then((r) => r.json())
      if (res.ok) {
        setStatusMsg(action === 'plan' ? `Mobile QA plan saved for ${slug}.` : `Andromeda Motion Studio ad scene saved for ${slug}.`)
      }
    } finally {
      setBusy(false)
    }
  }

  const submitExperiment = async (): Promise<void> => {
    if (!expOutcomeId || !expHypothesis.trim()) return
    setBusy(true)
    try {
      const res = await bridgeFetch('/outcome-engine/experiment', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          outcomeId: expOutcomeId,
          channel: expChannel,
          hypothesis: expHypothesis,
          actionTaken: expHypothesis,
          metricDelta: Number(expDelta) || 0,
          verdict: expVerdict,
          lesson: `${expChannel}: ${expVerdict} (${expDelta})`
        })
      }).then((r) => r.json())
      if (res.ok) {
        setExpHypothesis('')
        setStatusMsg(`Experiment logged & synced to Episodic Memory (${res.memorySynced ? 'OK' : 'local'}).`)
        await refreshInitial()
      }
    } finally {
      setBusy(false)
    }
  }

  const buildNextSprint = async (outcomeId: string): Promise<void> => {
    const res = await bridgeFetch('/outcome-engine/next-sprint', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ outcomeId })
    }).then((r) => r.json())
    if (res.ok) setSprintPlan(res)
  }

  const filteredApis = openApis.filter((a) => !apiQuery.trim() || `${a.name} ${a.category} ${a.desc}`.toLowerCase().includes(apiQuery.toLowerCase()))

  return (
    <div className="space-y-4 text-xs">
      {/* Header */}
      <div className="rounded-xl border border-violet-500/30 bg-gradient-to-r from-violet-500/15 via-cyan-500/10 to-emerald-500/10 p-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <div className="flex items-center gap-2">
              <Smartphone className="size-5 text-violet-300" />
              <h3 className="text-base font-bold text-white">{copy.title}</h3>
              <span className="rounded-full bg-violet-500/20 px-2 py-0.5 text-[10px] font-bold text-violet-200">
                {projects.length} apps · {sources.length} sources
              </span>
            </div>
            <p className="mt-1 text-slate-300">{copy.subtitle}</p>
          </div>
          {statusMsg ? (
            <div className="rounded-lg border border-cyan-400/30 bg-cyan-950/60 px-3 py-1.5 text-[11px] text-cyan-200">
              {statusMsg}
            </div>
          ) : null}
        </div>

        {/* Sub-Navigation */}
        <div className="mt-3 flex flex-wrap gap-1.5">
          {(
            [
              { id: 'radar', label: copy.tRadar, icon: Globe },
              { id: 'forums', label: copy.tForums, icon: MessageSquare },
              { id: 'revenue', label: copy.tRevenue, icon: DollarSign },
              { id: 'factory', label: copy.tFactory, icon: Code2 },
              { id: 'mobile', label: copy.tMobile, icon: Target }
            ] as const
          ).map((t) => {
            const Icon = t.icon
            return (
              <button
                key={t.id}
                type="button"
                onClick={() => setSubTab(t.id)}
                className={`inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1.5 font-semibold transition ${
                  subTab === t.id
                    ? 'border-cyan-400/60 bg-cyan-500/20 text-cyan-200'
                    : 'border-white/10 bg-slate-900/60 text-slate-300 hover:bg-slate-800'
                }`}
              >
                <Icon className="size-3.5" />
                <span>{t.label}</span>
              </button>
            )
          })}
        </div>
      </div>

      {/* 1. RADAR GLOBAL & ARBITRAGE */}
      {subTab === 'radar' ? (
        <div className="space-y-3">
          <div className="rounded-xl border border-white/10 bg-slate-900/60 p-3 space-y-3">
            <div className="flex flex-wrap items-center gap-2">
              {['US', 'EU', 'ASIA', 'CN', 'JP', 'LATAM'].map((r) => (
                <button
                  key={r}
                  type="button"
                  onClick={() => toggleRegion(r)}
                  className={`rounded-full border px-2.5 py-1 font-semibold ${
                    regions.includes(r)
                      ? 'border-emerald-400/60 bg-emerald-500/20 text-emerald-200'
                      : 'border-white/10 bg-slate-950/60 text-slate-400'
                  }`}
                >
                  {r}
                </button>
              ))}
              <label className="ml-2 inline-flex items-center gap-1.5 text-slate-300">
                <input
                  type="checkbox"
                  checked={excludeGiants}
                  onChange={(e) => setExcludeGiants(e.target.checked)}
                />
                Filter mega-publishers
              </label>
              <button
                type="button"
                disabled={busy}
                onClick={() => void runRadar()}
                className="ml-auto inline-flex items-center gap-1.5 rounded-lg bg-cyan-500 px-3 py-1.5 font-bold text-slate-950 hover:bg-cyan-400 disabled:opacity-50"
              >
                <Search className="size-3.5" />
                {copy.scanBtn}
              </button>
            </div>

            {winners.length > 0 ? (
              <div className="grid gap-2 md:grid-cols-2">
                {winners.slice(0, 12).map((w) => (
                  <div key={`${w.countryCode}-${w.name}`} className="rounded-lg border border-white/10 bg-slate-950/70 p-2.5">
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <span className="rounded bg-violet-500/20 px-1.5 py-0.5 text-[10px] font-bold text-violet-200">
                          {w.countryCode} #{w.rank}
                        </span>
                        <span className="ml-1.5 font-bold text-white">{w.translatedName}</span>
                        {w.translatedName !== w.name ? <span className="ml-1 text-[10px] text-slate-400">({w.name})</span> : null}
                        <div className="mt-0.5 text-[11px] text-slate-400">
                          {w.developer} · {w.category} · Score {w.growthScore}/100
                        </div>
                      </div>
                      <button
                        type="button"
                        onClick={() => void runArbitrage(w)}
                        className="shrink-0 rounded bg-emerald-500/20 border border-emerald-400/40 px-2 py-1 text-[10px] font-semibold text-emerald-200 hover:bg-emerald-500/30"
                      >
                        Adapt → {w.arbitrageTarget}
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            ) : null}

            {arbitrageResult ? (
              <div className="rounded-lg border border-emerald-500/35 bg-emerald-950/30 p-3 space-y-1.5">
                <div className="font-bold text-emerald-200">
                  Original Brand: {String(arbitrageResult.suggestedOriginalBrand)} ({String(arbitrageResult.sourceRegion)} → {String(arbitrageResult.targetRegion)})
                </div>
                <pre className="whitespace-pre-wrap text-[11px] text-slate-200">{String(arbitrageResult.blueprint || '')}</pre>
                <button
                  type="button"
                  onClick={() => setSubTab('factory')}
                  className="rounded bg-emerald-500 px-2.5 py-1 text-[11px] font-bold text-slate-950"
                >
                  Open in App Builder →
                </button>
              </div>
            ) : null}
          </div>

          {/* Sources Directory + CSV/JSON Importer */}
          <div className="grid gap-3 md:grid-cols-2">
            <div className="rounded-xl border border-white/10 bg-slate-900/60 p-3">
              <div className="font-bold text-white mb-2">Market Intelligence Sources ({sources.length})</div>
              <div className="max-h-56 overflow-auto space-y-1 pr-1">
                {sources.map((s) => (
                  <div key={s.id} className="flex items-center justify-between gap-2 rounded bg-slate-950/60 px-2 py-1.5">
                    <div>
                      <span className="font-semibold text-slate-100">{s.name}</span>
                      <span className="ml-1.5 text-[10px] text-slate-400">{s.tier}</span>
                    </div>
                    <span className="rounded bg-white/10 px-1.5 py-0.5 text-[10px] text-cyan-200">{s.accessMode}</span>
                  </div>
                ))}
              </div>
            </div>

            <div className="rounded-xl border border-white/10 bg-slate-900/60 p-3 space-y-2">
              <div className="flex items-center gap-1.5 font-bold text-white">
                <Upload className="size-3.5 text-cyan-300" />
                Import CSV/JSON Export (Paid/Enterprise Tools)
              </div>
              <input
                value={importSource}
                onChange={(e) => setImportSource(e.target.value)}
                placeholder="Source name (e.g., Sensor Tower, Diandian, Qimai)"
                className="w-full rounded border border-white/10 bg-slate-950 px-2 py-1 text-white"
              />
              <textarea
                value={importText}
                onChange={(e) => setImportText(e.target.value)}
                rows={4}
                placeholder="name,developer,country,category,revenue,downloads"
                className="w-full rounded border border-white/10 bg-slate-950 px-2 py-1 font-mono text-[11px] text-white"
              />
              <button
                type="button"
                disabled={busy}
                onClick={() => void runImport()}
                className="rounded bg-violet-500 px-3 py-1 font-bold text-white hover:bg-violet-400"
              >
                Import & Filter Giants
              </button>
            </div>
          </div>
        </div>
      ) : null}

      {/* 2. FORUM PAIN POINTS */}
      {subTab === 'forums' ? (
        <div className="rounded-xl border border-white/10 bg-slate-900/60 p-3 space-y-3">
          <div className="flex flex-wrap gap-2">
            <input
              value={niche}
              onChange={(e) => setNiche(e.target.value)}
              placeholder="Niche (e.g., dental clinics, freelancer invoices, pet care)"
              className="flex-1 min-w-[220px] rounded-lg border border-white/10 bg-slate-950 px-3 py-1.5 text-white"
            />
            <button
              type="button"
              disabled={busy}
              onClick={() => void runForumMiner()}
              className="rounded-lg bg-cyan-500 px-3 py-1.5 font-bold text-slate-950 hover:bg-cyan-400"
            >
              {copy.mineBtn}
            </button>
          </div>
          <div className="space-y-2">
            {painPoints.map((pp, i) => (
              <div key={i} className="rounded-lg border border-white/10 bg-slate-950/70 p-2.5 flex flex-wrap items-start justify-between gap-2">
                <div className="flex-1 min-w-[200px]">
                  <span className="rounded bg-cyan-500/20 px-1.5 py-0.5 text-[10px] font-bold text-cyan-200">{pp.platform}</span>
                  <span className="ml-2 rounded bg-emerald-500/20 px-1.5 py-0.5 text-[10px] font-bold text-emerald-200">
                    Profitability {pp.profitabilityScore}/100
                  </span>
                  <div className="mt-1 font-semibold text-white">{pp.translatedTitle}</div>
                  <div className="mt-0.5 text-[11px] text-slate-400">{pp.appConcept}</div>
                </div>
                <button
                  type="button"
                  onClick={() => {
                    setAppName(pp.title.split(' ').slice(0, 2).join('') + 'App')
                    setAppDesc(pp.appConcept)
                    setSubTab('factory')
                  }}
                  className="rounded bg-violet-500/25 border border-violet-400/40 px-2.5 py-1 text-[11px] font-semibold text-violet-200"
                >
                  Turn into App →
                </button>
              </div>
            ))}
          </div>
        </div>
      ) : null}

      {/* 3. REVENUE GOAL ARCHITECT */}
      {subTab === 'revenue' ? (
        <div className="rounded-xl border border-white/10 bg-slate-900/60 p-3 space-y-3">
          <div className="grid gap-2 md:grid-cols-4">
            <input value={monthlyGoal} onChange={(e) => setMonthlyGoal(e.target.value)} placeholder="Monthly goal USD" className="rounded border border-white/10 bg-slate-950 px-2.5 py-1.5 text-white" />
            <input value={budgetUsd} onChange={(e) => setBudgetUsd(e.target.value)} placeholder="Budget USD" className="rounded border border-white/10 bg-slate-950 px-2.5 py-1.5 text-white" />
            <input value={targetMarket} onChange={(e) => setTargetMarket(e.target.value)} placeholder="Target market" className="rounded border border-white/10 bg-slate-950 px-2.5 py-1.5 text-white" />
            <button type="button" disabled={busy} onClick={() => void runRevenuePlan()} className="rounded bg-emerald-500 px-3 py-1.5 font-bold text-slate-950 hover:bg-emerald-400">
              {copy.calcBtn}
            </button>
          </div>
          {revPlan ? (
            <div className="space-y-3">
              <div className="grid gap-2 sm:grid-cols-4">
                {Object.entries((revPlan.unitEconomics as Record<string, unknown>) || {})
                  .slice(0, 8)
                  .map(([k, v]) => (
                    <div key={k} className="rounded-lg border border-white/10 bg-slate-950/70 p-2">
                      <div className="text-[10px] text-slate-400">{k}</div>
                      <div className="font-bold text-cyan-200">{String(v)}</div>
                    </div>
                  ))}
              </div>
              <div className="grid gap-2 md:grid-cols-3">
                {((revPlan.recommendedApps as Array<Record<string, unknown>>) || []).map((c) => (
                  <div key={String(c.rank)} className="rounded-lg border border-violet-500/30 bg-slate-950/70 p-3 space-y-1.5">
                    <div className="font-bold text-white">#{String(c.rank)} {String(c.name)}</div>
                    <div className="text-[11px] text-emerald-300">${String(c.priceMonthlyUsd)}/mo · {String(c.payingUsersNeeded)} paying users</div>
                    <div className="text-[11px] text-slate-300">{String(c.whyItWins)}</div>
                    <button
                      type="button"
                      onClick={() => {
                        setAppName(String(c.name))
                        setAppStack(String(c.stack))
                        setAppDesc(String(c.whyItWins))
                        setSubTab('factory')
                      }}
                      className="rounded bg-cyan-500/20 border border-cyan-400/40 px-2 py-1 text-[10px] font-semibold text-cyan-200"
                    >
                      Scaffold This App
                    </button>
                  </div>
                ))}
              </div>
            </div>
          ) : null}
        </div>
      ) : null}

      {/* 4. APP FACTORY BUILDER & READY APPS */}
      {subTab === 'factory' ? (
        <div className="space-y-3">
          <div className="rounded-xl border border-white/10 bg-slate-900/60 p-3 space-y-2">
            <div className="font-bold text-white flex items-center gap-1.5">
              <Sparkles className="size-3.5 text-cyan-300" />
              Scaffold New Original App Project
            </div>
            <div className="grid gap-2 md:grid-cols-3">
              <input value={appName} onChange={(e) => setAppName(e.target.value)} placeholder="App name (e.g., FinPulse Latam)" className="rounded border border-white/10 bg-slate-950 px-2.5 py-1.5 text-white" />
              <select value={appStack} onChange={(e) => setAppStack(e.target.value)} className="rounded border border-white/10 bg-slate-950 px-2.5 py-1.5 text-white">
                <option value="expo_rn">Expo React Native (iOS + Android + Web)</option>
                <option value="andromeda_ios_native">Andromeda iOS Native Builder (Swift/SwiftUI)</option>
                <option value="flutter">Flutter (iOS + Android)</option>
                <option value="pwa_web">PWA Installable Web App</option>
              </select>
              <button type="button" disabled={busy} onClick={() => void runScaffold()} className="rounded bg-emerald-500 px-3 py-1.5 font-bold text-slate-950 hover:bg-emerald-400">
                {copy.buildBtn}
              </button>
            </div>
            <input value={appDesc} onChange={(e) => setAppDesc(e.target.value)} placeholder="Value proposition & target audience..." className="w-full rounded border border-white/10 bg-slate-950 px-2.5 py-1.5 text-white" />
          </div>

          <div className="grid gap-2 md:grid-cols-2 lg:grid-cols-3">
            {projects.map((p) => (
              <div key={p.slug} className="rounded-xl border border-white/10 bg-slate-950/70 p-3 space-y-2">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <div className="font-bold text-white">{p.name}</div>
                    <div className="text-[10px] text-cyan-300">{p.stack} · {p.files.length} files · ${p.monthlyGoalUsd.toLocaleString()}/mo goal</div>
                  </div>
                  <button type="button" onClick={() => void removeProject(p.slug)} className="text-slate-500 hover:text-rose-400" title="Delete">
                    <Trash2 className="size-3.5" />
                  </button>
                </div>
                <p className="text-[11px] text-slate-400 line-clamp-2">{p.description}</p>
                <div className="flex flex-wrap gap-1.5">
                  <button type="button" onClick={() => void viewProject(p.slug)} className="rounded border border-white/15 bg-slate-900 px-2 py-1 text-[10px] text-slate-200">
                    Inspect Files
                  </button>
                  <button type="button" onClick={() => void createQaAndAd(p.slug, 'plan')} className="rounded border border-cyan-500/35 bg-cyan-500/10 px-2 py-1 text-[10px] text-cyan-200">
                    QA Plan
                  </button>
                  <button type="button" onClick={() => void createQaAndAd(p.slug, 'ad')} className="inline-flex items-center gap-1 rounded border border-violet-500/35 bg-violet-500/10 px-2 py-1 text-[10px] text-violet-200">
                    <Film className="size-3" /> Ad
                  </button>
                  <button type="button" onClick={() => void launchSuperCo(p.slug)} className="inline-flex items-center gap-1 rounded bg-emerald-500/20 border border-emerald-400/40 px-2 py-1 text-[10px] font-semibold text-emerald-200">
                    <Rocket className="size-3" /> {copy.launchBtn}
                  </button>
                </div>
              </div>
            ))}
          </div>

          {selectedProject ? (
            <div className="rounded-xl border border-cyan-500/30 bg-slate-950/90 p-3 space-y-2">
              <div className="font-bold text-cyan-200">
                Files in {(selectedProject.app as ScaffoldedApp)?.slug} ({(selectedProject.app as ScaffoldedApp)?.projectDir})
              </div>
              <div className="max-h-60 overflow-auto space-y-2">
                {Object.entries((selectedProject.filePreviews as Record<string, string>) || {}).map(([rel, content]) => (
                  <details key={rel} className="rounded border border-white/10 bg-slate-900/70 p-2">
                    <summary className="cursor-pointer font-mono text-[11px] text-white">{rel}</summary>
                    <pre className="mt-1.5 overflow-x-auto text-[10.5px] text-slate-300">{content}</pre>
                  </details>
                ))}
              </div>
            </div>
          ) : null}

          <div className="rounded-xl border border-white/10 bg-slate-900/60 p-3 space-y-2">
            <div className="flex items-center justify-between gap-2">
              <span className="font-bold text-white">Andromeda Open APIs Directory ({filteredApis.length})</span>
              <input value={apiQuery} onChange={(e) => setApiQuery(e.target.value)} placeholder="Filter APIs..." className="rounded border border-white/10 bg-slate-950 px-2 py-1 text-[11px] text-white" />
            </div>
            <div className="grid gap-1.5 sm:grid-cols-2 lg:grid-cols-3 max-h-48 overflow-auto">
              {filteredApis.slice(0, 18).map((a) => (
                <div key={a.name} className="rounded bg-slate-950/70 px-2 py-1.5">
                  <div className="font-semibold text-cyan-200">{a.name} <span className="text-[10px] text-slate-400">({a.auth})</span></div>
                  <div className="text-[10px] text-slate-400 truncate">{a.desc}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      ) : null}

      {/* 5. MOBILE AGENTS & OUTCOME ENGINE */}
      {subTab === 'mobile' ? (
        <div className="space-y-3">
          <div className="rounded-xl border border-white/10 bg-slate-900/60 p-3 flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <Bot className="size-4 text-cyan-300" />
              <span className="font-bold text-white">Andromeda Mobile Agents & Motion Studio</span>
            </div>
            <div className="flex flex-wrap gap-1.5 text-[10px]">
              {Object.entries(((mobileStatus?.capabilities as Record<string, unknown>) || {})).map(([k, v]) =>
                typeof v === 'boolean' ? (
                  <span key={k} className={`rounded px-2 py-0.5 font-semibold ${v ? 'bg-emerald-500/20 text-emerald-200' : 'bg-slate-800 text-slate-400'}`}>
                    {k}: {v ? 'READY' : 'OFF'}
                  </span>
                ) : null
              )}
            </div>
          </div>

          <div className="rounded-xl border border-white/10 bg-slate-900/60 p-3 space-y-3">
            <div className="flex items-center gap-2 font-bold text-white">
              <BarChart3 className="size-4 text-emerald-300" />
              Andromeda Outcome Engine ({outcomes.length} active goals)
            </div>
            <div className="grid gap-2 md:grid-cols-2">
              {outcomes.map((o) => (
                <div key={o.id} className="rounded-lg border border-white/10 bg-slate-950/70 p-3 space-y-2">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-bold text-white">{o.title}</span>
                    <span className="rounded bg-emerald-500/20 px-1.5 py-0.5 text-[10px] font-bold text-emerald-200">
                      {o.progressPct}%
                    </span>
                  </div>
                  <div className="h-2 w-full rounded bg-slate-800 overflow-hidden">
                    <div className="h-full bg-emerald-400" style={{ width: `${o.progressPct}%` }} />
                  </div>
                  <div className="text-[11px] text-slate-400">
                    ${o.currentValue.toLocaleString()} / ${o.targetValue.toLocaleString()} {o.unit} · {o.workedCount || 0} worked · {o.failedCount || 0} failed
                  </div>
                  <button
                    type="button"
                    onClick={() => void buildNextSprint(o.id)}
                    className="rounded border border-cyan-400/40 bg-cyan-500/15 px-2.5 py-1 text-[10px] font-semibold text-cyan-200"
                  >
                    Plan Next Sprint from Memory
                  </button>
                </div>
              ))}
            </div>

            {sprintPlan ? (
              <div className="rounded-lg border border-cyan-500/30 bg-cyan-950/30 p-3 space-y-1">
                <div className="font-bold text-cyan-200">Week {String(sprintPlan.nextWeek)} Sprint — {String(sprintPlan.title)}</div>
                {((sprintPlan.proposedExperiments as string[]) || []).map((x, i) => (
                  <div key={i} className="text-[11px] text-slate-200 flex items-center gap-1.5">
                    <CheckCircle2 className="size-3 text-emerald-400 shrink-0" /> {x}
                  </div>
                ))}
              </div>
            ) : null}

            <div className="grid gap-2 md:grid-cols-5 pt-2 border-t border-white/10">
              <select value={expOutcomeId} onChange={(e) => setExpOutcomeId(e.target.value)} className="rounded border border-white/10 bg-slate-950 px-2 py-1 text-white">
                {outcomes.map((o) => (
                  <option key={o.id} value={o.id}>{o.title}</option>
                ))}
              </select>
              <input value={expChannel} onChange={(e) => setExpChannel(e.target.value)} placeholder="Channel" className="rounded border border-white/10 bg-slate-950 px-2 py-1 text-white" />
              <input value={expHypothesis} onChange={(e) => setExpHypothesis(e.target.value)} placeholder="Experiment / lesson..." className="rounded border border-white/10 bg-slate-950 px-2 py-1 text-white" />
              <select value={expVerdict} onChange={(e) => setExpVerdict(e.target.value as 'worked' | 'failed' | 'inconclusive')} className="rounded border border-white/10 bg-slate-950 px-2 py-1 text-white">
                <option value="worked">worked</option>
                <option value="failed">failed</option>
                <option value="inconclusive">inconclusive</option>
              </select>
              <div className="flex gap-1">
                <input value={expDelta} onChange={(e) => setExpDelta(e.target.value)} placeholder="+USD" className="w-20 rounded border border-white/10 bg-slate-950 px-2 py-1 text-white" />
                <button type="button" onClick={() => void submitExperiment()} className="flex-1 rounded bg-emerald-500 px-2 py-1 font-bold text-slate-950">Log</button>
              </div>
            </div>
          </div>
        </div>
      ) : null}
    </div>
  )
}
