import React, { useEffect, useState } from 'react'
import {
  BarChart3,
  Bot,
  Check,
  CheckCircle2,
  Code2,
  Copy,
  DollarSign,
  Film,
  Globe,
  Loader2,
  MessageSquare,
  Play,
  Plus,
  Rocket,
  Search,
  Smartphone,
  Sparkles,
  Target,
  Trash2,
  Upload,
  X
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
  importedFrom?: string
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

interface QaPlanResult {
  appSlug: string
  platform: string
  recordVideo?: boolean
  goal?: string
  steps?: Array<{ step?: number; action?: string; target?: string; assertion?: string; expected?: string }>
  planPath?: string
  runResult?: {
    ok?: boolean
    executionMode?: string
    connectedDevices?: number
    passedSteps?: number
    totalSteps?: number
    stepResults?: Array<{ step?: number; action?: string; status?: string; assert?: string; latencyMs?: number }>
    reportPath?: string
    note?: string
    error?: string
  } | null
}

interface MotionAdResult {
  appSlug: string
  studio?: string
  scenePath?: string
  scene?: {
    appName?: string
    fps?: number
    durationSeconds?: number
    aspectRatio?: string
    hook?: string
    narration?: string
    scenes?: Array<{ id?: string; frames?: string; visual?: string; copy?: string }>
  }
  videoRender?: {
    ok?: boolean
    videoPath?: string
    path?: string
    outputPath?: string
    error?: string
  } | null
}

interface SynthResult {
  ok?: boolean
  capturedCount?: number
  redactedCount?: number
  endpoints?: Array<{ method?: string; url?: string; path?: string; status?: number }>
  code?: string
  language?: string
  error?: string
}

interface CopyPack {
  title: string
  subtitle: string
  appsWord: string
  sourcesWord: string
  tRadar: string
  tForums: string
  tRevenue: string
  tFactory: string
  tMobile: string
  filterGiants: string
  scanBtn: string
  adaptBtn: string
  origBrandLabel: string
  openBuilderBtn: string
  sourcesTitle: string
  importTitle: string
  importSourcePh: string
  importBtn: string
  nichePh: string
  mineBtn: string
  profLabel: string
  turnAppBtn: string
  monthlyGoalPh: string
  budgetPh: string
  marketPh: string
  calcBtn: string
  payingUsers: string
  scaffoldThisBtn: string
  scaffoldTitle: string
  appNamePh: string
  appDescPh: string
  buildBtn: string
  stackExpo: string
  stackIos: string
  stackFlutter: string
  stackPwa: string
  filesWord: string
  goalWord: string
  inspectBtn: string
  qaPlanBtn: string
  runQaBtn: string
  adBtn: string
  renderMp4Btn: string
  launchBtn: string
  deleteTitle: string
  closeBtn: string
  filesInLabel: string
  synthTitle: string
  synthSubtitle: string
  synthUrlPh: string
  synthBtn: string
  copyBtn: string
  copiedBtn: string
  openApisTitle: string
  filterApisPh: string
  mobileTitle: string
  registerMcpBtn: string
  mcpPh: string
  outcomeTitle: string
  activeGoals: string
  createOutcomeTitle: string
  outcomeTitlePh: string
  outcomeTargetPh: string
  createOutcomeBtn: string
  workedWord: string
  failedWord: string
  recentExps: string
  nextSprintBtn: string
  weekWord: string
  channelPh: string
  expPh: string
  verdictWorked: string
  verdictFailed: string
  verdictInconclusive: string
  logBtn: string
  msgScanning: string
  msgRadarDone: string
  msgEnterAppName: string
  msgLaunching: string
  msgQaSaved: string
  msgQaRan: string
  msgAdSaved: string
  msgAdRendered: string
  msgImported: string
  msgExpLogged: string
  msgOutcomeCreated: string
  msgOutcomeDeleted: string
  msgProjectDeleted: string
  msgSynthesizing: string
  msgSynthDone: string
  msgMcpSaved: string
  econLabels: Record<string, string>
}

const ES_COPY: CopyPack = {
  title: 'ANDROMEDA App Factory · Creación de Apps',
  subtitle:
    'Radar global (EE. UU. / Europa / Asia / LATAM), minería de foros, arquitecto financiero, Andromeda iOS Native & Expo, Agentes Móviles y Motor de Resultados',
  appsWord: 'apps',
  sourcesWord: 'fuentes',
  tRadar: 'Radar Global & Arbitraje',
  tForums: 'Dolores en Foros',
  tRevenue: 'Meta de Ganancias',
  tFactory: 'Fábrica & Apps Listas',
  tMobile: 'Agentes Móviles & Resultados',
  filterGiants: 'Filtrar mega-publicadores',
  scanBtn: 'Escanear Apps Ganadoras',
  adaptBtn: 'Adaptar',
  origBrandLabel: 'Marca Original Sugerida',
  openBuilderBtn: 'Abrir en Constructor de Apps',
  sourcesTitle: 'Fuentes de Inteligencia de Mercado',
  importTitle: 'Importar Exportación CSV/JSON (Herramientas de Pago)',
  importSourcePh: 'Fuente (ej. Sensor Tower, Diandian, Qimai)',
  importBtn: 'Importar y Filtrar Gigantes',
  nichePh: 'Nicho (ej. clínicas dentales, facturas freelancers, mascotas)',
  mineBtn: 'Buscar Dolores Rentables',
  profLabel: 'Rentabilidad',
  turnAppBtn: 'Convertir en App',
  monthlyGoalPh: 'Meta mensual USD',
  budgetPh: 'Presupuesto USD',
  marketPh: 'Mercado objetivo',
  calcBtn: 'Calcular Plan Financiero',
  payingUsers: 'usuarios de pago',
  scaffoldThisBtn: 'Generar esta App',
  scaffoldTitle: 'Crear Nuevo Proyecto de App Original',
  appNamePh: 'Nombre de la app (ej. FinPulse Latam)',
  appDescPh: 'Propuesta de valor y público objetivo...',
  buildBtn: 'Generar App Real',
  stackExpo: 'Expo React Native (iOS + Android + Web)',
  stackIos: 'Andromeda iOS Nativo (Swift/SwiftUI)',
  stackFlutter: 'Flutter (iOS + Android)',
  stackPwa: 'PWA Web Instalable',
  filesWord: 'archivos',
  goalWord: 'meta/mes',
  inspectBtn: 'Ver Archivos',
  qaPlanBtn: 'Plan QA',
  runQaBtn: 'Ejecutar QA Ahora',
  adBtn: 'Anuncio',
  renderMp4Btn: 'Renderizar MP4 Real',
  launchBtn: 'Lanzar Super Empresa + Outcome',
  deleteTitle: 'Eliminar',
  closeBtn: 'Cerrar',
  filesInLabel: 'Archivos en',
  synthTitle: 'Andromeda API Synthesizer',
  synthSubtitle: 'Convierte sitios o APIs públicas en clientes tipados (TypeScript / Python / MCP) ocultando secretos.',
  synthUrlPh: 'https://api.example.com/v1/items (una URL por línea)',
  synthBtn: 'Sintetizar Cliente API',
  copyBtn: 'Copiar',
  copiedBtn: 'Copiado',
  openApisTitle: 'Directorio de APIs Abiertas',
  filterApisPh: 'Filtrar APIs...',
  mobileTitle: 'Agentes Móviles & Motion Studio',
  registerMcpBtn: 'Conectar MCP Móvil',
  mcpPh: 'https://tu-mcp-movil.com/mcp',
  outcomeTitle: 'Motor de Resultados Andromeda',
  activeGoals: 'metas activas',
  createOutcomeTitle: 'Crear Nueva Meta de Resultado',
  outcomeTitlePh: 'Título (ej. PulseHabits — $3,000/mes MRR)',
  outcomeTargetPh: 'Meta USD',
  createOutcomeBtn: 'Crear Meta',
  workedWord: 'funcionó',
  failedWord: 'falló',
  recentExps: 'Últimos experimentos',
  nextSprintBtn: 'Planear Siguiente Sprint desde Memoria',
  weekWord: 'Semana',
  channelPh: 'Canal (ej. TikTok Orgánico)',
  expPh: 'Experimento / aprendizaje...',
  verdictWorked: 'funcionó',
  verdictFailed: 'falló',
  verdictInconclusive: 'inconcluso',
  logBtn: 'Registrar',
  msgScanning: 'Escaneando rankings reales del App Store en las regiones seleccionadas...',
  msgRadarDone: 'Radar completado:',
  msgEnterAppName: 'Ingresa primero el nombre de la app.',
  msgLaunching: 'Lanzando Super Empresa y objetivo en el Motor de Resultados...',
  msgQaSaved: 'Plan QA móvil creado para',
  msgQaRan: 'Ejecución QA completada para',
  msgAdSaved: 'Storyboard de Andromeda Motion Studio creado para',
  msgAdRendered: 'Video MP4 procesado para',
  msgImported: 'Importadas',
  msgExpLogged: 'Experimento registrado y sincronizado en Memoria Episódica.',
  msgOutcomeCreated: 'Nueva meta creada:',
  msgOutcomeDeleted: 'Meta eliminada:',
  msgProjectDeleted: 'Proyecto eliminado:',
  msgSynthesizing: 'Capturando y sintetizando cliente API seguro...',
  msgSynthDone: 'Cliente API sintetizado:',
  msgMcpSaved: 'Endpoint MCP móvil registrado.',
  econLabels: {
    monthlyGoalUsd: 'Meta Mensual (USD)',
    annualGoalUsd: 'Meta Anual (USD)',
    recommendedPriceMonthlyUsd: 'Precio Recomendado/mes',
    payingUsersNeeded: 'Usuarios de Pago',
    freeUsersNeeded: 'Usuarios Gratuitos',
    conversionRatePct: 'Conversión (%)',
    budgetUsd: 'Presupuesto Inicial (USD)',
    estimatedMonthsToGoal: 'Meses Estimados',
    targetMonthlyDownloads: 'Descargas/mes',
    cacTargetUsd: 'CAC Objetivo (USD)',
    ltvEstimatedUsd: 'LTV Estimado (USD)',
    arpuUsd: 'ARPU (USD)'
  }
}

const EN_COPY: CopyPack = {
  title: 'ANDROMEDA App Factory',
  subtitle:
    'Global winning-app radar (US / EU / Asia / LATAM), forum pain-point mining, revenue architect, Andromeda iOS Native & Expo builder, Mobile Agents & Outcome Engine',
  appsWord: 'apps',
  sourcesWord: 'sources',
  tRadar: 'Global Radar & Arbitrage',
  tForums: 'Forum Pain Points',
  tRevenue: 'Revenue Goal',
  tFactory: 'Builder & Ready Apps',
  tMobile: 'Mobile Agents & Outcomes',
  filterGiants: 'Filter mega-publishers',
  scanBtn: 'Scan Winning Apps',
  adaptBtn: 'Adapt',
  origBrandLabel: 'Suggested Original Brand',
  openBuilderBtn: 'Open in App Builder',
  sourcesTitle: 'Market Intelligence Sources',
  importTitle: 'Import CSV/JSON Export (Paid/Enterprise Tools)',
  importSourcePh: 'Source name (e.g., Sensor Tower, Diandian, Qimai)',
  importBtn: 'Import & Filter Giants',
  nichePh: 'Niche (e.g., dental clinics, freelancer invoices, pet care)',
  mineBtn: 'Mine Pain Points',
  profLabel: 'Profitability',
  turnAppBtn: 'Turn into App',
  monthlyGoalPh: 'Monthly goal USD',
  budgetPh: 'Budget USD',
  marketPh: 'Target market',
  calcBtn: 'Calculate Revenue Plan',
  payingUsers: 'paying users',
  scaffoldThisBtn: 'Scaffold This App',
  scaffoldTitle: 'Scaffold New Original App Project',
  appNamePh: 'App name (e.g., FinPulse Latam)',
  appDescPh: 'Value proposition & target audience...',
  buildBtn: 'Generate Real App',
  stackExpo: 'Expo React Native (iOS + Android + Web)',
  stackIos: 'Andromeda iOS Native Builder (Swift/SwiftUI)',
  stackFlutter: 'Flutter (iOS + Android)',
  stackPwa: 'Installable PWA Web App',
  filesWord: 'files',
  goalWord: 'mo goal',
  inspectBtn: 'Inspect Files',
  qaPlanBtn: 'QA Plan',
  runQaBtn: 'Run QA Now',
  adBtn: 'Ad',
  renderMp4Btn: 'Render Real MP4',
  launchBtn: 'Launch Super Company + Outcome',
  deleteTitle: 'Delete',
  closeBtn: 'Close',
  filesInLabel: 'Files in',
  synthTitle: 'Andromeda API Synthesizer',
  synthSubtitle: 'Turn public websites or JSON APIs into typed clients (TypeScript / Python / MCP) with secret redaction.',
  synthUrlPh: 'https://api.example.com/v1/items (one URL per line)',
  synthBtn: 'Synthesize API Client',
  copyBtn: 'Copy',
  copiedBtn: 'Copied',
  openApisTitle: 'Andromeda Open APIs Directory',
  filterApisPh: 'Filter APIs...',
  mobileTitle: 'Andromeda Mobile Agents & Motion Studio',
  registerMcpBtn: 'Connect Mobile MCP',
  mcpPh: 'https://your-mobile-mcp.com/mcp',
  outcomeTitle: 'Andromeda Outcome Engine',
  activeGoals: 'active goals',
  createOutcomeTitle: 'Create New Outcome Goal',
  outcomeTitlePh: 'Title (e.g., PulseHabits — $3,000/mo MRR)',
  outcomeTargetPh: 'Goal USD',
  createOutcomeBtn: 'Create Goal',
  workedWord: 'worked',
  failedWord: 'failed',
  recentExps: 'Recent experiments',
  nextSprintBtn: 'Plan Next Sprint from Memory',
  weekWord: 'Week',
  channelPh: 'Channel (e.g., TikTok Organic)',
  expPh: 'Experiment / lesson...',
  verdictWorked: 'worked',
  verdictFailed: 'failed',
  verdictInconclusive: 'inconclusive',
  logBtn: 'Log',
  msgScanning: 'Scanning live App Store charts across selected regions...',
  msgRadarDone: 'Radar complete:',
  msgEnterAppName: 'Enter an app name first.',
  msgLaunching: 'Launching Super Company + Outcome Engine target...',
  msgQaSaved: 'Mobile QA plan created for',
  msgQaRan: 'QA run completed for',
  msgAdSaved: 'Andromeda Motion Studio ad scene created for',
  msgAdRendered: 'MP4 video processed for',
  msgImported: 'Imported',
  msgExpLogged: 'Experiment logged & synced to Episodic Memory.',
  msgOutcomeCreated: 'New goal created:',
  msgOutcomeDeleted: 'Goal deleted:',
  msgProjectDeleted: 'Project deleted:',
  msgSynthesizing: 'Capturing & synthesizing redacted API client...',
  msgSynthDone: 'API client synthesized:',
  msgMcpSaved: 'Mobile MCP endpoint registered.',
  econLabels: {
    monthlyGoalUsd: 'Monthly Goal (USD)',
    annualGoalUsd: 'Annual Goal (USD)',
    recommendedPriceMonthlyUsd: 'Recommended Price/mo',
    payingUsersNeeded: 'Paying Users',
    freeUsersNeeded: 'Free Users',
    conversionRatePct: 'Conversion (%)',
    budgetUsd: 'Initial Budget (USD)',
    estimatedMonthsToGoal: 'Est. Months to Goal',
    targetMonthlyDownloads: 'Downloads/mo',
    cacTargetUsd: 'Target CAC (USD)',
    ltvEstimatedUsd: 'Estimated LTV (USD)',
    arpuUsd: 'ARPU (USD)'
  }
}

const I18N_COPY: Record<string, CopyPack> = {
  es: ES_COPY,
  en: EN_COPY,
  pt: {
    ...EN_COPY,
    title: 'ANDROMEDA App Factory · Criação de Apps',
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
    launchBtn: 'Lançar Super Empresa + Outcome',
    inspectBtn: 'Ver Arquivos',
    adBtn: 'Anúncio',
    deleteTitle: 'Excluir'
  },
  fr: {
    ...EN_COPY,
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
    launchBtn: 'Lancer Super Entreprise',
    inspectBtn: 'Voir Fichiers',
    adBtn: 'Pub',
    deleteTitle: 'Supprimer'
  },
  de: {
    ...EN_COPY,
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
    launchBtn: 'Super Company starten',
    inspectBtn: 'Dateien',
    adBtn: 'Anzeige',
    deleteTitle: 'Löschen'
  },
  zh: {
    ...EN_COPY,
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
    launchBtn: '启动超级企业',
    inspectBtn: '查看文件',
    adBtn: '广告',
    deleteTitle: '删除'
  },
  ja: {
    ...EN_COPY,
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
    launchBtn: 'スーパー企業起動',
    inspectBtn: 'ファイル',
    adBtn: '広告',
    deleteTitle: '削除'
  }
}

export function AndromedaAppFactoryTab({
  onOpenTab,
  onLaunchSuperCompanyJob
}: {
  onOpenTab?: (tabId: string) => void
  onLaunchSuperCompanyJob?: (info: { jobId: string; companyName: string; goal: string }) => void
}): React.JSX.Element {
  const { lang } = useAndromedaI18n()
  const copy = I18N_COPY[lang] || I18N_COPY.es

  const [subTab, setSubTab] = useState<SubTab>('radar')
  const [statusMsg, setStatusMsg] = useState<string>('')
  const [statusTone, setStatusTone] = useState<'info' | 'ok' | 'err'>('info')
  const [busy, setBusy] = useState<boolean>(false)
  const [busyAction, setBusyAction] = useState<string>('')

  // Radar state
  const [regions, setRegions] = useState<string[]>(['US', 'ASIA', 'EU'])
  const [excludeGiants, setExcludeGiants] = useState<boolean>(true)
  const [sources, setSources] = useState<IntelSource[]>([])
  const [winners, setWinners] = useState<WinnerApp[]>([])
  const [arbitrageResult, setArbitrageResult] = useState<Record<string, unknown> | null>(null)
  const [importText, setImportText] = useState<string>('')
  const [importSource, setImportSource] = useState<string>('AppMagic Export')

  // Forum miner state
  const [niche, setNiche] = useState<string>(lang === 'en' ? 'dental clinic booking' : 'reservas clínicas dentales')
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
  const [qaPanel, setQaPanel] = useState<QaPlanResult | null>(null)
  const [adPanel, setAdPanel] = useState<MotionAdResult | null>(null)
  const [lastLaunch, setLastLaunch] = useState<{ jobId: string; companyName: string; message: string } | null>(null)

  // API Synthesizer state
  const [synthUrls, setSynthUrls] = useState<string>('https://itunes.apple.com/us/rss/topfreeapplications/limit=5/json')
  const [synthLang, setSynthLang] = useState<'typescript' | 'python' | 'mcp'>('typescript')
  const [synthResult, setSynthResult] = useState<SynthResult | null>(null)
  const [copiedCode, setCopiedCode] = useState<boolean>(false)

  // Mobile agents & Outcome Engine
  const [mobileStatus, setMobileStatus] = useState<Record<string, unknown> | null>(null)
  const [mcpEndpoint, setMcpEndpoint] = useState<string>('')
  const [outcomes, setOutcomes] = useState<OutcomeItem[]>([])
  const [sprintPlan, setSprintPlan] = useState<Record<string, unknown> | null>(null)
  const [newOutcomeApp, setNewOutcomeApp] = useState<string>('')
  const [newOutcomeTitle, setNewOutcomeTitle] = useState<string>('')
  const [newOutcomeTarget, setNewOutcomeTarget] = useState<string>('5000')
  const [expOutcomeId, setExpOutcomeId] = useState<string>('')
  const [expChannel, setExpChannel] = useState<string>(lang === 'en' ? 'TikTok Organic' : 'TikTok Orgánico')
  const [expHypothesis, setExpHypothesis] = useState<string>('')
  const [expDelta, setExpDelta] = useState<string>('450')
  const [expVerdict, setExpVerdict] = useState<'worked' | 'failed' | 'inconclusive'>('worked')

  const notify = (msg: string, tone: 'info' | 'ok' | 'err' = 'info'): void => {
    setStatusMsg(msg)
    setStatusTone(tone)
  }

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
      if (projRes.ok) {
        const apps = projRes.apps || []
        setProjects(apps)
        if (!newOutcomeApp && apps[0]?.slug) setNewOutcomeApp(apps[0].slug)
      }
      if (apiRes.ok) setOpenApis(apiRes.apis || [])
      if (mobRes.ok) setMobileStatus(mobRes)
      if (outRes.ok) {
        const list = outRes.outcomes || []
        setOutcomes(list)
        if ((!expOutcomeId || !list.some((o: OutcomeItem) => o.id === expOutcomeId)) && list[0]?.id) {
          setExpOutcomeId(list[0].id)
        }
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
    setBusyAction('radar')
    notify(copy.msgScanning, 'info')
    try {
      const res = await bridgeFetch('/app-factory/radar', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ regions, excludeGiants, limitPerCountry: 8, language: lang })
      }).then((r) => r.json())
      if (res.ok) {
        setWinners(res.winners || [])
        notify(`${copy.msgRadarDone} ${res.totalWinners} ${copy.appsWord}.`, 'ok')
      } else {
        notify(res.error || 'Error', 'err')
      }
    } catch (e) {
      notify(String(e), 'err')
    } finally {
      setBusy(false)
      setBusyAction('')
    }
  }

  const runArbitrage = async (w: WinnerApp): Promise<void> => {
    setBusy(true)
    setBusyAction(`arb-${w.name}`)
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
        setAppDesc(
          lang === 'es'
            ? `Alternativa original diferenciada inspirada en ${w.translatedName} (${w.countryCode} → ${res.targetRegion}).`
            : `Original differentiated alternative inspired by ${w.translatedName} (${w.countryCode} → ${res.targetRegion}).`
        )
        notify(`${copy.origBrandLabel}: ${res.suggestedOriginalBrand}.`, 'ok')
      } else {
        notify(res.error || 'Error', 'err')
      }
    } catch (e) {
      notify(String(e), 'err')
    } finally {
      setBusy(false)
      setBusyAction('')
    }
  }

  const runImport = async (): Promise<void> => {
    if (!importText.trim()) return
    setBusy(true)
    setBusyAction('import')
    try {
      const res = await bridgeFetch('/app-factory/import-intel', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ sourceName: importSource, rawText: importText })
      }).then((r) => r.json())
      if (res.ok) {
        const imported: WinnerApp[] = ((res.apps as Array<Record<string, unknown>>) || (res.items as Array<Record<string, unknown>>) || []).map((row, idx) => ({
          rank: idx + 1,
          countryCode: String(row.country || row.countryCode || 'US').toUpperCase().slice(0, 2),
          country: String(row.country || 'US'),
          name: String(row.name || 'Imported App'),
          translatedName: String(row.name || 'Imported App'),
          developer: String(row.developer || res.source || 'Indie'),
          category: String(row.category || 'Utilities'),
          url: String(row.url || ''),
          growthScore: 84,
          indieScore: 90,
          arbitrageTarget: String(row.country || '').toUpperCase().includes('CN') ? 'LATAM' : 'EU',
          importedFrom: String(res.source || importSource)
        }))
        if (imported.length > 0) {
          setWinners((prev) => [...imported, ...prev])
        }
        notify(`${copy.msgImported} ${res.importedCount} ${copy.appsWord} (${res.giantsFiltered} filtered).`, 'ok')
        setImportText('')
      } else {
        notify(res.error || 'Import error', 'err')
      }
    } catch (e) {
      notify(String(e), 'err')
    } finally {
      setBusy(false)
      setBusyAction('')
    }
  }

  const runForumMiner = async (): Promise<void> => {
    setBusy(true)
    setBusyAction('forums')
    try {
      const res = await bridgeFetch('/app-factory/forum-pain-points', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ niche, limit: 10, language: lang })
      }).then((r) => r.json())
      if (res.ok) {
        setPainPoints(res.painPoints || [])
        notify(`${res.totalPainPoints} ${lang === 'es' ? 'dolores rentables detectados.' : 'ranked pain points found.'}`, 'ok')
      } else {
        notify(res.error || 'Error', 'err')
      }
    } catch (e) {
      notify(String(e), 'err')
    } finally {
      setBusy(false)
      setBusyAction('')
    }
  }

  const runRevenuePlan = async (): Promise<void> => {
    setBusy(true)
    setBusyAction('revenue')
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
        notify(
          lang === 'es'
            ? `Plan financiero calculado para $${Number(monthlyGoal).toLocaleString()}/mes.`
            : `Unit economics calculated for $${Number(monthlyGoal).toLocaleString()}/mo target.`,
          'ok'
        )
      } else {
        notify(res.error || 'Error', 'err')
      }
    } catch (e) {
      notify(String(e), 'err')
    } finally {
      setBusy(false)
      setBusyAction('')
    }
  }

  const runScaffold = async (): Promise<void> => {
    if (!appName.trim()) {
      notify(copy.msgEnterAppName, 'err')
      return
    }
    setBusy(true)
    setBusyAction('scaffold')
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
        notify(`${res.app.name} (${res.filesWritten} ${copy.filesWord}).`, 'ok')
        await refreshInitial()
        await viewProject(res.app.slug)
      } else {
        notify(res.error || 'Scaffold failed', 'err')
      }
    } catch (e) {
      notify(String(e), 'err')
    } finally {
      setBusy(false)
      setBusyAction('')
    }
  }

  const viewProject = async (slug: string): Promise<void> => {
    try {
      const res = await bridgeFetch(`/app-factory/projects/${encodeURIComponent(slug)}`).then((r) => r.json())
      if (res.ok) setSelectedProject(res)
    } catch (e) {
      notify(String(e), 'err')
    }
  }

  const removeProject = async (slug: string): Promise<void> => {
    try {
      const res = await bridgeFetch('/app-factory/projects/delete', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ slug })
      }).then((r) => r.json())
      if (res.ok) {
        setSelectedProject(null)
        if (qaPanel?.appSlug === slug) setQaPanel(null)
        if (adPanel?.appSlug === slug) setAdPanel(null)
        notify(`${copy.msgProjectDeleted} ${slug}`, 'ok')
        await refreshInitial()
      } else {
        notify(res.error || 'Delete error', 'err')
      }
    } catch (e) {
      notify(String(e), 'err')
    }
  }

  const launchSuperCo = async (slug: string): Promise<void> => {
    setBusy(true)
    setBusyAction(`launch-${slug}`)
    notify(copy.msgLaunching, 'info')
    try {
      const res = await bridgeFetch('/app-factory/launch-super-company', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ slug, language: lang })
      }).then((r) => r.json())
      if (res.ok) {
        const jobId = String(res.jobId || res.superCompany?.jobId || '')
        const companyName = String(res.companyName || `${slug} Studio`)
        const goal = String(res.goal || '')
        setLastLaunch({ jobId, companyName, message: String(res.message || '') })
        notify(String(res.message || ''), 'ok')
        await refreshInitial()
        if (jobId && onLaunchSuperCompanyJob) {
          onLaunchSuperCompanyJob({ jobId, companyName, goal })
        } else if (jobId) {
          window.dispatchEvent(
            new CustomEvent('andromeda:attach-super-company-job', {
              detail: { jobId, companyName, goal }
            })
          )
        } else if (onOpenTab) {
          onOpenTab('super-company')
        }
      } else {
        notify(res.error || 'Launch failed', 'err')
      }
    } catch (e) {
      notify(String(e), 'err')
    } finally {
      setBusy(false)
      setBusyAction('')
    }
  }

  const createQa = async (slug: string): Promise<void> => {
    setBusy(true)
    setBusyAction(`qa-${slug}`)
    try {
      const res = await bridgeFetch('/mobile-agents/plan', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ appSlug: slug, platform: 'android', recordVideo: true })
      }).then((r) => r.json())
      if (res.ok) {
        setQaPanel({
          appSlug: slug,
          platform: String(res.plan?.platform || 'android'),
          recordVideo: Boolean(res.plan?.recordVideo),
          goal: String(res.plan?.goal || ''),
          steps: (res.plan?.steps as QaPlanResult['steps']) || [],
          planPath: String(res.planPath || ''),
          runResult: null
        })
        notify(`${copy.msgQaSaved} ${slug}.`, 'ok')
      } else {
        notify(res.error || 'QA plan error', 'err')
      }
    } catch (e) {
      notify(String(e), 'err')
    } finally {
      setBusy(false)
      setBusyAction('')
    }
  }

  const runQaNow = async (slug: string): Promise<void> => {
    setBusy(true)
    setBusyAction(`qa-run-${slug}`)
    try {
      const res = await bridgeFetch('/mobile-agents/run', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ appSlug: slug, mode: 'auto' })
      }).then((r) => r.json())
      if (res.ok) {
        setQaPanel((prev) => ({
          ...(prev || { appSlug: slug, platform: 'android' }),
          runResult: res
        }))
        notify(`${copy.msgQaRan} ${slug} (${res.passedSteps ?? 0}/${res.totalSteps ?? 0} PASS).`, 'ok')
      } else {
        notify(res.error || 'QA run failed', 'err')
      }
    } catch (e) {
      notify(String(e), 'err')
    } finally {
      setBusy(false)
      setBusyAction('')
    }
  }

  const createAd = async (slug: string, renderVideo = false): Promise<void> => {
    setBusy(true)
    setBusyAction(renderVideo ? `ad-mp4-${slug}` : `ad-${slug}`)
    try {
      const res = await bridgeFetch('/mobile-agents/motion-ad', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ appSlug: slug, language: lang, renderMp4: renderVideo, renderVideo })
      }).then((r) => r.json())
      if (res.ok) {
        setAdPanel({
          appSlug: slug,
          studio: String(res.studio || 'Andromeda Motion Studio'),
          scenePath: String(res.scenePath || ''),
          scene: res.scene,
          videoRender: res.videoRender || null
        })
        notify(renderVideo ? `${copy.msgAdRendered} ${slug}.` : `${copy.msgAdSaved} ${slug}.`, 'ok')
      } else {
        notify(res.error || 'Motion ad error', 'err')
      }
    } catch (e) {
      notify(String(e), 'err')
    } finally {
      setBusy(false)
      setBusyAction('')
    }
  }

  const runApiSynthesizer = async (): Promise<void> => {
    const urls = synthUrls
      .split('\n')
      .map((u) => u.trim())
      .filter(Boolean)
    if (urls.length === 0) return
    setBusy(true)
    setBusyAction('synth')
    notify(copy.msgSynthesizing, 'info')
    try {
      const batch = await bridgeFetch('/reverse-api/batch', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ urls, maxBudget: 5, redactSecrets: true })
      }).then((r) => r.json())

      const extractedEndpoints =
        (batch.results as Array<{ ok?: boolean; url?: string; endpoints?: Array<Record<string, unknown>>; result?: { endpoints?: Array<Record<string, unknown>> } }> | undefined)
          ?.flatMap((r) => {
            const nested = r.result?.endpoints && r.result.endpoints.length > 0 ? r.result.endpoints : r.endpoints
            return (nested && nested.length > 0
              ? nested
              : r.ok
                ? [{ method: 'GET', url: r.url, path: '/' }]
                : []) as Array<{ method?: string; url?: string; path?: string; status?: number }>
          }) || urls.map((u) => ({ method: 'GET', url: u, path: '/' }))

      const synth = await bridgeFetch('/reverse-api/synthesize', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          endpoints: extractedEndpoints.slice(0, 12),
          language: synthLang,
          serverName: 'andromeda_api'
        })
      }).then((r) => r.json())

      if (synth.ok) {
        setSynthResult({
          ok: true,
          capturedCount: Number(batch.processedCount || urls.length),
          redactedCount: (synth.secretsRedacted || batch.secretsRedactedByDefault) ? extractedEndpoints.filter((ep) => JSON.stringify(ep).includes('[REDACTED')).length : 0,
          endpoints: (synth.redactedEndpoints as SynthResult['endpoints']) || extractedEndpoints.slice(0, 10),
          code: String(synth.clientCode || synth.code || JSON.stringify(synth, null, 2)),
          language: synthLang
        })
        notify(`${copy.msgSynthDone} ${synth.endpointsCount ?? extractedEndpoints.length} endpoints (${synthLang}).`, 'ok')
      } else {
        notify(synth.error || 'Synthesis error', 'err')
      }
    } catch (e) {
      notify(String(e), 'err')
    } finally {
      setBusy(false)
      setBusyAction('')
    }
  }

  const registerMcp = async (): Promise<void> => {
    if (!mcpEndpoint.trim()) return
    setBusy(true)
    setBusyAction('mcp')
    try {
      const res = await bridgeFetch('/mobile-agents/register-mcp', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ endpointUrl: mcpEndpoint.trim() })
      }).then((r) => r.json())
      if (res.ok) {
        setMcpEndpoint('')
        notify(copy.msgMcpSaved, 'ok')
        await refreshInitial()
      } else {
        notify(res.error || 'Invalid URL', 'err')
      }
    } catch (e) {
      notify(String(e), 'err')
    } finally {
      setBusy(false)
      setBusyAction('')
    }
  }

  const createNewOutcome = async (): Promise<void> => {
    if (!newOutcomeTitle.trim()) return
    setBusy(true)
    setBusyAction('create-outcome')
    try {
      const res = await bridgeFetch('/outcome-engine/outcomes', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          appSlug: newOutcomeApp || projects[0]?.slug || 'app',
          title: newOutcomeTitle.trim(),
          metricName: 'MRR (USD)',
          targetValue: Number(newOutcomeTarget) || 5000,
          currentValue: 0,
          unit: 'USD',
          horizonDays: 90
        })
      }).then((r) => r.json())
      if (res.ok) {
        setNewOutcomeTitle('')
        notify(`${copy.msgOutcomeCreated} ${res.outcome?.title || ''}`, 'ok')
        await refreshInitial()
      } else {
        notify(res.error || 'Error', 'err')
      }
    } catch (e) {
      notify(String(e), 'err')
    } finally {
      setBusy(false)
      setBusyAction('')
    }
  }

  const removeOutcome = async (outcomeId: string, title: string): Promise<void> => {
    try {
      const res = await bridgeFetch('/outcome-engine/delete', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ outcomeId })
      }).then((r) => r.json())
      if (res.ok) {
        notify(`${copy.msgOutcomeDeleted} ${title}`, 'ok')
        await refreshInitial()
      } else {
        notify(res.error || 'Delete error', 'err')
      }
    } catch (e) {
      notify(String(e), 'err')
    }
  }

  const submitExperiment = async (): Promise<void> => {
    if (!expOutcomeId || !expHypothesis.trim()) return
    setBusy(true)
    setBusyAction('exp')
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
        notify(copy.msgExpLogged, 'ok')
        await refreshInitial()
      } else {
        notify(res.error || 'Error', 'err')
      }
    } catch (e) {
      notify(String(e), 'err')
    } finally {
      setBusy(false)
      setBusyAction('')
    }
  }

  const buildNextSprint = async (outcomeId: string): Promise<void> => {
    setBusy(true)
    setBusyAction(`sprint-${outcomeId}`)
    try {
      const res = await bridgeFetch('/outcome-engine/next-sprint', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ outcomeId })
      }).then((r) => r.json())
      if (res.ok) setSprintPlan(res)
      else notify(res.error || 'Sprint error', 'err')
    } catch (e) {
      notify(String(e), 'err')
    } finally {
      setBusy(false)
      setBusyAction('')
    }
  }

  const filteredApis = openApis.filter(
    (a) => !apiQuery.trim() || `${a.name} ${a.category} ${a.desc}`.toLowerCase().includes(apiQuery.toLowerCase())
  )

  return (
    <div className="w-full min-w-0 max-w-full space-y-4 overflow-x-hidden text-xs">
      {/* Header */}
      <div className="min-w-0 rounded-xl border border-violet-500/30 bg-gradient-to-r from-violet-500/15 via-cyan-500/10 to-emerald-500/10 p-4">
        <div className="flex flex-wrap items-start justify-between gap-2">
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-2">
              <Smartphone className="size-5 shrink-0 text-violet-300" />
              <h3 className="text-base font-bold text-white">{copy.title}</h3>
              <span className="rounded-full bg-violet-500/20 px-2 py-0.5 text-[10px] font-bold text-violet-200">
                {projects.length} {copy.appsWord} · {sources.length} {copy.sourcesWord}
              </span>
            </div>
            <p className="mt-1 break-words text-slate-300">{copy.subtitle}</p>
          </div>
        </div>

        {statusMsg ? (
          <div
            className={`mt-2.5 flex items-center justify-between gap-2 rounded-lg border px-3 py-1.5 text-[11px] ${
              statusTone === 'ok'
                ? 'border-emerald-400/35 bg-emerald-950/60 text-emerald-200'
                : statusTone === 'err'
                  ? 'border-rose-400/35 bg-rose-950/60 text-rose-200'
                  : 'border-cyan-400/30 bg-cyan-950/60 text-cyan-200'
            }`}
          >
            <span className="min-w-0 break-words">{statusMsg}</span>
            <button type="button" onClick={() => setStatusMsg('')} className="shrink-0 opacity-75 hover:opacity-100">
              <X className="size-3.5" />
            </button>
          </div>
        ) : null}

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
                <Icon className="size-3.5 shrink-0" />
                <span>{t.label}</span>
              </button>
            )
          })}
        </div>
      </div>

      {/* 1. RADAR GLOBAL & ARBITRAGE */}
      {subTab === 'radar' ? (
        <div className="min-w-0 space-y-3">
          <div className="min-w-0 space-y-3 rounded-xl border border-white/10 bg-slate-900/60 p-3">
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
              <label className="inline-flex items-center gap-1.5 text-slate-300">
                <input type="checkbox" checked={excludeGiants} onChange={(e) => setExcludeGiants(e.target.checked)} />
                <span>{copy.filterGiants}</span>
              </label>
              <button
                type="button"
                disabled={busy}
                onClick={() => void runRadar()}
                className="ml-auto inline-flex items-center gap-1.5 rounded-lg bg-cyan-500 px-3 py-1.5 font-bold text-slate-950 hover:bg-cyan-400 disabled:opacity-50"
              >
                {busyAction === 'radar' ? <Loader2 className="size-3.5 animate-spin" /> : <Search className="size-3.5" />}
                {copy.scanBtn}
              </button>
            </div>

            {winners.length > 0 ? (
              <div className="grid min-w-0 grid-cols-1 gap-2 md:grid-cols-2">
                {winners.slice(0, 14).map((w) => (
                  <div key={`${w.countryCode}-${w.name}-${w.rank}`} className="min-w-0 rounded-lg border border-white/10 bg-slate-950/70 p-2.5">
                    <div className="flex items-start justify-between gap-2">
                      <div className="min-w-0 flex-1 break-words">
                        <span className="rounded bg-violet-500/20 px-1.5 py-0.5 text-[10px] font-bold text-violet-200">
                          {w.countryCode} #{w.rank}
                        </span>
                        {w.importedFrom ? (
                          <span className="ml-1 rounded bg-cyan-500/20 px-1.5 py-0.5 text-[10px] font-semibold text-cyan-200">
                            CSV
                          </span>
                        ) : null}
                        <span className="ml-1.5 font-bold text-white">{w.translatedName}</span>
                        {w.translatedName !== w.name ? <span className="ml-1 text-[10px] text-slate-400">({w.name})</span> : null}
                        <div className="mt-0.5 text-[11px] text-slate-400">
                          {w.developer} · {w.category} · {w.growthScore}/100
                        </div>
                      </div>
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => void runArbitrage(w)}
                        className="shrink-0 rounded border border-emerald-400/40 bg-emerald-500/20 px-2 py-1 text-[10px] font-semibold text-emerald-200 hover:bg-emerald-500/30 disabled:opacity-50"
                      >
                        {copy.adaptBtn} → {w.arbitrageTarget}
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            ) : null}

            {arbitrageResult ? (
              <div className="min-w-0 space-y-1.5 rounded-lg border border-emerald-500/35 bg-emerald-950/30 p-3">
                <div className="font-bold text-emerald-200">
                  {copy.origBrandLabel}: {String(arbitrageResult.suggestedOriginalBrand)} ({String(arbitrageResult.sourceRegion)} →{' '}
                  {String(arbitrageResult.targetRegion)})
                </div>
                <pre className="max-w-full overflow-x-auto whitespace-pre-wrap break-words text-[11px] text-slate-200">
                  {String(arbitrageResult.blueprint || '')}
                </pre>
                <button
                  type="button"
                  onClick={() => setSubTab('factory')}
                  className="rounded bg-emerald-500 px-2.5 py-1 text-[11px] font-bold text-slate-950 hover:bg-emerald-400"
                >
                  {copy.openBuilderBtn} →
                </button>
              </div>
            ) : null}
          </div>

          <div className="grid min-w-0 grid-cols-1 gap-3 md:grid-cols-2">
            <div className="min-w-0 rounded-xl border border-white/10 bg-slate-900/60 p-3">
              <div className="mb-2 font-bold text-white">
                {copy.sourcesTitle} ({sources.length})
              </div>
              <div className="max-h-56 space-y-1 overflow-auto pr-1">
                {sources.map((s) => (
                  <div key={s.id} className="flex items-center justify-between gap-2 rounded bg-slate-950/60 px-2 py-1.5">
                    <div className="min-w-0 truncate">
                      <span className="font-semibold text-slate-100">{s.name}</span>
                      <span className="ml-1.5 text-[10px] text-slate-400">{s.tier}</span>
                    </div>
                    <span className="shrink-0 rounded bg-white/10 px-1.5 py-0.5 text-[10px] text-cyan-200">{s.accessMode}</span>
                  </div>
                ))}
              </div>
            </div>

            <div className="min-w-0 space-y-2 rounded-xl border border-white/10 bg-slate-900/60 p-3">
              <div className="flex items-center gap-1.5 font-bold text-white">
                <Upload className="size-3.5 shrink-0 text-cyan-300" />
                <span>{copy.importTitle}</span>
              </div>
              <input
                value={importSource}
                onChange={(e) => setImportSource(e.target.value)}
                placeholder={copy.importSourcePh}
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
                disabled={busy || !importText.trim()}
                onClick={() => void runImport()}
                className="inline-flex items-center gap-1.5 rounded bg-violet-500 px-3 py-1 font-bold text-white hover:bg-violet-400 disabled:opacity-50"
              >
                {busyAction === 'import' ? <Loader2 className="size-3 animate-spin" /> : <Upload className="size-3" />}
                {copy.importBtn}
              </button>
            </div>
          </div>
        </div>
      ) : null}

      {/* 2. FORUM PAIN POINTS */}
      {subTab === 'forums' ? (
        <div className="min-w-0 space-y-3 rounded-xl border border-white/10 bg-slate-900/60 p-3">
          <div className="flex flex-wrap gap-2">
            <input
              value={niche}
              onChange={(e) => setNiche(e.target.value)}
              placeholder={copy.nichePh}
              className="min-w-[200px] flex-1 rounded-lg border border-white/10 bg-slate-950 px-3 py-1.5 text-white"
            />
            <button
              type="button"
              disabled={busy}
              onClick={() => void runForumMiner()}
              className="inline-flex items-center gap-1.5 rounded-lg bg-cyan-500 px-3 py-1.5 font-bold text-slate-950 hover:bg-cyan-400 disabled:opacity-50"
            >
              {busyAction === 'forums' ? <Loader2 className="size-3.5 animate-spin" /> : <MessageSquare className="size-3.5" />}
              {copy.mineBtn}
            </button>
          </div>
          <div className="space-y-2">
            {painPoints.map((pp, i) => (
              <div key={i} className="flex min-w-0 flex-wrap items-start justify-between gap-2 rounded-lg border border-white/10 bg-slate-950/70 p-2.5">
                <div className="min-w-0 flex-1 break-words">
                  <span className="rounded bg-cyan-500/20 px-1.5 py-0.5 text-[10px] font-bold text-cyan-200">{pp.platform}</span>
                  <span className="ml-2 rounded bg-emerald-500/20 px-1.5 py-0.5 text-[10px] font-bold text-emerald-200">
                    {copy.profLabel} {pp.profitabilityScore}/100
                  </span>
                  <div className="mt-1 font-semibold text-white">{pp.translatedTitle}</div>
                  <div className="mt-0.5 text-[11px] text-slate-400">{pp.appConcept}</div>
                </div>
                <button
                  type="button"
                  onClick={() => {
                    setAppName(pp.title.replace(/[^a-zA-Z0-9 ]/g, '').split(' ').slice(0, 2).join('') + 'App')
                    setAppDesc(pp.appConcept)
                    setSubTab('factory')
                  }}
                  className="shrink-0 rounded border border-violet-400/40 bg-violet-500/25 px-2.5 py-1 text-[11px] font-semibold text-violet-200 hover:bg-violet-500/35"
                >
                  {copy.turnAppBtn} →
                </button>
              </div>
            ))}
          </div>
        </div>
      ) : null}

      {/* 3. REVENUE GOAL ARCHITECT */}
      {subTab === 'revenue' ? (
        <div className="min-w-0 space-y-3 rounded-xl border border-white/10 bg-slate-900/60 p-3">
          <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 md:grid-cols-4">
            <input value={monthlyGoal} onChange={(e) => setMonthlyGoal(e.target.value)} placeholder={copy.monthlyGoalPh} className="rounded border border-white/10 bg-slate-950 px-2.5 py-1.5 text-white" />
            <input value={budgetUsd} onChange={(e) => setBudgetUsd(e.target.value)} placeholder={copy.budgetPh} className="rounded border border-white/10 bg-slate-950 px-2.5 py-1.5 text-white" />
            <input value={targetMarket} onChange={(e) => setTargetMarket(e.target.value)} placeholder={copy.marketPh} className="rounded border border-white/10 bg-slate-950 px-2.5 py-1.5 text-white" />
            <button
              type="button"
              disabled={busy}
              onClick={() => void runRevenuePlan()}
              className="inline-flex items-center justify-center gap-1.5 rounded bg-emerald-500 px-3 py-1.5 font-bold text-slate-950 hover:bg-emerald-400 disabled:opacity-50"
            >
              {busyAction === 'revenue' ? <Loader2 className="size-3.5 animate-spin" /> : <DollarSign className="size-3.5" />}
              {copy.calcBtn}
            </button>
          </div>
          {revPlan ? (
            <div className="space-y-3">
              <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
                {Object.entries((revPlan.unitEconomics as Record<string, unknown>) || {})
                  .slice(0, 8)
                  .map(([k, v]) => (
                    <div key={k} className="min-w-0 rounded-lg border border-white/10 bg-slate-950/70 p-2">
                      <div className="truncate text-[10px] text-slate-400">{copy.econLabels[k] || k}</div>
                      <div className="font-bold text-cyan-200">{String(v)}</div>
                    </div>
                  ))}
              </div>
              <div className="grid grid-cols-1 gap-2 md:grid-cols-2">
                {((revPlan.recommendedApps as Array<Record<string, unknown>>) || []).map((c) => (
                  <div key={String(c.rank)} className="min-w-0 space-y-1.5 rounded-lg border border-violet-500/30 bg-slate-950/70 p-3">
                    <div className="font-bold text-white">
                      #{String(c.rank)} {String(c.name)}
                    </div>
                    <div className="text-[11px] text-emerald-300">
                      ${String(c.priceMonthlyUsd)}/mo · {String(c.payingUsersNeeded)} {copy.payingUsers}
                    </div>
                    <div className="break-words text-[11px] text-slate-300">{String(c.whyItWins)}</div>
                    <button
                      type="button"
                      onClick={() => {
                        setAppName(String(c.name))
                        setAppStack(String(c.stack))
                        setAppDesc(String(c.whyItWins))
                        setSubTab('factory')
                      }}
                      className="rounded border border-cyan-400/40 bg-cyan-500/20 px-2.5 py-1 text-[10px] font-semibold text-cyan-200 hover:bg-cyan-500/30"
                    >
                      {copy.scaffoldThisBtn} →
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
        <div className="min-w-0 space-y-3">
          <div className="min-w-0 space-y-2 rounded-xl border border-white/10 bg-slate-900/60 p-3">
            <div className="flex items-center gap-1.5 font-bold text-white">
              <Sparkles className="size-3.5 shrink-0 text-cyan-300" />
              <span>{copy.scaffoldTitle}</span>
            </div>
            <div className="grid min-w-0 grid-cols-1 gap-2 md:grid-cols-3">
              <input value={appName} onChange={(e) => setAppName(e.target.value)} placeholder={copy.appNamePh} className="min-w-0 rounded border border-white/10 bg-slate-950 px-2.5 py-1.5 text-white" />
              <select value={appStack} onChange={(e) => setAppStack(e.target.value)} className="min-w-0 rounded border border-white/10 bg-slate-950 px-2.5 py-1.5 text-white">
                <option value="expo_rn">{copy.stackExpo}</option>
                <option value="andromeda_ios_native">{copy.stackIos}</option>
                <option value="flutter">{copy.stackFlutter}</option>
                <option value="pwa_web">{copy.stackPwa}</option>
              </select>
              <button
                type="button"
                disabled={busy}
                onClick={() => void runScaffold()}
                className="inline-flex items-center justify-center gap-1.5 rounded bg-emerald-500 px-3 py-1.5 font-bold text-slate-950 hover:bg-emerald-400 disabled:opacity-50"
              >
                {busyAction === 'scaffold' ? <Loader2 className="size-3.5 animate-spin" /> : <Plus className="size-3.5" />}
                {copy.buildBtn}
              </button>
            </div>
            <input value={appDesc} onChange={(e) => setAppDesc(e.target.value)} placeholder={copy.appDescPh} className="w-full rounded border border-white/10 bg-slate-950 px-2.5 py-1.5 text-white" />
          </div>

          {lastLaunch ? (
            <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-emerald-500/40 bg-emerald-950/40 p-3 text-[11px] text-emerald-200">
              <div className="flex min-w-0 items-center gap-2">
                <CheckCircle2 className="size-4 shrink-0 text-emerald-400" />
                <span className="break-words">{lastLaunch.message}</span>
              </div>
              {onOpenTab ? (
                <button
                  type="button"
                  onClick={() => onOpenTab('super-company')}
                  className="shrink-0 rounded bg-emerald-500 px-2.5 py-1 font-bold text-slate-950 hover:bg-emerald-400"
                >
                  {lang === 'es' ? 'Ver Super Empresa →' : 'Open Super Company →'}
                </button>
              ) : null}
            </div>
          ) : null}

          <div className="grid min-w-0 grid-cols-1 gap-2.5 md:grid-cols-2">
            {projects.map((p) => (
              <div key={p.slug} className="flex min-w-0 flex-col justify-between space-y-2 rounded-xl border border-white/10 bg-slate-950/70 p-3">
                <div className="space-y-1.5">
                  <div className="flex items-start justify-between gap-2">
                    <div className="min-w-0 flex-1 break-words">
                      <div className="font-bold text-white">{p.name}</div>
                      <div className="text-[10px] text-cyan-300">
                        {p.stack} · {p.files.length} {copy.filesWord} · ${p.monthlyGoalUsd.toLocaleString()}/{copy.goalWord}
                      </div>
                    </div>
                    <button
                      type="button"
                      onClick={() => void removeProject(p.slug)}
                      className="shrink-0 text-slate-500 hover:text-rose-400"
                      title={copy.deleteTitle}
                      aria-label={`${copy.deleteTitle} ${p.name}`}
                    >
                      <Trash2 className="size-3.5" />
                    </button>
                  </div>
                  <p className="line-clamp-2 break-words text-[11px] text-slate-400">{p.description}</p>
                </div>
                <div className="flex flex-wrap gap-1.5">
                  <button
                    type="button"
                    onClick={() => void viewProject(p.slug)}
                    className="rounded border border-white/15 bg-slate-900 px-2 py-1 text-[10px] text-slate-200 hover:bg-slate-800"
                  >
                    {copy.inspectBtn}
                  </button>
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => void createQa(p.slug)}
                    className="inline-flex items-center gap-1 rounded border border-cyan-500/35 bg-cyan-500/10 px-2 py-1 text-[10px] text-cyan-200 hover:bg-cyan-500/20 disabled:opacity-50"
                  >
                    {busyAction === `qa-${p.slug}` ? <Loader2 className="size-3 animate-spin" /> : null}
                    {copy.qaPlanBtn}
                  </button>
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => void createAd(p.slug, false)}
                    className="inline-flex items-center gap-1 rounded border border-violet-500/35 bg-violet-500/10 px-2 py-1 text-[10px] text-violet-200 hover:bg-violet-500/20 disabled:opacity-50"
                  >
                    {busyAction === `ad-${p.slug}` ? <Loader2 className="size-3 animate-spin" /> : <Film className="size-3" />}
                    {copy.adBtn}
                  </button>
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => void launchSuperCo(p.slug)}
                    className="inline-flex items-center gap-1 rounded border border-emerald-400/40 bg-emerald-500/20 px-2.5 py-1 text-[10px] font-semibold text-emerald-200 hover:bg-emerald-500/30 disabled:opacity-50"
                  >
                    {busyAction === `launch-${p.slug}` ? <Loader2 className="size-3 animate-spin" /> : <Rocket className="size-3" />}
                    {copy.launchBtn}
                  </button>
                </div>
              </div>
            ))}
          </div>

          {selectedProject ? (
            <div className="min-w-0 space-y-2 rounded-xl border border-cyan-500/30 bg-slate-950/90 p-3">
              <div className="flex items-center justify-between gap-2">
                <div className="min-w-0 truncate font-bold text-cyan-200">
                  {copy.filesInLabel} {(selectedProject.app as ScaffoldedApp)?.slug}
                </div>
                <button type="button" onClick={() => setSelectedProject(null)} className="shrink-0 text-slate-400 hover:text-white" aria-label={copy.closeBtn}>
                  <X className="size-4" />
                </button>
              </div>
              <div className="max-h-60 space-y-2 overflow-auto">
                {Object.entries((selectedProject.filePreviews as Record<string, string>) || {}).map(([rel, content]) => (
                  <details key={rel} className="rounded border border-white/10 bg-slate-900/70 p-2">
                    <summary className="cursor-pointer font-mono text-[11px] text-white">{rel}</summary>
                    <pre className="mt-1.5 max-w-full overflow-x-auto text-[10.5px] text-slate-300">{content}</pre>
                  </details>
                ))}
              </div>
            </div>
          ) : null}

          {qaPanel ? (
            <div className="min-w-0 space-y-2 rounded-xl border border-cyan-500/35 bg-slate-950/90 p-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="font-bold text-cyan-200">
                  {copy.qaPlanBtn}: {qaPanel.appSlug} ({qaPanel.platform})
                </div>
                <div className="flex items-center gap-1.5">
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => void runQaNow(qaPanel.appSlug)}
                    className="inline-flex items-center gap-1 rounded bg-cyan-500 px-2.5 py-1 text-[10px] font-bold text-slate-950 hover:bg-cyan-400 disabled:opacity-50"
                  >
                    {busyAction === `qa-run-${qaPanel.appSlug}` ? <Loader2 className="size-3 animate-spin" /> : <Play className="size-3" />}
                    {copy.runQaBtn}
                  </button>
                  <button type="button" onClick={() => setQaPanel(null)} className="text-slate-400 hover:text-white">
                    <X className="size-4" />
                  </button>
                </div>
              </div>
              {(qaPanel.runResult as { note?: string } | undefined)?.note || qaPanel.note ? (
                <div className="mb-2 rounded border border-amber-400/30 bg-amber-500/10 px-2.5 py-1.5 text-[10.5px] text-amber-200">
                  {String((qaPanel.runResult as { note?: string } | undefined)?.note || qaPanel.note)}
                </div>
              ) : null}
              <div className="grid grid-cols-1 gap-1.5 sm:grid-cols-2">
                {(qaPanel.steps || []).map((st, idx) => (
                  <div key={idx} className="rounded border border-white/10 bg-slate-900/70 px-2.5 py-1.5 text-[10.5px] text-slate-200">
                    <strong className="text-cyan-300">#{st.step ?? idx + 1}</strong> {st.action} —{' '}
                    <span className="text-slate-400">{st.target || st.assertion || st.expected || ''}</span>
                  </div>
                ))}
              </div>
              {qaPanel.runResult ? (
                <div className="space-y-1 rounded border border-emerald-500/35 bg-emerald-950/30 p-2 text-[10.5px] text-emerald-200">
                  <div>
                    <strong>{String(qaPanel.runResult.executionMode || 'PASS').toUpperCase()}</strong> ·{' '}
                    {qaPanel.runResult.passedSteps ?? 0}/{qaPanel.runResult.totalSteps ?? (qaPanel.steps?.length || 0)} PASS
                    {qaPanel.runResult.reportPath ? <span className="break-all text-slate-300"> · {qaPanel.runResult.reportPath}</span> : null}
                  </div>
                  {(qaPanel.runResult.stepResults || []).length > 0 ? (
                    <div className="flex flex-wrap gap-1 pt-0.5">
                      {(qaPanel.runResult.stepResults || []).map((sr, i) => (
                        <span key={i} className="rounded bg-emerald-500/15 px-1.5 py-0.5 text-[10px] text-emerald-200">
                          #{sr.step ?? i + 1} {sr.action}: {String(sr.status || 'pass').toUpperCase()} ({sr.latencyMs ?? 0}ms)
                        </span>
                      ))}
                    </div>
                  ) : null}
                </div>
              ) : null}
            </div>
          ) : null}

          {adPanel ? (
            <div className="min-w-0 space-y-2 rounded-xl border border-violet-500/35 bg-slate-950/90 p-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="font-bold text-violet-200">
                  {adPanel.studio || 'Andromeda Motion Studio'}: {adPanel.scene?.appName || adPanel.appSlug} (
                  {adPanel.scene?.aspectRatio || '9:16'} · {adPanel.scene?.durationSeconds || 18}s)
                </div>
                <div className="flex items-center gap-1.5">
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => void createAd(adPanel.appSlug, true)}
                    className="inline-flex items-center gap-1 rounded bg-violet-500 px-2.5 py-1 text-[10px] font-bold text-white hover:bg-violet-400 disabled:opacity-50"
                  >
                    {busyAction === `ad-mp4-${adPanel.appSlug}` ? <Loader2 className="size-3 animate-spin" /> : <Film className="size-3" />}
                    {copy.renderMp4Btn}
                  </button>
                  <button type="button" onClick={() => setAdPanel(null)} className="text-slate-400 hover:text-white">
                    <X className="size-4" />
                  </button>
                </div>
              </div>
              {adPanel.scene?.hook ? <div className="text-[11px] font-semibold text-white">{adPanel.scene.hook}</div> : null}
              <div className="grid grid-cols-1 gap-1.5 sm:grid-cols-2">
                {(adPanel.scene?.scenes || []).map((sc, idx) => (
                  <div key={sc.id || idx} className="rounded border border-white/10 bg-slate-900/70 px-2.5 py-1.5 text-[10.5px]">
                    <div className="font-semibold text-violet-300">
                      {sc.id} ({sc.frames})
                    </div>
                    <div className="text-slate-200">{sc.copy}</div>
                    <div className="text-slate-400">{sc.visual}</div>
                  </div>
                ))}
              </div>
              {adPanel.videoRender ? (
                <div
                  className={`rounded border p-2 text-[10.5px] break-all ${
                    adPanel.videoRender.ok
                      ? 'border-emerald-500/35 bg-emerald-950/30 text-emerald-200'
                      : 'border-amber-500/35 bg-amber-950/30 text-amber-200'
                  }`}
                >
                  {adPanel.videoRender.ok
                    ? `MP4 OK: ${adPanel.videoRender.videoPath || adPanel.videoRender.outputPath || adPanel.videoRender.path || adPanel.scenePath}`
                    : adPanel.videoRender.error || 'MP4 skipped'}
                </div>
              ) : null}
            </div>
          ) : null}

          {/* Andromeda API Synthesizer */}
          <div className="min-w-0 space-y-2 rounded-xl border border-cyan-500/25 bg-slate-900/60 p-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <div className="font-bold text-white">{copy.synthTitle}</div>
                <div className="text-[10.5px] text-slate-400">{copy.synthSubtitle}</div>
              </div>
              <select
                value={synthLang}
                onChange={(e) => setSynthLang(e.target.value as 'typescript' | 'python' | 'mcp')}
                className="rounded border border-white/10 bg-slate-950 px-2 py-1 text-[11px] text-white"
              >
                <option value="typescript">TypeScript</option>
                <option value="python">Python</option>
                <option value="mcp">MCP Server</option>
              </select>
            </div>
            <textarea
              value={synthUrls}
              onChange={(e) => setSynthUrls(e.target.value)}
              rows={2}
              placeholder={copy.synthUrlPh}
              className="w-full rounded border border-white/10 bg-slate-950 px-2 py-1.5 font-mono text-[10.5px] text-white"
            />
            <button
              type="button"
              disabled={busy}
              onClick={() => void runApiSynthesizer()}
              className="inline-flex items-center gap-1.5 rounded bg-cyan-500 px-3 py-1 font-bold text-slate-950 hover:bg-cyan-400 disabled:opacity-50"
            >
              {busyAction === 'synth' ? <Loader2 className="size-3 animate-spin" /> : <Code2 className="size-3" />}
              {copy.synthBtn}
            </button>
            {synthResult?.code ? (
              <div className="space-y-1.5 rounded-lg border border-white/10 bg-slate-950/90 p-2.5">
                <div className="flex items-center justify-between gap-2 text-[10.5px] text-emerald-300">
                  <span>
                    {synthResult.capturedCount} captured · {synthResult.redactedCount} redacted · {synthResult.language}
                  </span>
                  <button
                    type="button"
                    onClick={() => {
                      void navigator.clipboard?.writeText(synthResult.code || '')
                      setCopiedCode(true)
                      window.setTimeout(() => setCopiedCode(false), 1800)
                    }}
                    className="inline-flex items-center gap-1 rounded border border-white/15 px-2 py-0.5 text-[10px] text-slate-200 hover:bg-white/10"
                  >
                    {copiedCode ? <Check className="size-3 text-emerald-400" /> : <Copy className="size-3" />}
                    {copiedCode ? copy.copiedBtn : copy.copyBtn}
                  </button>
                </div>
                <pre className="max-h-44 max-w-full overflow-auto whitespace-pre text-[10px] text-slate-300">{synthResult.code}</pre>
              </div>
            ) : null}
          </div>

          <div className="min-w-0 space-y-2 rounded-xl border border-white/10 bg-slate-900/60 p-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="font-bold text-white">
                {copy.openApisTitle} ({filteredApis.length})
              </span>
              <input value={apiQuery} onChange={(e) => setApiQuery(e.target.value)} placeholder={copy.filterApisPh} className="rounded border border-white/10 bg-slate-950 px-2 py-1 text-[11px] text-white" />
            </div>
            <div className="grid max-h-48 grid-cols-1 gap-1.5 overflow-auto sm:grid-cols-2">
              {filteredApis.slice(0, 18).map((a) => (
                <div key={a.name} className="min-w-0 rounded bg-slate-950/70 px-2 py-1.5">
                  <div className="truncate font-semibold text-cyan-200">
                    {a.name} <span className="text-[10px] text-slate-400">({a.auth})</span>
                  </div>
                  <div className="truncate text-[10px] text-slate-400">{a.desc}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      ) : null}

      {/* 5. MOBILE AGENTS & OUTCOME ENGINE */}
      {subTab === 'mobile' ? (
        <div className="min-w-0 space-y-3">
          <div className="min-w-0 space-y-2 rounded-xl border border-white/10 bg-slate-900/60 p-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <Bot className="size-4 shrink-0 text-cyan-300" />
                <span className="font-bold text-white">{copy.mobileTitle}</span>
              </div>
              <div className="flex flex-wrap gap-1.5 text-[10px]">
                {Object.entries((mobileStatus?.capabilities as Record<string, unknown>) || {}).map(([k, v]) =>
                  typeof v === 'boolean' ? (
                    <span
                      key={k}
                      className={`rounded px-2 py-0.5 font-semibold ${v ? 'bg-emerald-500/20 text-emerald-200' : 'bg-slate-800 text-slate-400'}`}
                    >
                      {k}: {v ? 'ON' : 'OFF'}
                    </span>
                  ) : null
                )}
              </div>
            </div>
            <div className="flex flex-wrap gap-2">
              <input value={mcpEndpoint} onChange={(e) => setMcpEndpoint(e.target.value)} placeholder={copy.mcpPh} className="min-w-[200px] flex-1 rounded border border-white/10 bg-slate-950 px-2.5 py-1 text-[11px] text-white" />
              <button
                type="button"
                disabled={busy || !mcpEndpoint.trim()}
                onClick={() => void registerMcp()}
                className="rounded border border-cyan-400/40 bg-cyan-500/15 px-3 py-1 text-[11px] font-semibold text-cyan-200 hover:bg-cyan-500/25 disabled:opacity-50"
              >
                {copy.registerMcpBtn}
              </button>
            </div>
          </div>

          <div className="min-w-0 space-y-3 rounded-xl border border-white/10 bg-slate-900/60 p-3">
            <div className="flex items-center gap-2 font-bold text-white">
              <BarChart3 className="size-4 shrink-0 text-emerald-300" />
              <span>
                {copy.outcomeTitle} ({outcomes.length} {copy.activeGoals})
              </span>
            </div>

            {/* Create Outcome Form */}
            <div className="grid grid-cols-1 gap-2 rounded-lg border border-white/10 bg-slate-950/60 p-2.5 md:grid-cols-4">
              <select value={newOutcomeApp} onChange={(e) => setNewOutcomeApp(e.target.value)} className="rounded border border-white/10 bg-slate-950 px-2 py-1 text-white">
                {projects.map((p) => (
                  <option key={p.slug} value={p.slug}>
                    {p.name}
                  </option>
                ))}
              </select>
              <input value={newOutcomeTitle} onChange={(e) => setNewOutcomeTitle(e.target.value)} placeholder={copy.outcomeTitlePh} className="rounded border border-white/10 bg-slate-950 px-2 py-1 text-white" />
              <input value={newOutcomeTarget} onChange={(e) => setNewOutcomeTarget(e.target.value)} placeholder={copy.outcomeTargetPh} className="rounded border border-white/10 bg-slate-950 px-2 py-1 text-white" />
              <button
                type="button"
                disabled={busy || !newOutcomeTitle.trim()}
                onClick={() => void createNewOutcome()}
                className="inline-flex items-center justify-center gap-1 rounded bg-cyan-500 px-2.5 py-1 font-bold text-slate-950 hover:bg-cyan-400 disabled:opacity-50"
              >
                <Plus className="size-3.5" />
                {copy.createOutcomeBtn}
              </button>
            </div>

            <div className="grid grid-cols-1 gap-2 md:grid-cols-2">
              {outcomes.map((o) => (
                <div key={o.id} className="min-w-0 space-y-2 rounded-lg border border-white/10 bg-slate-950/70 p-3">
                  <div className="flex items-start justify-between gap-2">
                    <span className="min-w-0 flex-1 break-words font-bold text-white">{o.title}</span>
                    <div className="flex shrink-0 items-center gap-1.5">
                      <span className="rounded bg-emerald-500/20 px-1.5 py-0.5 text-[10px] font-bold text-emerald-200">{o.progressPct}%</span>
                      <button
                        type="button"
                        onClick={() => void removeOutcome(o.id, o.title)}
                        className="text-slate-500 hover:text-rose-400"
                        title={copy.deleteTitle}
                        aria-label={`${copy.deleteTitle} ${o.title}`}
                      >
                        <Trash2 className="size-3.5" />
                      </button>
                    </div>
                  </div>
                  <div className="h-2 w-full overflow-hidden rounded bg-slate-800">
                    <div className="h-full bg-emerald-400" style={{ width: `${Math.min(100, Math.max(0, o.progressPct))}%` }} />
                  </div>
                  <div className="text-[11px] text-slate-400">
                    ${o.currentValue.toLocaleString()} / ${o.targetValue.toLocaleString()} {o.unit} · {o.workedCount || 0} {copy.workedWord} ·{' '}
                    {o.failedCount || 0} {copy.failedWord}
                  </div>
                  {(o.experiments || []).length > 0 ? (
                    <div className="space-y-1 border-t border-white/10 pt-1.5">
                      <div className="text-[10px] font-semibold text-slate-400">{copy.recentExps}:</div>
                      {(o.experiments || []).slice(-3).map((ex) => (
                        <div key={ex.id} className="truncate text-[10px] text-slate-300">
                          <span className={ex.verdict === 'worked' ? 'text-emerald-300' : ex.verdict === 'failed' ? 'text-rose-300' : 'text-amber-300'}>
                            [{ex.verdict}]
                          </span>{' '}
                          {ex.channel}: {ex.hypothesis} ({ex.metricDelta >= 0 ? '+' : ''}
                          {ex.metricDelta})
                        </div>
                      ))}
                    </div>
                  ) : null}
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => void buildNextSprint(o.id)}
                    className="rounded border border-cyan-400/40 bg-cyan-500/15 px-2.5 py-1 text-[10px] font-semibold text-cyan-200 hover:bg-cyan-500/25 disabled:opacity-50"
                  >
                    {copy.nextSprintBtn}
                  </button>
                </div>
              ))}
            </div>

            {sprintPlan ? (
              <div className="space-y-1 rounded-lg border border-cyan-500/30 bg-cyan-950/30 p-3">
                <div className="font-bold text-cyan-200">
                  {copy.weekWord} {String(sprintPlan.nextWeek)} — {String(sprintPlan.title)}
                </div>
                {((sprintPlan.proposedExperiments as string[]) || []).map((x, i) => (
                  <div key={i} className="flex items-start gap-1.5 text-[11px] text-slate-200">
                    <CheckCircle2 className="mt-0.5 size-3 shrink-0 text-emerald-400" />
                    <span className="break-words">{x}</span>
                  </div>
                ))}
              </div>
            ) : null}

            <div className="grid grid-cols-1 gap-2 border-t border-white/10 pt-2 md:grid-cols-5">
              <select value={expOutcomeId} onChange={(e) => setExpOutcomeId(e.target.value)} className="rounded border border-white/10 bg-slate-950 px-2 py-1 text-white">
                {outcomes.map((o) => (
                  <option key={o.id} value={o.id}>
                    {o.title}
                  </option>
                ))}
              </select>
              <input value={expChannel} onChange={(e) => setExpChannel(e.target.value)} placeholder={copy.channelPh} className="rounded border border-white/10 bg-slate-950 px-2 py-1 text-white" />
              <input value={expHypothesis} onChange={(e) => setExpHypothesis(e.target.value)} placeholder={copy.expPh} className="rounded border border-white/10 bg-slate-950 px-2 py-1 text-white" />
              <select
                value={expVerdict}
                onChange={(e) => setExpVerdict(e.target.value as 'worked' | 'failed' | 'inconclusive')}
                className="rounded border border-white/10 bg-slate-950 px-2 py-1 text-white"
              >
                <option value="worked">{copy.verdictWorked}</option>
                <option value="failed">{copy.verdictFailed}</option>
                <option value="inconclusive">{copy.verdictInconclusive}</option>
              </select>
              <div className="flex gap-1">
                <input value={expDelta} onChange={(e) => setExpDelta(e.target.value)} placeholder="+USD" className="w-20 rounded border border-white/10 bg-slate-950 px-2 py-1 text-white" />
                <button
                  type="button"
                  disabled={busy || !expHypothesis.trim()}
                  onClick={() => void submitExperiment()}
                  className="flex-1 rounded bg-emerald-500 px-2 py-1 font-bold text-slate-950 hover:bg-emerald-400 disabled:opacity-50"
                >
                  {copy.logBtn}
                </button>
              </div>
            </div>
          </div>
        </div>
      ) : null}
    </div>
  )
}
