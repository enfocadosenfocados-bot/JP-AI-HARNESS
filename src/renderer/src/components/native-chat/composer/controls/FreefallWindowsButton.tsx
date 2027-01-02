import React, { useEffect, useRef, useState } from 'react'
import {
  ArrowLeftRight,
  BookOpen,
  Bot as BotIcon,
  Brain,
  Building2,
  Camera,
  Check,
  CheckCircle2,
  Clock,
  Compass,
  Cpu,
  Dna,
  Download,
  Film,
  Globe,
  Loader2,
  Microscope,
  Mic,
  Monitor,
  Package,
  Palette,
  PauseCircle,
  Play,
  Plug,
  Presentation,
  Radio,
  RefreshCw,
  Rocket,
  Send,
  Settings2,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Square,
  Smartphone,
  Store,
  Trash2,
  Video,
  X,
  Zap
} from 'lucide-react'
import { createPortal } from 'react-dom'
import { AndromedaLogo } from '@/components/brand/AndromedaBrand'
import { AndromedaModelPicker, type UnifiedModelItem } from '@/components/brand/AndromedaModelPicker'
import { AndromedaOpenModelOllamaTab } from '@/components/brand/AndromedaOpenModelOllamaTab'
import { useTranslation } from 'react-i18next'
import { AndromedaMcpConnectorsHub } from '@/components/brand/AndromedaMcpConnectorsHub'
import { AndromedaBloodBrowserTab } from '@/components/brand/AndromedaBloodBrowserTab'
import { AndromedaResearchInvestigationTab } from '@/components/brand/AndromedaResearchInvestigationTab'
import { AndromedaCybersecurityTab } from '@/components/brand/AndromedaCybersecurityTab'
import { AndromedaPracticalGuideTab } from '@/components/brand/AndromedaPracticalGuideTab'
import { AndromedaMarketplaceTab } from '@/components/brand/AndromedaMarketplaceTab'
import { AndromedaAppFactoryTab } from '@/components/brand/AndromedaAppFactoryTab'
import { useAndromedaI18n } from '@/i18n/andromeda-i18n'
import { Button } from '@/components/ui/button'
import { createBot, useBots } from '@/lib/bot-catalog'
import { callBotGroupRpc } from '@/lib/bot-group-rpc'
import { refreshBotGroups } from '@/lib/bot-group-list'

const LOCAL_EXECUTION_HOST_ID = 'local' as const

import { bridgeFetch, getBridgeConfig, getBridgeUrl } from '@/lib/andromeda-bridge'
import { AndromedaCloudMobileCard } from '@/components/brand/AndromedaCloudMobileCard'
import { AndromedaPreflightHelper, AndromedaSlashBar } from '@/components/brand/AndromedaSlashBar'
import { AndromedaEpisodicMemoryCard } from '@/components/brand/AndromedaEpisodicMemoryCard'
import { AndromedaWorktreesCard } from '@/components/brand/AndromedaWorktreesCard'
import { AndromedaMassiveSwarmCard } from '@/components/brand/AndromedaMassiveSwarmCard'
function bridgeAssetUrl(path: string): string {
  const base = getBridgeUrl()
  const { token } = getBridgeConfig()
  const abs = path.startsWith('http://') || path.startsWith('https://') ? path : `${base}${path}`
  if (!token) return abs
  const sep = abs.includes('?') ? '&' : '?'
  return `${abs}${sep}token=${encodeURIComponent(token)}`
}

type TabId =
  | 'guide'
  | 'practical-guide'
  | 'marketplace'
  | 'app-factory'
  | 'freefall'
  | 'council'
  | 'org'
  | 'karpathy'
  | 'rag'
  | 'playbooks'
  | 'migrator'
  | 'macros'
  | 'bot-creator'
  | 'learn-skills'
  | 'web-research'
  | 'security'
  | 'canvas-creator'
  | 'gateway-hub'
  | 'super-company'
  | 'setup-auto'
  | 'enterprise'
  | 'video-studio'
  | 'openmodel-ollama'
  | 'mcp-connectors'
  | 'blood-browser'
  | 'research-lab'
  | 'cybersecurity-lab'

type FreefallTaskResponse = {
  ok?: boolean
  report?: string
  actions?: string[]
  doneSummary?: string
  screenshotPath?: string | null
  stdout?: string
  stderr?: string
  error?: string
}

type HitlState = { paused?: boolean; reason?: string; context?: string }
type ScheduleItem = {
  id: string
  name: string
  prompt: string
  scheduleType: 'interval' | 'daily'
  intervalMinutes?: number
  dailyTime?: string
  lastRunAt?: string | null
  lastOk?: boolean | null
}
type SkillItem = { name: string; version?: number; category?: string; procedure?: string; updated_at?: string }
type OrgGroup = {
  id: string
  name: string
  projectPath?: string
  roles?: Array<{ role: string; preset: string; focus: string }>
  lastRunAt?: string | null
}
type PlaybookItem = { id: string; name: string; description: string; defaultInput?: string }
type SandboxPreview = { port: number; name: string; url: string; directory: string; verified200: boolean }

const COUNCIL_MODES = [
  { id: 'monetizacion', label: '💰 Monetización' },
  { id: 'programacion', label: '💻 Programación' },
  { id: 'investigacion', label: '🔬 Investigación' },
  { id: 'growth', label: '📈 Growth & Marketing' },
  { id: 'automatizacion', label: '🤖 Automatización' },
  { id: 'redteam', label: '⚖️ Red Team / Auditoría' }
] as const

export function FreefallWindowsButton({
  onSendToChat,
  listenGlobalEvent = false
}: {
  onSendToChat?: (message: string) => void
  listenGlobalEvent?: boolean
}): React.JSX.Element {
  const [open, setOpen] = useState(false)
  const { tA } = useAndromedaI18n()
  const [tab, setTab] = useState<TabId>('guide')
  const [status, setStatus] = useState<'idle' | 'checking' | 'online' | 'offline'>('idle')
  const [statusDetail, setStatusDetail] = useState('Verificando JP AI HARNESS Bridge...')
  const [autoSendToChat, setAutoSendToChat] = useState(true)
  const [sentNotice, setSentNotice] = useState(false)

  // Tab 1: Freefall + HITL
  const [prompt, setPrompt] = useState('')
  const [provider, setProvider] = useState('deepseek:deepseek-flash')
  const [mode, setMode] = useState<'autonomous' | 'gui'>('autonomous')
  const [maxTurns, setMaxTurns] = useState(15)
  const [busy, setBusy] = useState(false)
  const [report, setReport] = useState('')
  const [rawLog, setRawLog] = useState('')
  const [screenshotTs, setScreenshotTs] = useState<number | null>(null)
  const [hitl, setHitl] = useState<HitlState>({ paused: false })

  // Tab 2: Multi-LLM Council + Global Model Catalog (incl. FreeLLMAPI + Ollama)
  const [modelCatalog, setModelCatalog] = useState<UnifiedModelItem[]>([
    { id: 'auto', label: 'Auto (Mejor disponible)', shortLabel: 'Auto', provider: 'auto', group: 'auto', available: true, connected: true, installed: true }
  ])
  const [globalModel, setGlobalModel] = useState<string>('auto')
  const [councilPreset, setCouncilPreset] = useState<string>('monetizacion')
  const [councilM1, setCouncilM1] = useState<string>('auto')
  const [councilM2, setCouncilM2] = useState<string>('auto')
  const [councilM3, setCouncilM3] = useState<string>('auto')
  const [councilJudge, setCouncilJudge] = useState<string>('auto')
  const [councilTopic, setCouncilTopic] = useState('')
  const [councilReport, setCouncilReport] = useState('')
  const [councilBusy, setCouncilBusy] = useState(false)

  // Voice Engine (faster-whisper STT + edge-tts TTS)
  const [voiceRecording, setVoiceRecording] = useState(false)
  const [voiceBusy, setVoiceBusy] = useState(false)
  const [voiceStatusMsg, setVoiceStatusMsg] = useState('')
  const [voiceAudioUri, setVoiceAudioUri] = useState('')
  const mediaRecRef = React.useRef<MediaRecorder | null>(null)
  const voiceChunksRef = React.useRef<Blob[]>([])

  // Tab 18: Video & YouTube Studio
  const [videoStatus, setVideoStatus] = useState<{
    ffmpeg?: boolean
    edgeTts?: boolean
    falConfigured?: boolean
    engines?: Array<{ id: string; name: string; installed: boolean }>
    renders?: Array<{ filename: string; sizeKb: number; downloadUrl: string }>
  } | null>(null)
  const [videoTitle, setVideoTitle] = useState('')
  const [videoScript, setVideoScript] = useState('')
  const [videoRatio, setVideoRatio] = useState<'16:9' | '9:16'>('9:16')
  const [videoStyle, setVideoStyle] = useState('explainer')
  const [videoVoice, setVideoVoice] = useState('es-CO-SalomeNeural')
  const [videoBusy, setVideoBusy] = useState(false)
  const [videoOut, setVideoOut] = useState('')
  const [videoDownloadUrl, setVideoDownloadUrl] = useState('')
  const [falEndpoint, setFalEndpoint] = useState('fal-ai/flux/schnell')
  const [falPrompt, setFalPrompt] = useState('')

  // Tab 3: Org & Swarm (Council-Driven Bot Groups)
  const [orgGroups, setOrgGroups] = useState<OrgGroup[]>([])
  const [selectedOrgId, setSelectedOrgId] = useState('')
  const [newOrgName, setNewOrgName] = useState('')
  const [newOrgPath, setNewOrgPath] = useState('')
  const [orgObjective, setOrgObjective] = useState('')
  const [orgReport, setOrgReport] = useState('')
  const [orgBusy, setOrgBusy] = useState(false)
  const [orgUseWorktrees, setOrgUseWorktrees] = useState(false)

  // Tab 4: Karpathy Loop
  const [kTarget, setKTarget] = useState('downloads/calc_roi.py')
  const [kEval, setKEval] = useState('python -m unittest downloads/test_calc_roi.py')
  const [kGoal, setKGoal] = useState('Optimizar claridad, validaciones y rendimiento manteniendo 100% de tests en verde')
  const [kIters, setKIters] = useState(2)
  const [kResult, setKResult] = useState('')
  const [kBusy, setKBusy] = useState(false)

  // Tab 5: RAG & Smart Router + Telemetry + Local LLMs
  const [ragQuery, setRagQuery] = useState('')
  const [ragDept, setRagDept] = useState('all')
  const [ragRole, setRagRole] = useState('ceo')
  const [ragOutput, setRagOutput] = useState('')
  const [routerPrompt, setRouterPrompt] = useState('')
  const [routerOutput, setRouterOutput] = useState('')
  const [telemetry, setTelemetry] = useState<Record<string, unknown> | null>(null)
  const [localLlms, setLocalLlms] = useState<Record<string, unknown> | null>(null)

  // Tab 6: Playbooks & Live Sandbox + Reverse API + Clipy Video Q&A
  const [playbooks, setPlaybooks] = useState<PlaybookItem[]>([])
  const [pbInput, setPbInput] = useState('')
  const [pbOutput, setPbOutput] = useState('')
  const [pbBusy, setPbBusy] = useState(false)
  const [sandboxDir, setSandboxDir] = useState('downloads')
  const [previews, setPreviews] = useState<SandboxPreview[]>([])
  const [revUrl, setRevUrl] = useState('')
  const [revGoal, setRevGoal] = useState('Extraer endpoints principales y generar cliente Python')
  const [clipyUrl, setClipyUrl] = useState('')
  const [clipyQ, setClipyQ] = useState('')
  const [buUrl, setBuUrl] = useState('')
  const [buTask, setBuTask] = useState('')
  const [toolOut, setToolOut] = useState('')

  // Tab 7: Migrator + Cron + Remote + Watchdog
  const [migrateOutput, setMigrateOutput] = useState('')
  const [pairingCode, setPairingCode] = useState('')
  const [schedules, setSchedules] = useState<ScheduleItem[]>([])
  const [cronName, setCronName] = useState('')
  const [cronPrompt, setCronPrompt] = useState('')
  const [watchdogInfo, setWatchdogInfo] = useState<Record<string, unknown> | null>(null)
  const [tgToken, setTgToken] = useState('')
  const [remoteStatus, setRemoteStatus] = useState('')

  // Tab 9: Creador de Bots & Grupos por Prompt + Arquitecto Empresarial Automático
  const [archGoal, setArchGoal] = useState('')
  const [archCompany, setArchCompany] = useState('')
  const [archCount, setArchCount] = useState(10)
  const [archBusy, setArchBusy] = useState(false)
  const [bcPrompt, setBcPrompt] = useState('')
  const [bcGroupName, setBcGroupName] = useState('')
  const [bcCreateGroup, setBcCreateGroup] = useState(true)
  const [bcAgent, setBcAgent] = useState<'opencode2' | 'claude' | 'codex' | 'antigravity'>('opencode2')
  const [bcBusy, setBcBusy] = useState(false)
  const [bcLog, setBcLog] = useState('')
  const existingBots = useBots()

  // Tab 12: Seguridad AppSec (Auditoría Defensiva SAST/OWASP)
  const [secPath, setSecPath] = useState('services/freefall-windows/src')
  const [secGroup, setSecGroup] = useState('')
  const [secBusy, setSecBusy] = useState(false)
  const [secScore, setSecScore] = useState<number | null>(null)
  const [secOutput, setSecOutput] = useState('')

  // Tab 13: Canvas / A2UI + Creator Mode + Slides
  const [cmName, setCmName] = useState('')
  const [cmPrompt, setCmPrompt] = useState('')
  const [cmBusy, setCmBusy] = useState(false)
  const [slideTopic, setSlideTopic] = useState('')
  const [slideNotes, setSlideNotes] = useState('')
  const [slideCount, setSlideCount] = useState(6)
  const [slideBusy, setSlideBusy] = useState(false)
  const [canvasHtml, setCanvasHtml] = useState('')
  const [pluginsList, setPluginsList] = useState<Array<{ slug: string; name: string; html?: string }>>([])
  const [cmMsg, setCmMsg] = useState('')

  // Tab 14: Gateway Omnicanal (Idempotencia) + Andromeda Hub
  const [gwStatus, setGwStatus] = useState<{
    channels?: Array<{ id: string; name: string; protocol: string }>
    inboxCount?: number
    idempotencyKeysTracked?: number
    recentMessages?: Array<{ id: string; channel: string; sender: string; text: string; targetBot: string; idempotencyKey: string }>
  } | null>(null)
  const [gwChannel, setGwChannel] = useState('whatsapp')
  const [gwSender, setGwSender] = useState('CEO-Movil')
  const [gwText, setGwText] = useState('')
  const [gwIdemKey, setGwIdemKey] = useState('')
  const [gwTargetBot, setGwTargetBot] = useState('')
  const [gwLog, setGwLog] = useState('')
  const [hubCatalog, setHubCatalog] = useState<{
    skillsCount?: number
    pluginsCount?: number
    skills?: Array<{ slug: string; size: number }>
    plugins?: Array<{ slug: string; name: string }>
  } | null>(null)

  // Tab 15: Creador Super Empresa (Rust + Investigación + Skills + Progreso/ETA + Auto-Mejora)
  const [scGoal, setScGoal] = useState('')
  const [scCompany, setScCompany] = useState('')
  const [scBotCount, setScBotCount] = useState(8)
  const [scPillars, setScPillars] = useState(3)
  const [scRefreshHours, setScRefreshHours] = useState(72)
  const [scWeb, setScWeb] = useState(true)
  const [scYt, setScYt] = useState(true)
  const [scPdf, setScPdf] = useState(true)
  const [scJobId, setScJobId] = useState<string | null>(null)
  const [scJob, setScJob] = useState<{
    status?: string
    progress?: number
    phase?: string
    elapsedSeconds?: number
    etaSeconds?: number
    engineUsed?: string
    logs?: string[]
    error?: string | null
    result?: {
      groupName?: string
      botCount?: number
      bots?: Array<{ name: string; nickname: string; displayName: string; slug: string; prompt: string; skills: string[]; avatar: string }>
      deployedBots?: Array<{ id?: string; folder?: string; name?: string; skills?: string[] }>
      promptText?: string
      skills?: Array<{ slug: string; topic: string; sourcesCount: number }>
      sourcesCount?: number
      cleanup?: { removed_files?: number; freed_mb?: number; engine?: string }
    } | null
  } | null>(null)
  const [scDeploying, setScDeploying] = useState(false)
  const [scDeployLog, setScDeployLog] = useState('')
  const [scRecentJobs, setScRecentJobs] = useState<
    Array<{
      jobId?: string
      status?: string
      goal?: string
      companyName?: string
      progress?: number
      phase?: string
      elapsedSeconds?: number
      etaSeconds?: number
      engineUsed?: string
      logs?: string[]
      error?: string | null
      createdAt?: string
      result?: {
        groupName?: string
        botCount?: number
        bots?: Array<{ name: string; nickname: string; displayName: string; slug: string; prompt: string; skills: string[]; avatar: string }>
        deployedBots?: Array<{ id?: string; folder?: string; name?: string; skills?: string[] }>
        promptText?: string
        skills?: Array<{ slug: string; topic: string; sourcesCount: number }>
        sourcesCount?: number
        cleanup?: { removed_files?: number; freed_mb?: number; engine?: string }
      } | null
    }>
  >([])
  const [scRefreshingId, setScRefreshingId] = useState<string | null>(null)
  const [scDeletingId, setScDeletingId] = useState<string | null>(null)
  const [scScheduleMsg, setScScheduleMsg] = useState('')
  const [scSchedules, setScSchedules] = useState<
    Array<{
      id: string
      groupName: string
      goal: string
      intervalHours: number
      lastRunAt?: string
      nextRunAt?: string
      runsCount?: number
      lastStatus?: string
      lastRefreshedSkills?: Array<{ skillSlug?: string; sources?: number; targetLanguage?: string }>
    }>
  >([])
  const [scRefreshJobId, setScRefreshJobId] = useState<string | null>(null)
  const [scRefreshJob, setScRefreshJob] = useState<{
    jobId?: string
    scheduleId?: string
    groupName?: string
    status?: string
    progress?: number
    phase?: string
    currentPillar?: number
    totalPillars?: number
    elapsedSeconds?: number
    etaSeconds?: number
    logs?: string[]
    refreshedSkills?: Array<{ skillSlug?: string; sources?: number; targetLanguage?: string }>
    errors?: string[]
  } | null>(null)

  // Tab 16: Automatización Setup (Navegador guiado + HITL con auto-detección)
  const [saGoal, setSaGoal] = useState('')
  const [saCompany, setSaCompany] = useState('')
  const [saCatalog, setSaCatalog] = useState<Array<{ id: string; name: string; url: string; category: string }>>([])
  const [saSelectedPlats, setSaSelectedPlats] = useState<string[]>([])
  const [saSteps, setSaSteps] = useState<
    Array<{ id: string; platform: string; category: string; url: string; action: string; requiresHuman?: boolean; status: string }>
  >([])
  const [saPlanning, setSaPlanning] = useState(false)
  const [saSessionId, setSaSessionId] = useState<string | null>(null)
  const [saSession, setSaSession] = useState<{
    status?: string
    currentStepIndex?: number
    steps?: Array<{ id: string; platform: string; category: string; url: string; action: string; status: string }>
    humanGate?: { type: string; platform: string; reason: string; instruction: string } | null
    logs?: string[]
    error?: string | null
  } | null>(null)
  const [saCustomName, setSaCustomName] = useState('')
  const [saCustomUrl, setSaCustomUrl] = useState('')

  // Tab 17: Enterprise (Vault AES-256, Finanzas ROI & P&L, Knowledge Graph, Audit Trail, Mi Licencia)
  const [entSub, setEntSub] = useState<'vault' | 'finance' | 'kg' | 'audit' | 'license'>('vault')
  const [entWs, setEntWs] = useState('')
  const kgTimerRef = useRef<number | null>(null)
  const kgReqSeqRef = useRef(0)
  const [vService, setVService] = useState('')
  const [vKeyName, setVKeyName] = useState('API_KEY')
  const [vValue, setVValue] = useState('')
  const [vSecrets, setVSecrets] = useState<Array<{ id: number; workspace: string; service: string; keyName: string; masked: string; algo: string }>>([])
  const [fCat, setFCat] = useState('revenue')
  const [fAmt, setFAmt] = useState('')
  const [fNote, setFNote] = useState('')
  const [fSummary, setFSummary] = useState<{
    revenueUsd?: number
    totalCostsUsd?: number
    netProfitUsd?: number
    marginPct?: number
    roiPct?: number
    entries?: Array<{ id: number; workspace: string; category: string; amountUsd: number; note: string; createdAt: string }>
  } | null>(null)
  const [kgBot, setKgBot] = useState('')
  const [kgKind, setKgKind] = useState('lesson')
  const [kgTitle, setKgTitle] = useState('')
  const [kgContent, setKgContent] = useState('')
  const [kgSearch, setKgSearch] = useState('')
  const [kgNodes, setKgNodes] = useState<Array<{ id: number; workspace: string; authorBot: string; kind: string; title: string; content: string }>>([])
  const [auditEvents, setAuditEvents] = useState<Array<{ id: number; workspace: string; actor: string; action: string; status: string; summary: string; createdAt: string }>>([])
  const [licKeyInput, setLicKeyInput] = useState('')
  const [licStatus, setLicStatus] = useState<{ plan?: string; active?: boolean; tenant?: string; licenseKeyMasked?: string; entitlements?: { features?: string[] } } | null>(null)
  const [tokenSaver, setTokenSaver] = useState<{ installed?: boolean; version?: string; statusText?: string } | null>(null)
  const [entMsg, setEntMsg] = useState('')

  // Tab 0: Guía Maestro Autónomo (Copiloto conectado a los 17 módulos)
  const [guideState, setGuideState] = useState<{
    stage?: string
    messages?: Array<{ id: string; role: string; text: string; toolResult?: { tool?: string; ok?: boolean; html?: string } }>
    quickReplies?: string[]
    recommendedTools?: string[]
    actionPlan?: Array<{ id: string; title: string; tool: string; reason: string; status: string; resultSummary?: string }>
  } | null>(null)
  const [guideInput, setGuideInput] = useState('')
  const [guideBusy, setGuideBusy] = useState(false)

  // Tab 10: Aprendizaje Skills (PDF, YouTube, libros, fotos, videos, texto)
  const [lsName, setLsName] = useState('')
  const [lsUrls, setLsUrls] = useState('')
  const [lsText, setLsText] = useState('')
  const [lsFiles, setLsFiles] = useState<Array<{ name: string; contentBase64: string }>>([])
  const [lsTargetGroup, setLsTargetGroup] = useState('')
  const [lsBusy, setLsBusy] = useState(false)
  const [lsOutput, setLsOutput] = useState('')

  // Tab 11: Investigador Web Autónomo -> Skills + Auto-Limpieza + Ecosystem Status
  const [wrTopic, setWrTopic] = useState('')
  const [wrWeb, setWrWeb] = useState(true)
  const [wrYt, setWrYt] = useState(true)
  const [wrPdf, setWrPdf] = useState(true)
  const [wrTargetGroup, setWrTargetGroup] = useState('')
  const [wrBusy, setWrBusy] = useState(false)
  const { i18n } = useTranslation()
  const detectedUiLang = (i18n.language || 'es').split('-')[0].toLowerCase()
  const defaultTargetLang = ['es', 'en', 'pt', 'fr', 'de', 'zh', 'ja'].includes(detectedUiLang) ? detectedUiLang : 'es'
  const [wrTargetLang, setWrTargetLang] = useState(defaultTargetLang)
  const [wrSearchLangs, setWrSearchLangs] = useState<string[]>(['es', 'en', 'zh', 'fr', 'de'])
  const [wrBaidu, setWrBaidu] = useState(true)
  const [wrUseBrowser, setWrUseBrowser] = useState(true)
  const [wrOutput, setWrOutput] = useState('')
  useEffect(() => {
    const onLang = (ev: Event): void => {
      const code = String((ev as CustomEvent<string>).detail || 'es').split('-')[0].toLowerCase()
      if (['es', 'en', 'pt', 'fr', 'de', 'zh', 'ja'].includes(code)) setWrTargetLang(code)
    }
    window.addEventListener('andromeda:language-changed', onLang)
    return () => window.removeEventListener('andromeda:language-changed', onLang)
  }, [])
  const [ecoStatus, setEcoStatus] = useState<Record<string, unknown> | null>(null)

  // Tab 8: Macros & Skills + Google Skills + MCP/DeskDive
  const [macroName, setMacroName] = useState('')
  const [macroDesc, setMacroDesc] = useState('')
  const [macroRecording, setMacroRecording] = useState(false)
  const [macroMsg, setMacroMsg] = useState('')
  const [skills, setSkills] = useState<SkillItem[]>([])
  const [googleSkills, setGoogleSkills] = useState<Array<{ name: string; description: string; installed: boolean }>>([])
  const [mcpStatus, setMcpStatus] = useState<Record<string, unknown> | null>(null)

  const onTabSelectRef = useRef<((next: TabId) => Promise<void>) | null>(null)
  useEffect(() => {
    if (!listenGlobalEvent) return
    const handler = (ev: Event): void => {
      const raw = (ev as CustomEvent<string | { tab?: TabId; sub?: string }>).detail
      const targetTab = (typeof raw === 'string' ? raw : raw?.tab) as TabId | undefined
      const targetSub = typeof raw === 'object' && raw?.sub ? raw.sub : undefined
      setOpen(true)
      void checkFreefall()
      if (targetTab) {
        void onTabSelectRef.current?.(targetTab)
      }
      if (targetTab === 'enterprise' && targetSub && ['vault', 'finance', 'kg', 'audit', 'license'].includes(targetSub)) {
        setEntSub(targetSub as 'vault' | 'finance' | 'kg' | 'audit' | 'license')
      }
    }
    window.addEventListener('andromeda:open-tab', handler)
    return () => window.removeEventListener('andromeda:open-tab', handler)
  }, [listenGlobalEvent])

  useEffect(() => {
    if (!open || tab !== 'enterprise') return
    const q = entWs ? `?workspace=${encodeURIComponent(entWs)}` : ''
    void (async () => {
      try {
        const [v, f, k, a] = await Promise.all([
          bridgeFetch(`/vault/list${q}`).then((r) => r.json()).catch(() => ({})),
          bridgeFetch(`/finance/summary${q}`).then((r) => r.json()).catch(() => ({})),
          bridgeFetch(`/kg/graph${q}`).then((r) => r.json()).catch(() => ({})),
          bridgeFetch(`/audit/events${q}`).then((r) => r.json()).catch(() => ({}))
        ])
        if (v.secrets) setVSecrets(v.secrets)
        if (f.ok !== undefined) setFSummary(f)
        if (k.nodes) setKgNodes(k.nodes)
        if (a.events) setAuditEvents(a.events)
      } catch {
        // ignore transient offline
      }
    })()
  }, [open, tab, entWs])

  useEffect(() => {
    if (!open || tab !== 'guide' || guideState) return
    void (async () => {
      try {
        const g = (await (await bridgeFetch(`/guide/state`)).json()) as { ok?: boolean; state?: typeof guideState }
        if (g.ok && g.state) setGuideState(g.state)
      } catch {
        // ignore offline
      }
    })()
  }, [open, tab, guideState])

  useEffect(() => {
    if (!open) return
    const loadCatalog = async (forceRefresh = false): Promise<void> => {
      try {
        const mc = (await (await bridgeFetch(forceRefresh ? `/models/catalog?refresh=1` : `/models/catalog`)).json()) as {
          ok?: boolean
          selectedModel?: string
          models?: UnifiedModelItem[]
        }
        if (mc.ok && mc.models && mc.models.length > 0) setModelCatalog(mc.models)
        if (mc.selectedModel) setGlobalModel((prev) => (prev === 'auto' ? mc.selectedModel || prev : prev))
      } catch {
        // ignore offline
      }
    }
    void loadCatalog()
    const onModelsUpdated = (): void => {
      void loadCatalog()
    }
    const onSelectModel = (ev: Event): void => {
      const mid = (ev as CustomEvent<string>).detail
      if (mid) setGlobalModel(mid)
    }
    window.addEventListener('andromeda:models-updated', onModelsUpdated)
    window.addEventListener('andromeda:select-model', onSelectModel)
    return () => {
      window.removeEventListener('andromeda:models-updated', onModelsUpdated)
      window.removeEventListener('andromeda:select-model', onSelectModel)
    }
  }, [open])

  const toggleGuideVoice = async (): Promise<void> => {
    if (voiceRecording && mediaRecRef.current) {
      mediaRecRef.current.stop()
      setVoiceRecording(false)
      setVoiceStatusMsg('⏳ Transcribiendo audio local (faster-whisper) y ejecutando...')
      return
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      voiceChunksRef.current = []
      const mr = new MediaRecorder(stream)
      mediaRecRef.current = mr
      mr.ondataavailable = (ev) => {
        if (ev.data.size > 0) voiceChunksRef.current.push(ev.data)
      }
      mr.onstop = () => {
        stream.getTracks().forEach((t) => t.stop())
        const blob = new Blob(voiceChunksRef.current, { type: 'audio/webm' })
        const reader = new FileReader()
        reader.onloadend = async () => {
          setVoiceBusy(true)
          try {
            const res = await bridgeFetch(`/voice/command`, {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({
                audioBase64: reader.result,
                filename: 'desktop.webm',
                modelId: globalModel,
                speakReply: true
              })
            })
            const d = (await res.json()) as {
              ok?: boolean
              transcript?: string
              audioDataUri?: string
              state?: typeof guideState
              error?: string
            }
            if (d.state) setGuideState(d.state)
            if (d.audioDataUri) setVoiceAudioUri(d.audioDataUri)
            setVoiceStatusMsg(d.ok ? `Escuchado: "${d.transcript ?? ''}"` : `Error: ${d.error ?? 'Error de voz'}`)
          } catch (err) {
            setVoiceStatusMsg(`Error de voz: ${err instanceof Error ? err.message : String(err)}`)
          } finally {
            setVoiceBusy(false)
          }
        }
        reader.readAsDataURL(blob)
      }
      mr.start()
      setVoiceRecording(true)
      setVoiceStatusMsg('🔴 Grabando tu voz... haz clic de nuevo para enviar.')
    } catch {
      setVoiceStatusMsg('⚠️ No se pudo acceder al micrófono del dispositivo.')
    }
  }

  const sendGuideMessage = async (textOverride?: string): Promise<void> => {
    const clean = (textOverride ?? guideInput).trim()
    if (!clean || guideBusy) return
    setGuideBusy(true)
    if (!textOverride) setGuideInput('')
    const tempUserId = `u_tmp_${Date.now()}`
    const tempBotId = `a_tmp_${Date.now()}`
    setGuideState((prev) => ({
      ...(prev ?? {}),
      messages: [
        ...(prev?.messages ?? []),
        { id: tempUserId, role: 'user', text: clean },
        { id: tempBotId, role: 'assistant', text: '' }
      ]
    }))
    try {
      const res = await bridgeFetch(`/guide/chat-stream`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: clean, modelId: globalModel })
      })
      if (res.ok && res.body) {
        const reader = res.body.getReader()
        const decoder = new TextDecoder('utf-8')
        let buf = ''
        let acc = ''
        let gotDone = false
        while (true) {
          const { value, done } = await reader.read()
          if (done) break
          buf += decoder.decode(value, { stream: true })
          const lines = buf.split('\n')
          buf = lines.pop() || ''
          for (const rawLine of lines) {
            const line = rawLine.trim()
            if (!line.startsWith('data:')) continue
            try {
              const ev = JSON.parse(line.slice(5).trim()) as {
                type?: string
                delta?: string
                state?: typeof guideState
              }
              if (ev.type === 'token' && ev.delta) {
                acc += ev.delta
                const snap = acc
                setGuideState((prev) => ({
                  ...(prev ?? {}),
                  messages: (prev?.messages ?? []).map((m) =>
                    m.id === tempBotId ? { ...m, text: snap } : m
                  )
                }))
              } else if (ev.type === 'done' && ev.state) {
                gotDone = true
                setGuideState(ev.state)
              }
            } catch {
              // ignore partial SSE
            }
          }
        }
        if (gotDone) return
      }
      // Fallback to non-streaming endpoint
      const fb = await bridgeFetch(`/guide/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: clean, modelId: globalModel })
      })
      const d = (await fb.json()) as { ok?: boolean; state?: typeof guideState }
      if (d.ok && d.state) setGuideState(d.state)
    } catch {
      const fb = await bridgeFetch(`/guide/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: clean, modelId: globalModel })
      })
      const d = (await fb.json()) as { ok?: boolean; state?: typeof guideState }
      if (d.ok && d.state) setGuideState(d.state)
    } finally {
      setGuideBusy(false)
    }
  }

  useEffect(() => {
    if (!open || !busy) return
    const timer = window.setInterval(async () => {
      try {
        const res = await bridgeFetch(`/hitl/status`)
        if (res.ok) setHitl((await res.json()) as HitlState)
      } catch {
        // ignore
      }
    }, 1800)
    return () => window.clearInterval(timer)
  }, [open, busy])

  useEffect(() => {
    if (!open || !scJobId) return
    const timer = window.setInterval(async () => {
      try {
        const res = await bridgeFetch(`/super-company/status/${scJobId}`)
        if (res.ok) {
          const d = (await res.json()) as { ok?: boolean; job?: typeof scJob }
          if (d.ok && d.job) {
            setScJob(d.job)
            if (d.job.status === 'completed' || d.job.status === 'failed') {
              setScJobId(null)
              const [schRes, jobsRes] = await Promise.all([
                bridgeFetch(`/super-company/schedules`).then((r) => r.json()).catch(() => ({})),
                bridgeFetch(`/super-company/jobs`).then((r) => r.json()).catch(() => ({}))
              ])
              setScSchedules((schRes as { schedules?: typeof scSchedules }).schedules ?? [])
              setScRecentJobs((jobsRes as { jobs?: typeof scRecentJobs }).jobs ?? [])
            }
          } else {
            setScJobId(null)
          }
        }
      } catch {
        // ignore transient poll error
      }
    }, 1200)
    return () => window.clearInterval(timer)
  }, [open, scJobId])

  useEffect(() => {
    if (!open || !scRefreshJobId) return
    const timer = window.setInterval(async () => {
      try {
        const res = await bridgeFetch(`/super-company/refresh-status?jobId=${encodeURIComponent(scRefreshJobId)}`)
        if (res.ok) {
          const d = (await res.json()) as { ok?: boolean; job?: typeof scRefreshJob }
          if (d.ok && d.job) {
            setScRefreshJob(d.job)
            if (d.job.status === 'completed' || d.job.status === 'error') {
              setScRefreshJobId(null)
              setScRefreshingId(null)
              window.dispatchEvent(new Event('andromeda:activity-refresh'))
              const sch = (await (await bridgeFetch(`/super-company/schedules`)).json()) as { schedules?: typeof scSchedules }
              setScSchedules(sch.schedules ?? [])
              const cnt = d.job.refreshedSkills?.length ?? 0
              setScScheduleMsg(
                d.job.status === 'completed'
                  ? detectedUiLang === 'en'
                    ? `Updated ${cnt} skill(s) for ${d.job.groupName || ''}.`
                    : `Se actualizaron ${cnt} skill(s) de ${d.job.groupName || ''}.`
                  : d.job.phase || (detectedUiLang === 'en' ? 'Refresh failed.' : 'Error al refrescar.')
              )
            }
          } else {
            setScRefreshJobId(null)
            setScRefreshingId(null)
          }
        }
      } catch {
        // transient poll error
      }
    }, 1500)
    return () => window.clearInterval(timer)
  }, [open, scRefreshJobId, detectedUiLang])

  const attachSuperCompanyJob = async (payload: { jobId: string; companyName?: string; goal?: string }): Promise<void> => {
    if (!payload.jobId) return
    if (payload.companyName) setScCompany(payload.companyName)
    if (payload.goal) setScGoal(payload.goal)
    setScDeployLog('')
    setScJobId(payload.jobId)
    setScJob({
      status: 'running',
      progress: 8,
      phase: detectedUiLang === 'en' ? 'Connecting to Super Company pipeline...' : 'Conectando con pipeline de Super Empresa...',
      elapsedSeconds: 0,
      etaSeconds: 55,
      logs: [
        detectedUiLang === 'en'
          ? `Attached live Super Company job ${payload.jobId} (${payload.companyName || 'Studio'})`
          : `Job Super Empresa ${payload.jobId} conectado en vivo (${payload.companyName || 'Studio'})`
      ]
    })
    setTab('super-company')
    try {
      const [statusRes, schRes, jobsRes] = await Promise.all([
        bridgeFetch(`/super-company/status/${payload.jobId}`).then((r) => r.json()).catch(() => null),
        bridgeFetch(`/super-company/schedules`).then((r) => r.json()).catch(() => ({})),
        bridgeFetch(`/super-company/jobs`).then((r) => r.json()).catch(() => ({}))
      ])
      if (statusRes && (statusRes as { ok?: boolean; job?: typeof scJob }).ok && (statusRes as { job?: typeof scJob }).job) {
        const j = (statusRes as { job: NonNullable<typeof scJob> }).job
        setScJob(j)
        if (j.status === 'completed' || j.status === 'failed') setScJobId(null)
      }
      setScSchedules((schRes as { schedules?: typeof scSchedules }).schedules ?? [])
      setScRecentJobs((jobsRes as { jobs?: typeof scRecentJobs }).jobs ?? [])
    } catch {
      // polling effect will retry
    }
  }

  useEffect(() => {
    const handler = (ev: Event): void => {
      const detail = (ev as CustomEvent<{ jobId?: string; companyName?: string; goal?: string }>).detail
      if (detail?.jobId) {
        setOpen(true)
        void attachSuperCompanyJob({ jobId: detail.jobId, companyName: detail.companyName, goal: detail.goal })
      }
    }
    window.addEventListener('andromeda:attach-super-company-job', handler)
    return () => window.removeEventListener('andromeda:attach-super-company-job', handler)
  }, [detectedUiLang])

  useEffect(() => {
    if (!open || !saSessionId) return
    const timer = window.setInterval(async () => {
      try {
        const res = await bridgeFetch(`/setup/status/${saSessionId}`)
        if (res.ok) {
          const d = (await res.json()) as { ok?: boolean; session?: typeof saSession }
          if (d.ok && d.session) {
            setSaSession(d.session)
            if (d.session.steps) setSaSteps(d.session.steps)
            if (d.session.status === 'completed' || d.session.status === 'failed' || d.session.status === 'stopped') {
              setSaSessionId(null)
            }
          }
        }
      } catch {
        // ignore
      }
    }, 1500)
    return () => window.clearInterval(timer)
  }, [open, saSessionId])

  const checkFreefall = async (): Promise<void> => {
    setStatus('checking')
    try {
      const res = await bridgeFetch(`/health`, { signal: AbortSignal.timeout(2000) })
      if (res.ok) {
        const data = (await res.json()) as { metrics?: { width?: number; height?: number }; activeWindow?: string }
        setStatus('online')
        setStatusDetail(
          `Conectado (${data.metrics?.width ?? 1920}x${data.metrics?.height ?? 1080})${data.activeWindow ? ` · ${data.activeWindow}` : ''}`
        )
        return
      }
    } catch {
      // offline
    }
    setStatus('offline')
    setStatusDetail('Puente apagado. Abre INICIAR_FREEFALL_WINDOWS.bat o INICIAR_JP_AI_HARNESS.bat.')
  }

  const pushToChat = (header: string, body: string): void => {
    if (!onSendToChat || !body.trim()) return
    onSendToChat(`${header}\n\n${body.trim()}`)
    setSentNotice(true)
    window.setTimeout(() => setSentNotice(false), 3000)
  }

  const onTabSelect = async (next: TabId): Promise<void> => {
    setTab(next)
    try {
      if (next === 'guide') {
        const g = (await (await bridgeFetch(`/guide/state`)).json()) as { ok?: boolean; state?: typeof guideState }
        if (g.ok && g.state) setGuideState(g.state)
      } else if (next === 'org') {
        const d = (await (await bridgeFetch(`/org/groups`)).json()) as { groups?: OrgGroup[] }
        setOrgGroups(d.groups ?? [])
        if (!selectedOrgId && d.groups?.[0]) setSelectedOrgId(d.groups[0].id)
      } else if (next === 'rag') {
        const [tel, llms] = await Promise.all([
          bridgeFetch(`/telemetry/summary`).then((r) => r.json()) as Promise<Record<string, unknown>>,
          bridgeFetch(`/local-llms`).then((r) => r.json()) as Promise<Record<string, unknown>>
        ])
        setTelemetry(tel)
        setLocalLlms(llms)
      } else if (next === 'playbooks') {
        const [p, s] = await Promise.all([
          bridgeFetch(`/playbooks`).then((r) => r.json()) as Promise<{ playbooks?: PlaybookItem[] }>,
          bridgeFetch(`/sandbox/list`).then((r) => r.json()) as Promise<{ previews?: SandboxPreview[] }>
        ])
        setPlaybooks(p.playbooks ?? [])
        setPreviews(s.previews ?? [])
      } else if (next === 'migrator') {
        const [sc, wd, rm] = await Promise.all([
          bridgeFetch(`/schedules`).then((r) => r.json()) as Promise<{ schedules?: ScheduleItem[] }>,
          bridgeFetch(`/watchdog/status`).then((r) => r.json()) as Promise<Record<string, unknown>>,
          bridgeFetch(`/remote/config`).then((r) => r.json()) as Promise<{ telegramConfigured?: boolean; webhookSecret?: string }>
        ])
        setSchedules(sc.schedules ?? [])
        setWatchdogInfo(wd)
        setRemoteStatus(`Telegram: ${rm.telegramConfigured ? '✅ Configurado' : 'Sin token'} · Webhook secret: ${rm.webhookSecret ?? 'jp-harness-local'}`)
      } else if (next === 'macros') {
        const [m, sk, gsk, mcp] = await Promise.all([
          bridgeFetch(`/macro/status`).then((r) => r.json()) as Promise<{ recording?: boolean }>,
          bridgeFetch(`/skills`).then((r) => r.json()) as Promise<{ skills?: SkillItem[] }>,
          bridgeFetch(`/skills/google`).then((r) => r.json()) as Promise<{ skills?: Array<{ name: string; description: string; installed: boolean }> }>,
          bridgeFetch(`/deskdive/status`).then((r) => r.json()) as Promise<Record<string, unknown>>
        ])
        setMacroRecording(Boolean(m.recording))
        setSkills(sk.skills ?? [])
        setGoogleSkills(gsk.skills ?? [])
        setMcpStatus(mcp)
      } else if (next === 'canvas-creator') {
        const pl = (await (await bridgeFetch(`/plugins/list`)).json()) as {
          plugins?: Array<{ slug: string; name: string; html?: string }>
        }
        setPluginsList(pl.plugins ?? [])
        if (!canvasHtml && pl.plugins?.[0]?.html) setCanvasHtml(pl.plugins[0].html)
      } else if (next === 'gateway-hub') {
        const [gw, hub] = await Promise.all([
          bridgeFetch(`/gateway/status`).then((r) => r.json()) as Promise<typeof gwStatus>,
          bridgeFetch(`/hub/catalog`).then((r) => r.json()) as Promise<typeof hubCatalog>
        ])
        setGwStatus(gw)
        setHubCatalog(hub)
      } else if (next === 'super-company') {
        const [schRes, jobsRes, rfRes] = await Promise.all([
          bridgeFetch(`/super-company/schedules`).then((r) => r.json()).catch(() => ({})),
          bridgeFetch(`/super-company/jobs`).then((r) => r.json()).catch(() => ({})),
          bridgeFetch(`/super-company/refresh-jobs`).then((r) => r.json()).catch(() => ({}))
        ])
        setScSchedules((schRes as { schedules?: typeof scSchedules }).schedules ?? [])
        const activeRf = (rfRes as { activeJob?: NonNullable<typeof scRefreshJob> | null }).activeJob
        if (activeRf?.jobId && !scRefreshJobId) {
          setScRefreshJobId(activeRf.jobId)
          setScRefreshingId(activeRf.scheduleId || null)
          setScRefreshJob(activeRf)
        }
        const jobsList = ((jobsRes as { jobs?: typeof scRecentJobs }).jobs ?? [])
        setScRecentJobs(jobsList)
        const running = jobsList.find((j) => j.status === 'running' && j.jobId)
        if (!scJobId && running?.jobId) {
          setScJobId(running.jobId)
          setScJob(running)
          if (running.companyName) setScCompany(running.companyName)
          if (running.goal) setScGoal(running.goal)
        } else if (!scJob && jobsList[0]) {
          setScJob(jobsList[0])
        }
      } else if (next === 'setup-auto') {
        const cat = (await (await bridgeFetch(`/setup/catalog`)).json()) as { platforms?: typeof saCatalog }
        setSaCatalog(cat.platforms ?? [])
      } else if (next === 'enterprise') {
        const [vl, fn, kg, au, lc, ts] = await Promise.all([
          bridgeFetch(`/vault/list${entWs ? `?workspace=${encodeURIComponent(entWs)}` : ""}`).then((r) => r.json()) as Promise<{ secrets?: typeof vSecrets }>,
          bridgeFetch(`/finance/summary${entWs ? `?workspace=${encodeURIComponent(entWs)}` : ""}`).then((r) => r.json()) as Promise<typeof fSummary>,
          bridgeFetch(`/kg/graph${entWs ? `?workspace=${encodeURIComponent(entWs)}` : ""}`).then((r) => r.json()) as Promise<{ nodes?: typeof kgNodes }>,
          bridgeFetch(`/audit/events${entWs ? `?workspace=${encodeURIComponent(entWs)}` : ""}`).then((r) => r.json()) as Promise<{ events?: typeof auditEvents }>,
          bridgeFetch(`/license/status`).then((r) => r.json()) as Promise<typeof licStatus>,
          bridgeFetch(`/token-saver/status`).then((r) => r.json()) as Promise<typeof tokenSaver>
        ])
        setVSecrets(vl.secrets ?? [])
        setFSummary(fn)
        setKgNodes(kg.nodes ?? [])
        setAuditEvents(au.events ?? [])
        setLicStatus(lc)
        setTokenSaver(ts)
      }
      if (next === 'video-studio') {
        const vs = (await (await bridgeFetch(`/video/status`)).json()) as typeof videoStatus
        setVideoStatus(vs)
      }
    } catch {
      // ignore offline
    }
  }
  onTabSelectRef.current = onTabSelect

  const runTask = async (): Promise<void> => {
    const clean = prompt.trim()
    if (!clean) return
    setBusy(true)
    setHitl({ paused: false })
    setReport(`Ejecutando en Windows: "${clean}"...`)
    setRawLog('')
    try {
      const res = await bridgeFetch(`/run-task`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ prompt: clean, provider, maxTurns, mode, live: true })
      })
      const data = (await res.json()) as FreefallTaskResponse
      if (data.screenshotPath) setScreenshotTs(Date.now())
      setRawLog([data.stdout?.trim(), data.stderr?.trim()].filter(Boolean).join('\n\n'))
      const text = data.report?.trim() || (data.ok ? data.doneSummary || '✅ Completado' : '')
      if (text) {
        setReport(text)
        if (autoSendToChat && onSendToChat) pushToChat(`🖥️ **[Freefall Windows]**\n**Tarea:** ${clean}`, text)
      } else {
        setReport(`⚠️ ${data.error || 'Error ejecutando Freefall.'}`)
      }
    } catch {
      setStatus('offline')
      setReport('No se pudo conectar al puente ANDROMEDA OS.')
    } finally {
      setBusy(false)
      setHitl({ paused: false })
    }
  }

  const runCouncil = async (): Promise<void> => {
    const clean = councilTopic.trim()
    if (!clean) return
    setCouncilBusy(true)
    setCouncilReport('🧠 3 expertos debatiendo en paralelo con los modelos elegidos y generando consenso aprobado...')
    try {
      const data = (await (
        await bridgeFetch(`/council/run`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            topic: clean,
            preset: councilPreset,
            models: [
              councilM1 === 'auto' ? globalModel : councilM1,
              councilM2 === 'auto' ? globalModel : councilM2,
              councilM3 === 'auto' ? globalModel : councilM3
            ],
            judgeModel: councilJudge === 'auto' ? globalModel : councilJudge
          })
        })
      ).json()) as { ok?: boolean; report?: string; error?: string }
      if (data.ok && data.report) {
        setCouncilReport(data.report)
        if (autoSendToChat && onSendToChat) pushToChat('🧠 **[JP AI HARNESS — Consejo Multi-LLM]**', data.report)
      } else {
        setCouncilReport(`Error: ${data.error ?? 'Error'}`)
      }
    } catch (err) {
      setCouncilReport(`Error: ${err instanceof Error ? err.message : String(err)}`)
    } finally {
      setCouncilBusy(false)
    }
  }

  const runOrgProject = async (): Promise<void> => {
    const clean = orgObjective.trim()
    if (!clean) return
    setOrgBusy(true)
    setOrgReport('🏢 Ejecutando todos los roles del grupo vía Consejo Multi-LLM (CEO, Monetización, Programadores, Marketing y Auditor)...')
    try {
      const data = (await (
        await bridgeFetch(`/org/run-project`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ groupId: selectedOrgId, objective: clean, useWorktrees: orgUseWorktrees, projectPath: newOrgPath.trim() })
        })
      ).json()) as { ok?: boolean; report?: string; error?: string }
      if (data.ok && data.report) {
        setOrgReport(data.report)
        if (autoSendToChat && onSendToChat) pushToChat('🏢 **[JP AI HARNESS — Grupo de Bots Unidos por Consejo Multi-LLM]**', data.report)
      } else {
        setOrgReport(`Error: ${data.error ?? 'Error'}`)
      }
    } catch (err) {
      setOrgReport(`Error: ${err instanceof Error ? err.message : String(err)}`)
    } finally {
      setOrgBusy(false)
    }
  }

  const modal =
    open && typeof document !== 'undefined'
      ? createPortal(
          <div
            className="fixed inset-0 z-[9999] flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm"
            onClick={(e) => {
              if (e.target === e.currentTarget && !busy && !councilBusy && !orgBusy && !kBusy) setOpen(false)
            }}
          >
            <div
              role="dialog"
              aria-label="ANDROMEDA — Suite Autónoma"
              className="dark andromeda-dark-scope flex max-h-[92vh] w-[min(900px,96vw)] flex-col overflow-hidden rounded-xl border border-white/15 bg-[#0f131c] text-slate-100 shadow-2xl"
            >
              {/* Header */}
              <div className="flex items-center justify-between border-b border-white/10 px-5 py-3">
                <div className="flex items-center gap-2.5">
                  <AndromedaLogo className="size-5 shrink-0" />
                  <span className="text-sm font-bold tracking-wide text-white">ANDROMEDA — Suite Autónoma de Poder</span>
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
                <div className="flex items-center gap-2">
                  <AndromedaModelPicker
                    models={modelCatalog}
                    value={globalModel}
                    onSelect={(next) => {
                      setGlobalModel(next)
                      void bridgeFetch(`/openmodels/select`, {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ modelId: next })
                      }).catch(() => {})
                      window.dispatchEvent(new CustomEvent('andromeda:select-model', { detail: next }))
                    }}
                    onRefresh={async () => {
                      try {
                        const mc = (await (await bridgeFetch(`/models/catalog?refresh=1`)).json()) as {
                          ok?: boolean
                          models?: UnifiedModelItem[]
                        }
                        if (mc.ok && mc.models && mc.models.length > 0) setModelCatalog(mc.models)
                      } catch {
                        // ignore transient error
                      }
                    }}
                    onInstallInOpenModel={() => setTab('openmodel-ollama')}
                  />
                  <button
                    type="button"
                    onClick={() => setOpen(false)}
                    className="rounded-md p-1 text-slate-400 hover:bg-white/10 hover:text-white"
                    aria-label="Cerrar Andromeda"
                  >
                    <X className="size-4" />
                  </button>
                </div>
              </div>

              {/* Compact Power Tabs */}
              <div className="flex flex-wrap gap-1 border-b border-white/10 bg-[#090d16] px-4 py-2 text-[11px]">
                {[
                  { id: 'guide' as const, label: 'Guía Maestro', icon: Compass },
                  { id: 'practical-guide' as const, label: tA('nav.practicalGuide'), icon: BookOpen },
                  { id: 'marketplace' as const, label: tA('nav.marketplace'), icon: Store },
                  { id: 'app-factory' as const, label: tA('nav.appFactory'), icon: Smartphone },
                  { id: 'openmodel-ollama' as const, label: 'OpenModel & Ollama', icon: Cpu },
                  { id: 'mcp-connectors' as const, label: 'MCP & APIs', icon: Plug },
                  { id: 'blood-browser' as const, label: 'Blood Browser', icon: Zap },
                  { id: 'research-lab' as const, label: 'Research & Investigation', icon: Microscope },
                  { id: 'cybersecurity-lab' as const, label: 'Cybersecurity & Hacking', icon: ShieldAlert },
                  { id: 'freefall' as const, label: 'Freefall + HITL', icon: Monitor },
                  { id: 'council' as const, label: 'Consejo Multi-LLM', icon: Brain },
                  { id: 'org' as const, label: 'Org & Swarm', icon: Building2 },
                  { id: 'karpathy' as const, label: 'Karpathy Loop', icon: Dna },
                  { id: 'rag' as const, label: 'RAG & Router', icon: BookOpen },
                  { id: 'playbooks' as const, label: 'Playbooks & Sandbox', icon: Package },
                  { id: 'migrator' as const, label: 'Migrar / Cron / Remoto', icon: ArrowLeftRight },
                  { id: 'macros' as const, label: 'Macros & Skills', icon: Film },
                  { id: 'bot-creator' as const, label: 'Creador Bots', icon: BotIcon },
                  { id: 'learn-skills' as const, label: 'Aprendizaje Skills', icon: BookOpen },
                  { id: 'web-research' as const, label: 'Investigar Web', icon: Globe },
                  { id: 'security' as const, label: 'Seguridad AppSec', icon: ShieldCheck },
                  { id: 'canvas-creator' as const, label: 'Canvas & Plugins', icon: Palette },
                  { id: 'gateway-hub' as const, label: 'Gateway & Hub', icon: Radio },
                  { id: 'super-company' as const, label: 'Creador Super Empresa', icon: Rocket },
                  { id: 'setup-auto' as const, label: 'Automatización Setup', icon: Settings2 },
                  { id: 'video-studio' as const, label: 'Video & YouTube', icon: Video },
                  { id: 'enterprise' as const, label: 'Enterprise & Plan', icon: ShieldCheck }
                ].map(({ id, label, icon: Icon }) => (
                  <button
                    key={id}
                    type="button"
                    onClick={() => void onTabSelect(id)}
                    className={`flex items-center gap-1 rounded-md px-2.5 py-1.5 font-medium transition ${
                      tab === id
                        ? 'bg-emerald-500/20 text-emerald-300 ring-1 ring-emerald-500/40'
                        : 'text-slate-400 hover:bg-white/5 hover:text-slate-200'
                    }`}
                  >
                    <Icon className="size-3.5" />
                    {label}
                  </button>
                ))}
              </div>

              {/* Body */}
              <div className="flex min-w-0 flex-1 flex-col gap-3 overflow-x-hidden overflow-y-auto px-5 py-4 text-xs">
                {hitl.paused ? (
                  <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-amber-400/50 bg-amber-500/15 px-4 py-3 text-amber-200">
                    <div className="flex items-center gap-2">
                      <PauseCircle className="size-5 shrink-0 text-amber-300" />
                      <div>
                        <div className="font-bold">⏸️ Pausado — Intervención Humana Requerida</div>
                        <div className="text-[11px]">{hitl.reason}</div>
                      </div>
                    </div>
                    <Button
                      type="button"
                      size="sm"
                      onClick={async () => {
                        await bridgeFetch(`/hitl/resume`, {
                          method: 'POST',
                          headers: { 'Content-Type': 'application/json' },
                          body: JSON.stringify({ note: 'Completado por usuario' })
                        })
                        setHitl({ paused: false })
                      }}
                      className="bg-amber-400 font-bold text-black hover:bg-amber-300"
                    >
                      ✅ Ya lo completé, continuar
                    </Button>
                  </div>
                ) : null}

                {/* TAB 0: GUÍA MAESTRO AUTÓNOMO (ENTREVISTA, PLAN Y EJECUCIÓN DIRECTA DE LOS 17 MÓDULOS) */}
                {tab === 'guide' ? (
                  <div className="flex flex-col gap-3">
                    <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-cyan-500/30 bg-gradient-to-r from-[#091222] to-[#0a181e] px-3 py-2">
                      <div className="flex items-center gap-2">
                        <Compass className="size-4 text-cyan-300" />
                        <span className="font-bold text-white">🧭 Guía Maestro Autónomo de ANDROMEDA OS</span>
                        <span className="rounded-full bg-cyan-500/20 px-2 py-0.5 text-[10px] font-semibold uppercase text-cyan-200">
                          {guideState?.stage === 'plan_ready'
                            ? 'Plan Listo'
                            : guideState?.stage === 'done'
                              ? 'Ejecutado'
                              : 'Entrevista'}
                        </span>
                      </div>
                      <div className="flex items-center gap-1.5">
                        <Button
                          type="button"
                          size="xs"
                          variant="outline"
                          disabled={guideBusy}
                          onClick={async () => {
                            setGuideBusy(true)
                            try {
                              const r = (await (await bridgeFetch(`/guide/reset`, { method: 'POST' })).json()) as {
                                ok?: boolean
                                state?: typeof guideState
                              }
                              if (r.ok && r.state) setGuideState(r.state)
                            } finally {
                              setGuideBusy(false)
                            }
                          }}
                        >
                          Nueva Sesión
                        </Button>
                      </div>
                    </div>

                    {/* Chat History */}
                    <div className="max-h-64 space-y-2 overflow-y-auto rounded-lg border border-white/10 bg-[#080c15] p-3">
                      {(guideState?.messages ?? []).map((m) => (
                        <div
                          key={m.id}
                          className={`rounded-lg px-3 py-2 text-[11px] leading-relaxed ${
                            m.role === 'user'
                              ? 'ml-10 border border-emerald-500/30 bg-emerald-500/15 text-emerald-100'
                              : 'mr-6 border border-white/10 bg-[#0f1626] text-slate-200'
                          }`}
                        >
                          <div className="mb-0.5 text-[10px] font-bold uppercase tracking-wider text-slate-400">
                            {m.role === 'user' ? 'Tú' : '🧭 Guía Maestro Andromeda'}
                          </div>
                          <div className="whitespace-pre-wrap">{m.text}</div>
                          {m.toolResult?.html ? (
                            <Button
                              type="button"
                              size="xs"
                              className="mt-2 bg-sky-400 font-semibold text-black hover:bg-sky-300"
                              onClick={() => {
                                setCanvasHtml(m.toolResult?.html ?? '')
                                void onTabSelect('canvas-creator')
                              }}
                            >
                              🎨 Abrir resultado interactivo en Canvas
                            </Button>
                          ) : null}
                        </div>
                      ))}
                      {guideBusy ? (
                        <div className="flex items-center gap-2 text-[11px] text-cyan-300">
                          <Loader2 className="size-3.5 animate-spin" />
                          <span>El Guía Maestro está pensando y coordinando la Suite de Poder...</span>
                        </div>
                      ) : null}
                    </div>

                    {/* Quick Replies */}
                    {(guideState?.quickReplies ?? []).length > 0 ? (
                      <div className="flex flex-wrap gap-1.5">
                        {(guideState?.quickReplies ?? []).map((qr) => (
                          <button
                            key={qr}
                            type="button"
                            disabled={guideBusy}
                            onClick={() => void sendGuideMessage(qr)}
                            className="rounded-full border border-cyan-500/30 bg-cyan-500/10 px-2.5 py-1 text-[11px] text-cyan-200 transition hover:bg-cyan-500/20 disabled:opacity-50"
                          >
                            💬 {qr}
                          </button>
                        ))}
                      </div>
                    ) : null}

                    {/* Executable Action Plan */}
                    {(guideState?.actionPlan ?? []).length > 0 ? (
                      <div className="rounded-lg border border-emerald-500/35 bg-[#09131c] p-3">
                        <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                          <span className="font-bold text-emerald-200">
                            📋 Plan de Acción Ejecutable ({(guideState?.actionPlan ?? []).filter((s) => s.status === 'done').length}/
                            {(guideState?.actionPlan ?? []).length} completados)
                          </span>
                          <Button
                            type="button"
                            size="xs"
                            disabled={guideBusy || !(guideState?.actionPlan ?? []).some((s) => s.status !== 'done')}
                            onClick={async () => {
                              setGuideBusy(true)
                              try {
                                const r = (await (await bridgeFetch(`/guide/execute-plan`, { method: 'POST' })).json()) as {
                                  ok?: boolean
                                  state?: typeof guideState
                                }
                                if (r.state) setGuideState(r.state)
                              } finally {
                                setGuideBusy(false)
                              }
                            }}
                            className="bg-emerald-500 font-bold text-black hover:bg-emerald-400"
                          >
                            {guideBusy ? <Loader2 className="mr-1 size-3 animate-spin" /> : <Rocket className="mr-1 size-3" />}
                            🚀 Ejecutar Todo el Plan
                          </Button>
                        </div>
                        <div className="space-y-1.5">
                          {(guideState?.actionPlan ?? []).map((step, i) => (
                            <div
                              key={step.id}
                              className={`flex flex-wrap items-center justify-between gap-2 rounded border px-2.5 py-1.5 text-[11px] ${
                                step.status === 'done'
                                  ? 'border-emerald-500/35 bg-emerald-500/10 text-emerald-200'
                                  : 'border-white/10 bg-[#0f1626] text-slate-200'
                              }`}
                            >
                              <div className="min-w-0 flex-1">
                                <div>
                                  <strong>
                                    {i + 1}. {step.title}
                                  </strong>{' '}
                                  <code className="rounded bg-black/40 px-1.5 py-0.5 text-[10px] text-cyan-300">{step.tool}</code>
                                </div>
                                {step.reason ? <div className="text-[10px] text-slate-400">{step.reason}</div> : null}
                              </div>
                              <Button
                                type="button"
                                size="xs"
                                variant={step.status === 'done' ? 'outline' : 'default'}
                                disabled={guideBusy}
                                onClick={async () => {
                                  setGuideBusy(true)
                                  try {
                                    const r = (await (
                                      await bridgeFetch(`/guide/execute-step`, {
                                        method: 'POST',
                                        headers: { 'Content-Type': 'application/json' },
                                        body: JSON.stringify({ stepId: step.id })
                                      })
                                    ).json()) as { ok?: boolean; state?: typeof guideState }
                                    if (r.state) setGuideState(r.state)
                                  } finally {
                                    setGuideBusy(false)
                                  }
                                }}
                                className={step.status === 'done' ? '' : 'bg-cyan-400 font-semibold text-black hover:bg-cyan-300'}
                              >
                                {step.status === 'done' ? '✅ Re-ejecutar' : '▶ Ejecutar'}
                              </Button>
                            </div>
                          ))}
                        </div>
                      </div>
                    ) : null}

                    {/* Power Slash Commands + Chat Input + Voice Mic */}
                    <AndromedaSlashBar
                      onPick={(txt) =>
                        setGuideInput((prev) => (txt === '/compact' ? '/compact' : `${txt}${prev}`))
                      }
                    />
                    <div className="flex gap-2">
                      <Button
                        type="button"
                        size="sm"
                        disabled={guideBusy || voiceBusy}
                        onClick={() => void toggleGuideVoice()}
                        title="Grabar orden por voz (faster-whisper STT local + respuesta hablada edge-tts)"
                        className={
                          voiceRecording
                            ? 'bg-red-500 font-bold text-white hover:bg-red-400'
                            : 'bg-indigo-500 font-bold text-white hover:bg-indigo-400'
                        }
                      >
                        <Mic className="mr-1 size-3.5" />
                        {voiceRecording ? 'Detener' : 'Voz'}
                      </Button>
                      <input
                        value={guideInput}
                        onChange={(e) => setGuideInput(e.target.value)}
                        onKeyDown={(e) => {
                          if (e.key === 'Enter' && !e.shiftKey) {
                            e.preventDefault()
                            void sendGuideMessage()
                          }
                        }}
                        placeholder="Cuéntame qué quieres crear o dicta una orden por voz..."
                        className="flex-1 rounded-lg border border-white/15 bg-[#090d16] px-3 py-2 text-xs text-white outline-none focus:border-cyan-400"
                      />
                      <Button
                        type="button"
                        size="sm"
                        disabled={guideBusy || !guideInput.trim()}
                        onClick={() => void sendGuideMessage()}
                        className="bg-cyan-400 font-bold text-black hover:bg-cyan-300"
                      >
                        <Send className="mr-1 size-3.5" />
                        Enviar
                      </Button>
                    </div>
                    {voiceStatusMsg ? <div className="text-[11px] text-indigo-300">{voiceStatusMsg}</div> : null}
                    {voiceAudioUri ? <audio controls autoPlay src={voiceAudioUri} className="h-8 w-full" /> : null}

                    <div className="flex flex-wrap items-center gap-1.5 text-[10px] text-slate-400">
                      <span>Accesos rápidos:</span>
                      {[
                        { label: '🚀 Super Empresa', target: 'super-company' as const },
                        { label: '⚙️ Setup Auto', target: 'setup-auto' as const },
                        { label: 'Video & YouTube', target: 'video-studio' as const },
                        { label: '🧠 Consejo Multi-LLM', target: 'council' as const },
                        { label: '🛡️ AppSec', target: 'security' as const },
                        { label: '🎨 Canvas & Plugins', target: 'canvas-creator' as const },
                        { label: '🏢 Enterprise & Vault', target: 'enterprise' as const }
                      ].map((q) => (
                        <button
                          key={q.target}
                          type="button"
                          onClick={() => void onTabSelect(q.target)}
                          className="rounded bg-white/5 px-2 py-0.5 text-slate-300 hover:bg-white/15 hover:text-white"
                        >
                          {q.label}
                        </button>
                      ))}
                    </div>
                  </div>
                ) : null}

                {/* TAB 1: FREEFALL + HITL */}
                {tab === 'freefall' ? (
                  <>
                    <div className="flex items-center justify-between rounded-lg border border-white/10 bg-[#090d16] px-3 py-2">
                      <span className="text-[11px] text-slate-300">{statusDetail}</span>
                      <Button type="button" size="xs" variant="outline" disabled={busy} onClick={() => void checkFreefall()} className="gap-1">
                        <RefreshCw className="size-3" /> Reconectar
                      </Button>
                    </div>
                    <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
                      <select value={mode} onChange={(e) => setMode(e.target.value as 'autonomous' | 'gui')} className="rounded-md border border-white/10 bg-[#090d16] px-2.5 py-1.5 text-xs text-slate-100">
                        <option value="autonomous">Autónomo Completo (Tools + Skills + GUI)</option>
                        <option value="gui">Solo Mouse / Teclado Visual</option>
                      </select>
                      <select value={provider} onChange={(e) => setProvider(e.target.value)} className="rounded-md border border-white/10 bg-[#090d16] px-2.5 py-1.5 text-xs text-slate-100">
                        <option value="deepseek:deepseek-flash">DeepSeek Flash (Tu API Key)</option>
                        <option value="openrouter:google/gemini-2.5-flash-lite">Gemini 2.5 Flash Lite</option>
                        <option value="openrouter:openai/gpt-4o-mini">GPT-4o Mini</option>
                      </select>
                      <select value={maxTurns} onChange={(e) => setMaxTurns(Number(e.target.value))} className="rounded-md border border-white/10 bg-[#090d16] px-2.5 py-1.5 text-xs text-slate-100">
                        <option value={10}>10 pasos</option>
                        <option value={15}>15 pasos (recomendado)</option>
                        <option value={25}>25 pasos (tareas largas)</option>
                      </select>
                    </div>
                    <textarea
                      rows={4}
                      value={prompt}
                      onChange={(e) => setPrompt(e.target.value)}
                      placeholder="Escribe cualquier tarea completa (YouTube, Excel, PDF, SQLite, GitHub, Scraping, UIA)..."
                      className="w-full rounded-lg border border-white/15 bg-[#090d16] p-3 text-sm text-white outline-none focus:border-emerald-400"
                    />
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <label className="flex cursor-pointer items-center gap-2 text-xs text-slate-300">
                        <input type="checkbox" checked={autoSendToChat} onChange={(e) => setAutoSendToChat(e.target.checked)} className="size-3.5 accent-emerald-500" />
                        Enviar resultado automáticamente al chat del bot
                      </label>
                      <div className="flex gap-2">
                        <Button
                          type="button"
                          size="sm"
                          variant="outline"
                          disabled={busy}
                          onClick={async () => {
                            setBusy(true)
                            try {
                              const resp = await bridgeFetch(`/screenshot`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' })
                              const d = (await resp.json().catch(() => ({}))) as { ok?: boolean; path?: string; error?: string }
                              if (resp.ok && d.ok) {
                                setScreenshotTs(Date.now())
                                setReport(`Captura guardada: ${d.path}`)
                              } else setReport(`Error: ${d.error || `HTTP ${resp.status}`}`)
                            } catch (err) {
                              setReport(`Error capturando: ${err instanceof Error ? err.message : String(err)}`)
                            } finally {
                              setBusy(false)
                            }
                          }}
                        >
                          <Camera className="size-3.5" /> Capturar
                        </Button>
                        <Button type="button" size="sm" disabled={busy || !prompt.trim()} onClick={() => void runTask()} className="gap-1.5 bg-emerald-500 font-semibold text-black hover:bg-emerald-400">
                          {busy ? <Loader2 className="size-3.5 animate-spin" /> : <Play className="size-3.5" />}
                          {busy ? 'Ejecutando...' : 'Ejecutar tarea'}
                        </Button>
                      </div>
                    </div>
                    {report ? (
                      <div className="rounded-lg border border-emerald-500/25 bg-[#090d16] p-3">
                        <div className="mb-1.5 flex items-center justify-between">
                          <span className="font-semibold text-emerald-300">Resultado</span>
                          {onSendToChat ? (
                            <Button type="button" size="xs" variant="outline" onClick={() => pushToChat('🖥️ **[Freefall Windows]**', report)} className="gap-1">
                              {sentNotice ? <Check className="size-3" /> : <Send className="size-3" />} Enviar al chat
                            </Button>
                          ) : null}
                        </div>
                        <div className="max-h-56 overflow-y-auto whitespace-pre-wrap text-xs">{report}</div>
                      </div>
                    ) : null}
                    {screenshotTs ? <img src={bridgeAssetUrl(`/screenshot-latest?t=${screenshotTs}`)} alt="Captura" className="max-h-40 w-full rounded-lg border border-white/10 bg-black object-contain" /> : null}
                    {rawLog ? <pre className="max-h-32 overflow-auto rounded bg-[#090d16] p-2 font-mono text-[10px] text-slate-400">{rawLog}</pre> : null}
                  </>
                ) : null}

                {/* TAB 2: CONSEJO MULTI-LLM */}
                {tab === 'council' ? (
                  <>
                    <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
                      {COUNCIL_MODES.map((m) => (
                        <button
                          key={m.id}
                          type="button"
                          onClick={() => setCouncilPreset(m.id)}
                          className={`rounded-lg border px-3 py-2 text-left text-xs font-medium ${
                            councilPreset === m.id ? 'border-emerald-400 bg-emerald-500/15 text-emerald-200' : 'border-white/10 bg-[#090d16] text-slate-300'
                          }`}
                        >
                          {m.label}
                        </button>
                      ))}
                    </div>
                    <div className="grid grid-cols-2 gap-2 rounded-lg border border-white/10 bg-[#090d16] p-2.5 sm:grid-cols-4">
                      <div>
                        <div className="mb-1 text-[10px] font-semibold text-cyan-300">🤖 Modelo Experto 1</div>
                        <select value={councilM1} onChange={(e) => setCouncilM1(e.target.value)} className="w-full rounded border border-white/15 bg-[#0f131c] px-2 py-1 text-[11px] text-white">
                          {modelCatalog.map((m) => (
                            <option key={`m1-${m.id}`} value={m.id}>{m.label}</option>
                          ))}
                        </select>
                      </div>
                      <div>
                        <div className="mb-1 text-[10px] font-semibold text-emerald-300">🤖 Modelo Experto 2</div>
                        <select value={councilM2} onChange={(e) => setCouncilM2(e.target.value)} className="w-full rounded border border-white/15 bg-[#0f131c] px-2 py-1 text-[11px] text-white">
                          {modelCatalog.map((m) => (
                            <option key={`m2-${m.id}`} value={m.id}>{m.label}</option>
                          ))}
                        </select>
                      </div>
                      <div>
                        <div className="mb-1 text-[10px] font-semibold text-amber-300">🤖 Modelo Experto 3</div>
                        <select value={councilM3} onChange={(e) => setCouncilM3(e.target.value)} className="w-full rounded border border-white/15 bg-[#0f131c] px-2 py-1 text-[11px] text-white">
                          {modelCatalog.map((m) => (
                            <option key={`m3-${m.id}`} value={m.id}>{m.label}</option>
                          ))}
                        </select>
                      </div>
                      <div>
                        <div className="mb-1 text-[10px] font-semibold text-purple-300">⚖️ Modelo Juez / Síntesis</div>
                        <select value={councilJudge} onChange={(e) => setCouncilJudge(e.target.value)} className="w-full rounded border border-white/15 bg-[#0f131c] px-2 py-1 text-[11px] text-white">
                          {modelCatalog.map((m) => (
                            <option key={`mj-${m.id}`} value={m.id}>{m.label}</option>
                          ))}
                        </select>
                      </div>
                    </div>
                    <textarea rows={3} value={councilTopic} onChange={(e) => setCouncilTopic(e.target.value)} placeholder="Describe el tema o decisión para que debatan los 3 modelos elegidos del Consejo..." className="w-full rounded-lg border border-white/15 bg-[#090d16] p-3 text-sm text-white" />
                    <div className="flex justify-end">
                      <Button type="button" size="sm" disabled={councilBusy || !councilTopic.trim()} onClick={() => void runCouncil()} className="gap-1.5 bg-emerald-500 font-semibold text-black">
                        {councilBusy ? <Loader2 className="size-3.5 animate-spin" /> : <Brain className="size-3.5" />} Lanzar Consejo Multi-LLM
                      </Button>
                    </div>
                    {councilReport ? <div className="max-h-72 overflow-y-auto whitespace-pre-wrap rounded-lg border border-emerald-500/25 bg-[#090d16] p-3 text-xs">{councilReport}</div> : null}
                  </>
                ) : null}

                {/* TAB 3: ORG & SWARM (COUNCIL-DRIVEN BOT GROUPS) */}
                {tab === 'org' ? (
                  <>
                    <div className="rounded-lg border border-white/10 bg-[#090d16] p-3">
                      <div className="mb-2 font-semibold text-white">Crear Grupo de Bots con Organigrama Completo (CEO, Monetización, 2 Programadores, Marketing/Trafficker, Auditor)</div>
                      <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
                        <input value={newOrgName} onChange={(e) => setNewOrgName(e.target.value)} placeholder="Nombre del Grupo / App" className="rounded border border-white/10 bg-[#0f131c] px-2.5 py-1.5 text-xs text-white" />
                        <input value={newOrgPath} onChange={(e) => setNewOrgPath(e.target.value)} placeholder="Ruta del proyecto (opcional)" className="rounded border border-white/10 bg-[#0f131c] px-2.5 py-1.5 text-xs text-white" />
                        <Button
                          type="button"
                          size="xs"
                          disabled={!newOrgName.trim()}
                          onClick={async () => {
                            const d = (await (await bridgeFetch(`/org/groups`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name: newOrgName.trim(), projectPath: newOrgPath.trim() }) })).json()) as { ok?: boolean; group?: OrgGroup }
                            if (d.ok && d.group) {
                              setNewOrgName('')
                              setNewOrgPath('')
                              setSelectedOrgId(d.group.id)
                              void onTabSelect('org')
                            }
                          }}
                          className="bg-emerald-500 font-semibold text-black"
                        >
                          + Crear Grupo de Bots
                        </Button>
                      </div>
                    </div>

                    <div className="rounded-lg border border-emerald-500/25 bg-[#090d16] p-3">
                      <div className="mb-2 flex items-center justify-between">
                        <span className="font-semibold text-emerald-300">Ejecutar Proyecto Unido por Consejo Multi-LLM</span>
                        <select value={selectedOrgId} onChange={(e) => setSelectedOrgId(e.target.value)} className="rounded border border-white/10 bg-[#0f131c] px-2 py-1 text-xs text-white">
                          <option value="">Organigrama Completo (6 roles por defecto)</option>
                          {orgGroups.map((g) => (
                            <option key={g.id} value={g.id}>{g.name} ({g.roles?.length ?? 6} roles)</option>
                          ))}
                        </select>
                      </div>
                      <textarea rows={3} value={orgObjective} onChange={(e) => setOrgObjective(e.target.value)} placeholder="Ej: Construir y lanzar nuestra app SaaS de agentes IA: el Consejo Multi-LLM debatirá cada decisión de CEO, Monetización, Programadores, Marketing/Trafficker y Auditor, y el CEO entregará el plan final." className="mb-2 w-full rounded border border-white/10 bg-[#0f131c] p-2.5 text-xs text-white" />
                      <div className="flex justify-end">
                        <Button type="button" size="sm" disabled={orgBusy || !orgObjective.trim()} onClick={() => void runOrgProject()} className="gap-1.5 bg-emerald-500 font-semibold text-black">
                          {orgBusy ? <Loader2 className="size-3.5 animate-spin" /> : <Building2 className="size-3.5" />}
                          {orgBusy ? 'Consejo debatiendo por cada rol...' : 'Ejecutar Proyecto con Todo el Grupo'}
                        </Button>
                      </div>
                      <AndromedaWorktreesCard
                        bridgeFetch={bridgeFetch}
                        useWorktrees={orgUseWorktrees}
                        onToggleUseWorktrees={setOrgUseWorktrees}
                        defaultRepoPath={newOrgPath}
                      />
                      <AndromedaMassiveSwarmCard
                        bridgeFetch={bridgeFetch}
                        defaultRepoPath={newOrgPath}
                      />
                    </div>
                    {orgReport ? <div className="max-h-72 overflow-y-auto whitespace-pre-wrap rounded-lg border border-emerald-500/25 bg-[#090d16] p-3 text-xs">{orgReport}</div> : null}
                  </>
                ) : null}

                {/* TAB 4: KARPATHY LOOP */}
                {tab === 'karpathy' ? (
                  <>
                    <div className="flex flex-col gap-2 rounded-lg border border-white/10 bg-[#090d16] p-3">
                      <div className="font-semibold text-white">🧬 Karpathy Ratchet Loop (KEEP si mejora / ROLLBACK automático si empeora + GEPA)</div>
                      <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                        <input value={kTarget} onChange={(e) => setKTarget(e.target.value)} placeholder="Archivo objetivo (ej: downloads/calc_roi.py)" className="rounded border border-white/10 bg-[#0f131c] px-2.5 py-1.5 text-xs text-white" />
                        <input value={kEval} onChange={(e) => setKEval(e.target.value)} placeholder="Comando evaluador (ej: python -m unittest ...)" className="rounded border border-white/10 bg-[#0f131c] px-2.5 py-1.5 text-xs text-white" />
                      </div>
                      <div className="flex gap-2">
                        <input value={kGoal} onChange={(e) => setKGoal(e.target.value)} placeholder="Objetivo de mejora..." className="flex-1 rounded border border-white/10 bg-[#0f131c] px-2.5 py-1.5 text-xs text-white" />
                        <input type="number" min={1} max={4} value={kIters} onChange={(e) => setKIters(Number(e.target.value))} className="w-16 rounded border border-white/10 bg-[#0f131c] px-2 py-1.5 text-xs text-white" />
                        <Button
                          type="button"
                          size="xs"
                          disabled={kBusy}
                          onClick={async () => {
                            setKBusy(true)
                            setKResult('Ejecutando ciclo evolutivo Karpathy (Baseline → Mutación → Eval → KEEP/ROLLBACK)...')
                            try {
                              const resp = await bridgeFetch(`/karpathy/run`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ targetPath: kTarget, evalCommand: kEval, goal: kGoal, iterations: kIters }) })
                              const d = await resp.json().catch(() => ({}))
                              setKResult(resp.ok ? JSON.stringify(d, null, 2) : `Error HTTP ${resp.status}: ${JSON.stringify(d)}`)
                            } catch (err) {
                              setKResult(`Error: ${err instanceof Error ? err.message : String(err)}`)
                            } finally {
                              setKBusy(false)
                            }
                          }}
                          className="bg-emerald-500 font-semibold text-black"
                        >
                          {kBusy ? 'Evolucionando...' : 'Correr Loop'}
                        </Button>
                      </div>
                    </div>
                    {kResult ? <pre className="max-h-72 overflow-auto rounded-lg border border-emerald-500/25 bg-[#090d16] p-3 font-mono text-[10px] text-emerald-200">{kResult}</pre> : null}
                  </>
                ) : null}

                {/* TAB 5: RAG (RBAC) & SMART ROUTER + TELEMETRY + OLLAMA */}
                {tab === 'rag' ? (
                  <>
                    <div className="rounded-lg border border-white/10 bg-[#090d16] p-3">
                      <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                        <span className="font-semibold text-white">📚 RAG Compartido por Departamentos (RBAC — Girru)</span>
                        <Button
                          type="button"
                          size="xs"
                          variant="outline"
                          onClick={async () => {
                            const d = await (await bridgeFetch(`/rag/index-rbac`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' })).json()
                            setRagOutput(JSON.stringify(d, null, 2))
                          }}
                        >
                          Re-indexar por Depto
                        </Button>
                      </div>
                      <div className="mb-2 grid grid-cols-2 gap-1.5 sm:grid-cols-4">
                        <select value={ragRole} onChange={(e) => setRagRole(e.target.value)} className="rounded border border-white/10 bg-[#0f131c] px-2 py-1 text-xs text-white">
                          <option value="ceo">Rol: CEO (Todo)</option>
                          <option value="monetizacion">Rol: Monetización</option>
                          <option value="programacion">Rol: Programación</option>
                          <option value="marketing">Rol: Marketing</option>
                        </select>
                        <select value={ragDept} onChange={(e) => setRagDept(e.target.value)} className="rounded border border-white/10 bg-[#0f131c] px-2 py-1 text-xs text-white">
                          <option value="all">Depto: Todos</option>
                          <option value="monetizacion">monetizacion</option>
                          <option value="dev">dev</option>
                          <option value="marketing">marketing</option>
                          <option value="general">general</option>
                        </select>
                        <input value={ragQuery} onChange={(e) => setRagQuery(e.target.value)} placeholder="Buscar en RAG..." className="col-span-2 rounded border border-white/10 bg-[#0f131c] px-2.5 py-1 text-xs text-white" />
                      </div>
                      <Button
                        type="button"
                        size="xs"
                        onClick={async () => {
                          const d = await (await bridgeFetch(`/rag/query-rbac`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ query: ragQuery, department: ragDept, role: ragRole }) })).json()
                          setRagOutput(JSON.stringify(d, null, 2))
                        }}
                        className="bg-emerald-500 font-semibold text-black"
                      >
                        Buscar RAG con Permisos
                      </Button>
                      {ragOutput ? <pre className="mt-2 max-h-36 overflow-auto rounded bg-[#0f131c] p-2 font-mono text-[10px] text-emerald-200">{ragOutput}</pre> : null}
                      <AndromedaEpisodicMemoryCard bridgeFetch={bridgeFetch} />
                    </div>

                    <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                      <div className="rounded-lg border border-white/10 bg-[#090d16] p-3">
                        <div className="mb-1.5 font-semibold text-white">⚡ Smart Router</div>
                        <div className="flex gap-1.5">
                          <input value={routerPrompt} onChange={(e) => setRouterPrompt(e.target.value)} placeholder="Prompt..." className="flex-1 rounded border border-white/10 bg-[#0f131c] px-2 py-1 text-xs text-white" />
                          <Button type="button" size="xs" onClick={async () => setRouterOutput(JSON.stringify(await (await bridgeFetch(`/router/classify`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ prompt: routerPrompt }) })).json(), null, 2))}>Ir</Button>
                        </div>
                        {routerOutput ? <pre className="mt-2 max-h-28 overflow-auto rounded bg-[#0f131c] p-2 font-mono text-[10px] text-sky-200">{routerOutput}</pre> : null}
                      </div>
                      <div className="rounded-lg border border-white/10 bg-[#090d16] p-3">
                        <div className="mb-1.5 font-semibold text-white">💵 Telemetría USD</div>
                        <pre className="max-h-32 overflow-auto rounded bg-[#0f131c] p-2 font-mono text-[10px] text-emerald-200">{telemetry ? JSON.stringify(telemetry, null, 2) : '...'}</pre>
                      </div>
                      <div className="rounded-lg border border-white/10 bg-[#090d16] p-3">
                        <div className="mb-1.5 font-semibold text-white">🏠 Fallback Local ($0)</div>
                        <pre className="max-h-32 overflow-auto rounded bg-[#0f131c] p-2 font-mono text-[10px] text-amber-200">{localLlms ? JSON.stringify(localLlms, null, 2) : '...'}</pre>
                      </div>
                    </div>
                  </>
                ) : null}

                {/* TAB 6: PLAYBOOKS & LIVE SANDBOX */}
                {tab === 'playbooks' ? (
                  <>
                    <div className="rounded-lg border border-white/10 bg-[#090d16] p-3">
                      <div className="mb-2 font-semibold text-white">📦 Playbooks 1-Clic</div>
                      <input value={pbInput} onChange={(e) => setPbInput(e.target.value)} placeholder="Entrada personalizada opcional (si lo dejas vacío usa el objetivo por defecto)..." className="mb-2 w-full rounded border border-white/10 bg-[#0f131c] px-2.5 py-1.5 text-xs text-white" />
                      <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                        {playbooks.map((pb) => (
                          <div key={pb.id} className="flex flex-col justify-between gap-2 rounded border border-white/10 bg-[#0f131c] p-2.5">
                            <div>
                              <div className="font-semibold text-emerald-300">{pb.name}</div>
                              <div className="text-[11px] text-slate-400">{pb.description}</div>
                            </div>
                            <Button
                              type="button"
                              size="xs"
                              disabled={pbBusy}
                              onClick={async () => {
                                setPbBusy(true)
                                setPbOutput(`Ejecutando playbook "${pb.name}"...`)
                                try {
                                  const resp = await bridgeFetch(`/playbooks/run`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ playbookId: pb.id, input: pbInput }) })
                                  const d = (await resp.json().catch(() => ({}))) as { report?: string; error?: string }
                                  setPbOutput(resp.ok ? (d.report || d.error || JSON.stringify(d)) : `Error HTTP ${resp.status}: ${d.error || ''}`)
                                } catch (err) {
                                  setPbOutput(`Error: ${err instanceof Error ? err.message : String(err)}`)
                                } finally {
                                  setPbBusy(false)
                                }
                              }}
                              className="w-fit bg-emerald-500 font-semibold text-black"
                            >
                              Ejecutar 1-Clic
                            </Button>
                          </div>
                        ))}
                      </div>
                      {pbOutput ? <div className="mt-2 max-h-48 overflow-y-auto whitespace-pre-wrap rounded bg-[#0f131c] p-2.5 text-xs">{pbOutput}</div> : null}
                    </div>

                    <div className="rounded-lg border border-white/10 bg-[#090d16] p-3">
                      <div className="mb-2 flex items-center gap-2 font-semibold text-white">
                        <Globe className="size-3.5 text-emerald-400" /> 🧪 Live Web Preview Sandbox (Verificación 200 OK)
                      </div>
                      <div className="flex gap-2">
                        <input value={sandboxDir} onChange={(e) => setSandboxDir(e.target.value)} placeholder="Carpeta a servir (ej: downloads)" className="flex-1 rounded border border-white/10 bg-[#0f131c] px-2.5 py-1.5 text-xs text-white" />
                        <Button
                          type="button"
                          size="xs"
                          onClick={async () => {
                            await bridgeFetch(`/sandbox/launch`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ directory: sandboxDir, name: 'Preview' }) })
                            void onTabSelect('playbooks')
                          }}
                          className="bg-emerald-500 font-semibold text-black"
                        >
                          Levantar Preview
                        </Button>
                      </div>
                      <div className="mt-2 space-y-1">
                        {previews.map((pr) => (
                          <div key={pr.port} className="flex items-center justify-between rounded bg-[#0f131c] px-2.5 py-1.5 text-[11px]">
                            <span>
                              <strong className="text-emerald-300">{pr.url}</strong> ({pr.verified200 ? '✅ 200 OK' : '⚠️'}) · {pr.directory}
                            </span>
                            <Button
                              type="button"
                              size="xs"
                              variant="outline"
                              onClick={async () => {
                                await bridgeFetch(`/sandbox/stop`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ port: pr.port }) })
                                void onTabSelect('playbooks')
                              }}
                            >
                              Detener
                            </Button>
                          </div>
                        ))}
                      </div>
                    </div>

                    <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                      <div className="rounded-lg border border-white/10 bg-[#090d16] p-3">
                        <div className="mb-1.5 font-semibold text-white">🔌 Reverse API Engineer (Web → API Python)</div>
                        <input value={revUrl} onChange={(e) => setRevUrl(e.target.value)} placeholder="https://sitio.com" className="mb-1.5 w-full rounded border border-white/10 bg-[#0f131c] px-2 py-1 text-xs text-white" />
                        <input value={revGoal} onChange={(e) => setRevGoal(e.target.value)} placeholder="Qué datos quieres..." className="mb-2 w-full rounded border border-white/10 bg-[#0f131c] px-2 py-1 text-xs text-white" />
                        <Button
                          type="button"
                          size="xs"
                          disabled={pbBusy || !revUrl.trim()}
                          onClick={async () => {
                            setPbBusy(true)
                            setToolOut('Interceptando XHR/Fetch y generando cliente API...')
                            try {
                              const resp = await bridgeFetch(`/reverse-api/capture`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ url: revUrl, goal: revGoal }) })
                              const d = await resp.json().catch(() => ({}))
                              setToolOut(resp.ok ? JSON.stringify(d, null, 2) : `Error HTTP ${resp.status}: ${JSON.stringify(d)}`)
                            } catch (err) {
                              setToolOut(`Error: ${err instanceof Error ? err.message : String(err)}`)
                            } finally {
                              setPbBusy(false)
                            }
                          }}
                          className="bg-emerald-500 font-semibold text-black"
                        >
                          Generar API Client
                        </Button>
                      </div>
                      <div className="rounded-lg border border-white/10 bg-[#090d16] p-3">
                        <div className="mb-1.5 font-semibold text-white">🎥 Clipy Video Q&A (Minuto Exacto)</div>
                        <input value={clipyUrl} onChange={(e) => setClipyUrl(e.target.value)} placeholder="URL de YouTube..." className="mb-1.5 w-full rounded border border-white/10 bg-[#0f131c] px-2 py-1 text-xs text-white" />
                        <input value={clipyQ} onChange={(e) => setClipyQ(e.target.value)} placeholder="Pregunta sobre el video..." className="mb-2 w-full rounded border border-white/10 bg-[#0f131c] px-2 py-1 text-xs text-white" />
                        <Button
                          type="button"
                          size="xs"
                          disabled={pbBusy || !clipyUrl.trim()}
                          onClick={async () => {
                            setPbBusy(true)
                            setToolOut('Extrayendo transcripción con timestamps [MM:SS]...')
                            try {
                              const resp = await bridgeFetch(`/clipy/youtube-qa`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ url: clipyUrl, question: clipyQ }) })
                              const d = (await resp.json().catch(() => ({}))) as { answer?: string }
                              setToolOut(resp.ok ? (d.answer || JSON.stringify(d, null, 2)) : `Error HTTP ${resp.status}`)
                            } catch (err) {
                              setToolOut(`Error: ${err instanceof Error ? err.message : String(err)}`)
                            } finally {
                              setPbBusy(false)
                            }
                          }}
                          className="bg-emerald-500 font-semibold text-black"
                        >
                          Preguntar con Timestamps
                        </Button>
                      </div>
                    </div>
                    <div className="rounded-lg border border-white/10 bg-[#090d16] p-3">
                      <div className="mb-1.5 font-semibold text-white">🌐 Browser-Use (Agente Web Autónomo)</div>
                      <div className="grid grid-cols-1 gap-1.5 sm:grid-cols-3">
                        <input value={buUrl} onChange={(e) => setBuUrl(e.target.value)} placeholder="URL inicial (opcional)..." className="rounded border border-white/10 bg-[#0f131c] px-2 py-1 text-xs text-white" />
                        <input value={buTask} onChange={(e) => setBuTask(e.target.value)} placeholder="Qué quieres que haga el navegador..." className="sm:col-span-2 rounded border border-white/10 bg-[#0f131c] px-2 py-1 text-xs text-white" />
                      </div>
                      <Button
                        type="button"
                        size="xs"
                        disabled={pbBusy || !buTask.trim()}
                        onClick={async () => {
                          setPbBusy(true)
                          setToolOut('Ejecutando agente browser-use en navegador...')
                          try {
                            const resp = await bridgeFetch(`/browser-use/run`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ startUrl: buUrl, task: buTask, headless: false }) })
                            const d = (await resp.json().catch(() => ({}))) as { result?: string; error?: string }
                            setToolOut(resp.ok ? (d.result || d.error || JSON.stringify(d, null, 2)) : `Error HTTP ${resp.status}: ${d.error || ''}`)
                          } catch (err) {
                            setToolOut(`Error: ${err instanceof Error ? err.message : String(err)}`)
                          } finally {
                            setPbBusy(false)
                          }
                        }}
                        className="mt-2 bg-emerald-500 font-semibold text-black"
                      >
                        Ejecutar Browser-Use
                      </Button>
                    </div>
                    {toolOut ? <pre className="max-h-44 overflow-auto whitespace-pre-wrap rounded-lg border border-emerald-500/25 bg-[#090d16] p-2.5 text-[11px] text-emerald-200">{toolOut}</pre> : null}
                  </>
                ) : null}

                {/* TAB 7: MIGRATOR + CRON + REMOTE + WATCHDOG */}
                {tab === 'migrator' ? (
                  <>
                    <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                      <div className="rounded-lg border border-white/10 bg-[#090d16] p-3">
                        <div className="mb-1.5 font-semibold text-white">🔄 Importar / Conectar Nodo Externo</div>
                        <div className="mb-2 flex flex-wrap gap-1.5">
                          <Button type="button" size="xs" variant="outline" onClick={async () => setMigrateOutput(JSON.stringify(await (await bridgeFetch(`/orca/migrate-local`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{"dryRun":true}' })).json(), null, 2))}>Simular</Button>
                          <Button type="button" size="xs" className="bg-emerald-500 font-semibold text-black" onClick={async () => setMigrateOutput(JSON.stringify(await (await bridgeFetch(`/orca/migrate-local`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{"dryRun":false}' })).json(), null, 2))}>Migrar Ahora</Button>
                          <Button type="button" size="xs" variant="outline" onClick={async () => setMigrateOutput(JSON.stringify(await (await bridgeFetch(`/orca/export-bundle`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{"includeSessionsDb":true}' })).json(), null, 2))}>Exportar .zip</Button>
                          <Button type="button" size="xs" variant="outline" onClick={async () => setMigrateOutput(JSON.stringify(await (await bridgeFetch(`/brain/git-sync`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' })).json(), null, 2))}>Sync Git Brain</Button>
                        </div>
                        <div className="flex gap-1.5">
                          <input value={pairingCode} onChange={(e) => setPairingCode(e.target.value)} placeholder="Código `Andromeda remote serve`" className="flex-1 rounded border border-white/10 bg-[#0f131c] px-2 py-1 text-xs text-white" />
                          <Button type="button" size="xs" onClick={async () => setMigrateOutput(JSON.stringify(await (await bridgeFetch(`/orca/connect-remote`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ pairingCode }) })).json(), null, 2))}>Conectar</Button>
                        </div>
                        {migrateOutput ? <pre className="mt-2 max-h-28 overflow-auto rounded bg-[#0f131c] p-2 font-mono text-[10px] text-emerald-200">{migrateOutput}</pre> : null}
                      </div>

                      <div className="rounded-lg border border-white/10 bg-[#090d16] p-3">
                        <div className="mb-1.5 flex items-center gap-1.5 font-semibold text-white">
                          <ShieldCheck className="size-3.5 text-emerald-400" /> 🛡️ Watchdog 24/7 + 📱 Remoto
                        </div>
                        <pre className="mb-2 max-h-24 overflow-auto rounded bg-[#0f131c] p-2 font-mono text-[10px] text-emerald-200">
                          {watchdogInfo ? JSON.stringify(watchdogInfo.lastCheck ?? watchdogInfo, null, 2) : 'Cargando...'}
                        </pre>
                        <div className="mb-1 text-[10px] text-slate-400">{remoteStatus}</div>
                        <div className="flex gap-1.5">
                          <input value={tgToken} onChange={(e) => setTgToken(e.target.value)} placeholder="Telegram Bot Token (opcional)" className="flex-1 rounded border border-white/10 bg-[#0f131c] px-2 py-1 text-xs text-white" />
                          <Button
                            type="button"
                            size="xs"
                            onClick={async () => {
                              try {
                                const rr = await bridgeFetch(`/remote/config`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ telegramBotToken: tgToken }) })
                                if (rr.ok) setTgToken('')
                                void onTabSelect('migrator')
                              } catch (err) {
                                setRemoteStatus(`Error: ${err instanceof Error ? err.message : String(err)}`)
                              }
                            }}
                          >
                            Guardar
                          </Button>
                        </div>
                      </div>
                    </div>

                    <div className="rounded-lg border border-white/10 bg-[#090d16] p-3">
                      <div className="mb-1.5 flex items-center gap-1.5 font-semibold text-white"><Clock className="size-3.5" /> ⏰ Cron 24/7 ({schedules.length})</div>
                      <div className="mb-2 flex gap-1.5">
                        <input value={cronName} onChange={(e) => setCronName(e.target.value)} placeholder="Nombre" className="w-36 rounded border border-white/10 bg-[#0f131c] px-2 py-1 text-xs text-white" />
                        <input value={cronPrompt} onChange={(e) => setCronPrompt(e.target.value)} placeholder="Instrucción programada (cada 60 min)..." className="flex-1 rounded border border-white/10 bg-[#0f131c] px-2 py-1 text-xs text-white" />
                        <Button
                          type="button"
                          size="xs"
                          className="bg-emerald-500 font-semibold text-black"
                          onClick={async () => {
                            if (!cronPrompt.trim()) return
                            await bridgeFetch(`/schedules`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name: cronName || 'Cron', prompt: cronPrompt, scheduleType: 'interval', intervalMinutes: 60 }) })
                            setCronName('')
                            setCronPrompt('')
                            void onTabSelect('migrator')
                          }}
                        >
                          + Agregar
                        </Button>
                      </div>
                      <div className="space-y-1">
                        {schedules.map((s) => (
                          <div key={s.id} className="flex items-center justify-between rounded bg-[#0f131c] px-2.5 py-1 text-[11px]">
                            <span><strong>{s.name}</strong>: {s.prompt}</span>
                            <button type="button" onClick={async () => { await bridgeFetch(`/schedules/delete`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ id: s.id }) }); void onTabSelect('migrator') }}>
                              <Trash2 className="size-3.5 text-red-400" />
                            </button>
                          </div>
                        ))}
                      </div>
                    </div>
                  </>
                ) : null}

                {/* TAB 8: MACROS & SKILLS */}
                {tab === 'macros' ? (
                  <>
                    <div className="flex flex-col gap-2 rounded-lg border border-white/10 bg-[#090d16] p-3">
                      <div className="font-semibold text-white">🎬 Grabar Macro → Skill Automática</div>
                      <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                        <input value={macroName} onChange={(e) => setMacroName(e.target.value)} placeholder="Nombre de la Skill" className="rounded border border-white/10 bg-[#0f131c] px-2.5 py-1.5 text-xs text-white" />
                        <input value={macroDesc} onChange={(e) => setMacroDesc(e.target.value)} placeholder="Descripción..." className="rounded border border-white/10 bg-[#0f131c] px-2.5 py-1.5 text-xs text-white" />
                      </div>
                      <div className="flex items-center justify-between">
                        <span className="text-[11px] text-slate-300">{macroRecording ? '🔴 Grabando...' : macroMsg || 'Listo'}</span>
                        {!macroRecording ? (
                          <Button
                            type="button"
                            size="xs"
                            className="gap-1 bg-red-500 text-white"
                            onClick={async () => {
                              try {
                                const r = await bridgeFetch(`/macro/start`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name: macroName || 'macro' }) })
                                const d = (await r.json().catch(() => ({}))) as { ok?: boolean; error?: string }
                                if (r.ok && d.ok !== false) {
                                  setMacroRecording(true)
                                  setMacroMsg('Grabando macro...')
                                } else {
                                  setMacroMsg(`Error: ${d.error || `HTTP ${r.status}`}`)
                                }
                              } catch (err) {
                                setMacroMsg(`Error: ${err instanceof Error ? err.message : String(err)}`)
                              }
                            }}
                          >
                            <Film className="size-3" /> Grabar
                          </Button>
                        ) : (
                          <Button
                            type="button"
                            size="xs"
                            className="gap-1 bg-emerald-500 font-semibold text-black"
                            onClick={async () => {
                              try {
                                const r = await bridgeFetch(`/macro/stop`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ description: macroDesc }) })
                                const d = (await r.json().catch(() => ({}))) as { ok?: boolean; error?: string }
                                setMacroRecording(false)
                                if (r.ok && d.ok !== false) {
                                  setMacroMsg('OK: Guardada')
                                  void onTabSelect('macros')
                                } else {
                                  setMacroMsg(`Error: ${d.error || `HTTP ${r.status}`}`)
                                }
                              } catch (err) {
                                setMacroRecording(false)
                                setMacroMsg(`Error: ${err instanceof Error ? err.message : String(err)}`)
                              }
                            }}
                          >
                            <Square className="size-3" /> Detener y Guardar
                          </Button>
                        )}
                      </div>
                    </div>
                    <div className="rounded-lg border border-white/10 bg-[#090d16] p-3">
                      <div className="mb-1.5 font-semibold text-white">🌐 Google Official Agent Skills ({googleSkills.length} disponibles) + 🔌 MCP / DeskDive</div>
                      <div className="mb-2 max-h-28 space-y-1 overflow-y-auto">
                        {googleSkills.slice(0, 12).map((gs) => (
                          <div key={gs.name} className="flex items-center justify-between rounded bg-[#0f131c] px-2 py-1 text-[11px]">
                            <span className="truncate pr-2"><strong className="text-sky-300">{gs.name}</strong> — {gs.description}</span>
                            <Button
                              type="button"
                              size="xs"
                              variant="outline"
                              onClick={async () => {
                                const d = (await (await bridgeFetch(`/skills/install-google`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name: gs.name }) })).json()) as { ok?: boolean; installedName?: string }
                                setMacroMsg(d.ok ? `✅ Google Skill "${d.installedName}" instalada` : '⚠️ Error instalando')
                                void onTabSelect('macros')
                              }}
                            >
                              {gs.installed ? '✅ Instalada' : 'Instalar'}
                            </Button>
                          </div>
                        ))}
                      </div>
                      {mcpStatus ? (
                        <div className="text-[10px] text-slate-400">
                          MCP Nativo: {mcpStatus.nativeMcpServerReady ? '✅ Listo (`freefall.jp_harness_mcp`)' : '❌'} · DeskDive Rust: {mcpStatus.deskdiveCloned ? '✅ Clonado' : '❌'} · Móvil: <code className="text-emerald-300">{`${getBridgeUrl()}/mobile`}</code>
                        </div>
                      ) : null}
                    </div>
                    <div className="max-h-40 space-y-1.5 overflow-y-auto">
                      {skills.map((sk) => (
                        <div key={sk.name} className="rounded border border-white/10 bg-[#090d16] p-2.5">
                          <span className="font-semibold text-emerald-300">{sk.name} <span className="text-[10px] text-slate-400">v{sk.version ?? 1} · {sk.category}</span></span>
                          <p className="mt-0.5 line-clamp-2 text-[11px] text-slate-400">{sk.procedure}</p>
                        </div>
                      ))}
                    </div>
                  </>
                ) : null}

                {/* TAB 9: CREADOR DE BOTS & GRUPOS POR PROMPT */}
                {tab === 'bot-creator' ? (
                  <>
                    <div className="rounded-lg border border-white/10 bg-[#090d16] p-3">
                      <div className="mb-1 flex items-center justify-between">
                        <span className="font-semibold text-white">
                          🤖 Creador Automático de Bots & Grupos por Prompt
                        </span>
                        <span className="text-[10px] text-emerald-300">
                          Aparecen directo en la barra de Bots de Andromeda
                        </span>
                      </div>
                      {/* Arquitecto Empresarial Automático desde 1 sola meta */}
                      <div className="mb-3 rounded-lg border border-sky-500/30 bg-sky-500/10 p-2.5">
                        <div className="mb-1 flex items-center justify-between">
                          <span className="flex items-center gap-1.5 font-semibold text-sky-200">
                            <Sparkles className="size-3.5 text-sky-300" />
                            🏢 Crear Empresa desde Cero (Arquitecto IA)
                          </span>
                          <span className="text-[10px] text-sky-300">
                            Diseña todos los bots + prompts expertos automáticamente
                          </span>
                        </div>
                        <p className="mb-2 text-[11px] text-slate-300">
                          Escribe tu meta (ej. <em>&quot;Crear un sistema de dropshipping que facture $1M USD/mes&quot;</em>). Andromeda diseña el organigrama élite, redacta prompts profundos sin límite de 1,000 caracteres y los carga listos para crear en 1 clic.
                        </p>
                        <div className="mb-2 grid grid-cols-1 gap-2 sm:grid-cols-4">
                          <input
                            value={archGoal}
                            onChange={(e) => setArchGoal(e.target.value)}
                            placeholder="Meta empresarial (ej. SaaS B2B de IA a $500k/mes)"
                            className="rounded border border-white/15 bg-[#0f131c] px-2.5 py-1.5 text-xs text-white sm:col-span-2"
                          />
                          <input
                            value={archCompany}
                            onChange={(e) => setArchCompany(e.target.value)}
                            placeholder="Nombre grupo (opcional)"
                            className="rounded border border-white/15 bg-[#0f131c] px-2.5 py-1.5 text-xs text-white"
                          />
                          <input
                            type="number"
                            min={4}
                            max={16}
                            value={archCount}
                            onChange={(e) => setArchCount(Number(e.target.value) || 10)}
                            title="Cantidad de bots especialistas"
                            className="rounded border border-white/15 bg-[#0f131c] px-2.5 py-1.5 text-xs text-white"
                          />
                        </div>
                        <Button
                          type="button"
                          size="sm"
                          disabled={archBusy || !archGoal.trim()}
                          onClick={async () => {
                            setArchBusy(true)
                            setBcLog(`🧠 Arquitecto IA de Andromeda diseñando ${archCount} especialistas para: "${archGoal}"...`)
                            try {
                              const res = await bridgeFetch(`/bots/architect-company`, {
                                method: 'POST',
                                headers: { 'Content-Type': 'application/json' },
                                body: JSON.stringify({
                                  goal: archGoal,
                                  companyName: archCompany,
                                  botCount: archCount
                                })
                              })
                              const d = (await res.json()) as {
                                ok?: boolean
                                groupName?: string
                                count?: number
                                llmUsed?: string
                                promptText?: string
                                error?: string
                              }
                              if (d.ok && d.promptText) {
                                setBcPrompt(d.promptText)
                                if (d.groupName) setBcGroupName(d.groupName)
                                setBcCreateGroup(true)
                                setBcLog(
                                  `✅ Estructura empresarial generada (${d.count} bots élite vía ${d.llmUsed}).\nGrupo: ${d.groupName}\n👉 Ahora haz clic en "✨ Crear Bots y Grupo en Andromeda" abajo para desplegarlos en 1 clic.`
                                )
                              } else {
                                setBcLog(`⚠️ ${d.error ?? 'Error diseñando empresa'}`)
                              }
                            } catch (err) {
                              setBcLog(`❌ Error: ${err instanceof Error ? err.message : String(err)}`)
                            } finally {
                              setArchBusy(false)
                            }
                          }}
                          className="bg-sky-400 font-semibold text-black hover:bg-sky-300"
                        >
                          {archBusy ? <Loader2 className="mr-1.5 size-3.5 animate-spin" /> : <Sparkles className="mr-1.5 size-3.5" />}
                          Diseñar Empresa Completa con IA
                        </Button>
                      </div>
                      <p className="mb-2 text-[11px] text-slate-400">
                        Pega la lista de bots (o edita la que generó el Arquitecto IA arriba). Sin límite de 1,000 caracteres: cada bot guarda su{' '}
                        <code>SOUL.md</code>, skills y grupo en Andromeda.
                      </p>
                      <textarea
                        value={bcPrompt}
                        onChange={(e) => setBcPrompt(e.target.value)}
                        rows={8}
                        placeholder={`1. MI-BOT — Rol / Sobrenombre\nEres MI-BOT...\n\n2. OTRO-BOT — Auditor\nEres OTRO-BOT...`}
                        className="mb-2 w-full rounded-lg border border-white/15 bg-[#0f131c] p-2.5 text-xs text-white outline-none focus:border-emerald-400"
                      />
                      <div className="mb-2 flex flex-wrap items-center gap-2">
                        <label className="text-[11px] text-slate-300">
                          Agente/Modelo:
                          <select
                            value={bcAgent}
                            onChange={(e) =>
                              setBcAgent(e.target.value as 'opencode2' | 'claude' | 'codex' | 'antigravity')
                            }
                            className="ml-1.5 rounded border border-white/15 bg-[#0f131c] px-2 py-1 text-xs text-white"
                          >
                            <option value="opencode2">OpenCode (DeepSeek)</option>
                            <option value="claude">Claude Code</option>
                            <option value="codex">OpenAI Codex</option>
                            <option value="antigravity">Antigravity (agy)</option>
                          </select>
                        </label>
                        <label className="flex items-center gap-1.5 text-[11px] text-slate-300">
                          <input
                            type="checkbox"
                            checked={bcCreateGroup}
                            onChange={(e) => setBcCreateGroup(e.target.checked)}
                            className="accent-emerald-400"
                          />
                          Crear grupo con todos:
                        </label>
                        {bcCreateGroup ? (
                          <input
                            value={bcGroupName}
                            onChange={(e) => setBcGroupName(e.target.value)}
                            placeholder="Nombre del grupo o empresa"
                            className="min-w-[180px] flex-1 rounded border border-white/15 bg-[#0f131c] px-2 py-1 text-xs text-white"
                          />
                        ) : null}
                      </div>
                      <Button
                        type="button"
                        size="sm"
                        disabled={bcBusy || !bcPrompt.trim()}
                        onClick={async () => {
                          setBcBusy(true)
                          setBcLog('⏳ Analizando lista de bots...')
                          try {
                            const parsed = (await (
                              await bridgeFetch(`/bots/parse-spec`, {
                                method: 'POST',
                                headers: { 'Content-Type': 'application/json' },
                                body: JSON.stringify({ text: bcPrompt })
                              })
                            ).json()) as {
                              ok?: boolean
                              bots?: Array<{
                                name: string
                                nickname: string
                                displayName: string
                                slug: string
                                prompt: string
                                skills: string[]
                                avatar: string
                              }>
                            }
                            const specs = parsed.bots || []
                            if (!specs.length) {
                              setBcLog('⚠️ No se detectaron bots en el texto.')
                              return
                            }
                            const lines: string[] = [`📋 Detectados ${specs.length} bots. Creando en Andromeda...`]
                            setBcLog(lines.join('\n'))
                            const createdBots: Array<{ id: string; folder: string; name: string }> = []
                            for (const spec of specs) {
                              const existing = existingBots.find(
                                (b) =>
                                  b.name.toLowerCase() === spec.displayName.toLowerCase() ||
                                  b.folder.toLowerCase() === spec.slug.toLowerCase()
                              )
                              const bot =
                                existing ??
                                (await createBot(LOCAL_EXECUTION_HOST_ID, {
                                  name: spec.displayName,
                                  agent: bcAgent
                                }))
                              await bridgeFetch(`/bots/write-files`, {
                                method: 'POST',
                                headers: { 'Content-Type': 'application/json' },
                                body: JSON.stringify({
                                  folder: bot.folder,
                                  name: spec.name,
                                  nickname: spec.nickname,
                                  prompt: spec.prompt,
                                  skills: spec.skills,
                                  avatar: spec.avatar,
                                  agent: bcAgent
                                })
                              })
                              createdBots.push({ id: bot.id, folder: bot.folder, name: bot.name })
                              lines.push(`${existing ? '♻️' : '✅'} ${bot.name} (${bot.folder})`)
                              setBcLog(lines.join('\n'))
                            }
                            if (bcCreateGroup && bcGroupName.trim() && createdBots.length >= 2) {
                              await callBotGroupRpc(
                                { hostId: LOCAL_EXECUTION_HOST_ID },
                                'bots.groups.create',
                                {
                                  name: bcGroupName.trim(),
                                  botIds: createdBots.map((b) => b.id)
                                }
                              )
                              await refreshBotGroups()
                              await bridgeFetch(`/bots/save-group-manifest`, {
                                method: 'POST',
                                headers: { 'Content-Type': 'application/json' },
                                body: JSON.stringify({
                                  groupName: bcGroupName.trim(),
                                  members: createdBots
                                })
                              })
                              lines.push(`\n🏢 Grupo creado en Andromeda: ${bcGroupName.trim()} (${createdBots.length} bots)`)
                            }
                            setBcLog(lines.join('\n'))
                          } catch (err) {
                            setBcLog(`❌ Error: ${err instanceof Error ? err.message : String(err)}`)
                          } finally {
                            setBcBusy(false)
                          }
                        }}
                        className="bg-emerald-500 font-semibold text-black hover:bg-emerald-400"
                      >
                        {bcBusy ? <Loader2 className="mr-1.5 size-3.5 animate-spin" /> : null}
                        ✨ Crear Bots y Grupo en Andromeda
                      </Button>
                    </div>
                    {bcLog ? (
                      <pre className="max-h-56 overflow-auto whitespace-pre-wrap rounded-lg border border-emerald-500/25 bg-[#090d16] p-3 text-[11px] text-emerald-200">
                        {bcLog}
                      </pre>
                    ) : null}
                  </>
                ) : null}

                {/* TAB 10: APRENDIZAJE SKILLS (PDF, TXT, YOUTUBE, LIBROS, FOTOS, VIDEOS) */}
                {tab === 'learn-skills' ? (
                  <>
                    <div className="rounded-lg border border-white/10 bg-[#090d16] p-3">
                      <div className="mb-1 flex items-center justify-between">
                        <span className="font-semibold text-white">
                          📚 Aprendizaje Skills (PDFs, Libros, YouTube, Fotos, Videos, Textos)
                        </span>
                        <span className="text-[10px] text-emerald-300">
                          Extrae Skills + Auto-limpia temporales
                        </span>
                      </div>
                      <p className="mb-2 text-[11px] text-slate-400">
                        Adjunta archivos (PDF, TXT, MD, CSV, fotos, videos), pega enlaces de YouTube o texto. El motor Rust/IA extrae todo el conocimiento, crea el <code>SKILL.md</code> y lo inyecta a tus bots o grupo.
                      </p>
                      <div className="mb-2 grid grid-cols-1 gap-2 sm:grid-cols-2">
                        <input
                          value={lsName}
                          onChange={(e) => setLsName(e.target.value)}
                          placeholder="Nombre / tema de la skill (ej. facebook-ads-scaling)"
                          className="rounded border border-white/15 bg-[#0f131c] px-2.5 py-1.5 text-xs text-white"
                        />
                        <input
                          value={lsTargetGroup}
                          onChange={(e) => setLsTargetGroup(e.target.value)}
                          placeholder="Grupo destino (ej. SHOPIFY-1M-EMPIRE, all, o vacío)"
                          className="rounded border border-white/15 bg-[#0f131c] px-2.5 py-1.5 text-xs text-white"
                        />
                      </div>
                      <div className="mb-2">
                        <label className="mb-1 block text-[11px] text-slate-300">
                          Adjuntar archivos (PDF, libros, TXT, fotos, videos):
                        </label>
                        <input
                          type="file"
                          multiple
                          accept=".pdf,.txt,.md,.csv,.json,.html,.png,.jpg,.jpeg,.webp,.mp4,.mp3,.wav"
                          onChange={async (e) => {
                            const selected = Array.from(e.target.files || [])
                            const encoded: Array<{ name: string; contentBase64: string }> = []
                            for (const file of selected) {
                              const b64 = await new Promise<string>((resolve) => {
                                const reader = new FileReader()
                                reader.onload = () => resolve(String(reader.result || ''))
                                reader.readAsDataURL(file)
                              })
                              encoded.push({ name: file.name, contentBase64: b64 })
                            }
                            setLsFiles(encoded)
                          }}
                          className="w-full rounded border border-white/15 bg-[#0f131c] px-2 py-1 text-[11px] text-slate-300"
                        />
                        {lsFiles.length > 0 ? (
                          <div className="mt-1 text-[10px] text-emerald-300">
                            📎 {lsFiles.length} archivo(s) listos: {lsFiles.map((f) => f.name).join(', ')}
                          </div>
                        ) : null}
                      </div>
                      <textarea
                        value={lsUrls}
                        onChange={(e) => setLsUrls(e.target.value)}
                        rows={2}
                        placeholder="Enlaces de YouTube o URLs web/PDF (uno por línea)..."
                        className="mb-2 w-full rounded border border-white/15 bg-[#0f131c] p-2 text-xs text-white"
                      />
                      <textarea
                        value={lsText}
                        onChange={(e) => setLsText(e.target.value)}
                        rows={3}
                        placeholder="O pega aquí textos, apuntes, transcripciones o investigaciones..."
                        className="mb-2 w-full rounded border border-white/15 bg-[#0f131c] p-2 text-xs text-white"
                      />
                      <Button
                        type="button"
                        size="sm"
                        disabled={lsBusy || (!lsFiles.length && !lsUrls.trim() && !lsText.trim())}
                        onClick={async () => {
                          setLsBusy(true)
                          setLsOutput('⏳ Analizando fuentes, extrayendo aprendizaje y sintetizando SKILL.md...')
                          try {
                            const res = await bridgeFetch(`/skills/learn`, {
                              method: 'POST',
                              headers: { 'Content-Type': 'application/json' },
                              body: JSON.stringify({
                                files: lsFiles,
                                urls: lsUrls.split('\n').map((s) => s.trim()).filter(Boolean),
                                rawText: lsText,
                                skillNameHint: lsName,
                                targetGroup: lsTargetGroup.trim()
                              })
                            })
                            const d = (await res.json()) as {
                              ok?: boolean
                              skillSlug?: string
                              llmUsed?: string
                              engineUsed?: string
                              sourcesCount?: number
                              preview?: string
                              injection?: { injectedCount?: number }
                              error?: string
                            }
                            if (d.ok) {
                              setLsOutput(
                                `✅ Skill creada: ${d.skillSlug}\n⚙️ Motor: ${d.engineUsed} · LLM: ${d.llmUsed} · Fuentes: ${d.sourcesCount}\n💉 Inyectada en: ${d.injection?.injectedCount ?? 0} bot(s)\n\n${d.preview ?? ''}`
                              )
                            } else {
                              setLsOutput(`⚠️ ${d.error ?? 'Error'}`)
                            }
                          } catch (err) {
                            setLsOutput(`❌ Error: ${err instanceof Error ? err.message : String(err)}`)
                          } finally {
                            setLsBusy(false)
                          }
                        }}
                        className="bg-emerald-500 font-semibold text-black hover:bg-emerald-400"
                      >
                        {lsBusy ? <Loader2 className="mr-1.5 size-3.5 animate-spin" /> : null}
                        📚 Aprender y Crear Skill
                      </Button>
                    </div>
                    {lsOutput ? (
                      <pre className="max-h-56 overflow-auto whitespace-pre-wrap rounded-lg border border-emerald-500/25 bg-[#090d16] p-3 text-[11px] text-emerald-200">
                        {lsOutput}
                      </pre>
                    ) : null}
                  </>
                ) : null}

                {/* TAB 11: INVESTIGADOR WEB AUTÓNOMO -> SKILLS + AUTO-LIMPIEZA + ECOSYSTEM */}
                {tab === 'web-research' ? (
                  <>
                    <div className="rounded-lg border border-white/10 bg-[#090d16] p-3">
                      <div className="mb-1 flex items-center justify-between">
                        <span className="font-semibold text-white">
                          🌐 Investigador Web Autónomo → Skills (Motor Rust + Auto-Limpieza)
                        </span>
                        <Button
                          type="button"
                          size="xs"
                          variant="outline"
                          onClick={async () => {
                            try {
                              const resp = await bridgeFetch(`/ecosystem/status`)
                              const d = (await resp.json().catch(() => ({}))) as Record<string, unknown>
                              if (resp.ok) setEcoStatus(d)
                              else setEcoStatus({ error: `HTTP ${resp.status}` })
                            } catch (err) {
                              setEcoStatus({ error: err instanceof Error ? err.message : String(err) })
                            }
                          }}
                        >
                          Estado Stack
                        </Button>
                      </div>
                      {ecoStatus ? (
                        <div className="mb-2 flex flex-wrap gap-2 rounded border border-emerald-500/20 bg-emerald-500/5 px-2.5 py-1.5 text-[10px] text-emerald-200">
                          <span>🦀 Rust Engine: {ecoStatus.rustEngineReady ? '✅ Activo' : '⚠️ Fallback Python'}</span>
                          <span>⚡ 100x Engineer: {ecoStatus.engineer100xInstalled ? '✅ Instalado' : '❌'}</span>
                          <span>🤝 OpenWork Cowork: {ecoStatus.openworkCoworkCloned ? '✅ Integrado' : '❌'}</span>
                          <span>📚 Skills: {String(ecoStatus.learnedSkillsCount ?? 0)}</span>
                        </div>
                      ) : null}
                      <p className="mb-2 text-[11px] text-slate-400">
                        Escribe un tema (ej. <em>&quot;Dropshipping en Shopify 2026: creativos, testeo y escalado&quot;</em>). El agente busca en internet, YouTube y PDFs en paralelo con <strong>Rust</strong>, sintetiza las skills, <strong>borra todo lo descargado para no llenar el disco</strong> y las inyecta a tus bots o grupo.
                      </p>
                      <input
                        value={wrTopic}
                        onChange={(e) => setWrTopic(e.target.value)}
                        placeholder="Tema a investigar a fondo en todo internet..."
                        className="mb-2 w-full rounded border border-white/15 bg-[#0f131c] px-2.5 py-1.5 text-xs text-white"
                      />
                      <div className="mb-2 flex flex-wrap items-center gap-3 text-[11px] text-slate-300">
                        <label className="flex items-center gap-1">
                          <input type="checkbox" checked={wrWeb} onChange={(e) => setWrWeb(e.target.checked)} className="accent-emerald-400" />
                          Web / Artículos
                        </label>
                        <label className="flex items-center gap-1">
                          <input type="checkbox" checked={wrYt} onChange={(e) => setWrYt(e.target.checked)} className="accent-emerald-400" />
                          YouTube
                        </label>
                        <label className="flex items-center gap-1">
                          <input type="checkbox" checked={wrPdf} onChange={(e) => setWrPdf(e.target.checked)} className="accent-emerald-400" />
                          PDFs / Slides
                        </label>
                        <label className="flex items-center gap-1">
                          <input type="checkbox" checked={wrBaidu} onChange={(e) => setWrBaidu(e.target.checked)} className="accent-cyan-400" />
                          Baidu (CN)
                        </label>
                        <label className="flex items-center gap-1">
                          <input type="checkbox" checked={wrUseBrowser} onChange={(e) => setWrUseBrowser(e.target.checked)} className="accent-rose-400" />
                          Blood Browser JS
                        </label>
                        <select
                          value={wrTargetLang}
                          onChange={(e) => setWrTargetLang(e.target.value)}
                          className="rounded border border-white/15 bg-[#0f131c] px-1.5 py-0.5 text-[11px] text-white"
                          title="Idioma destino de traducción"
                        >
                          <option value="es">🇪🇸 Traducir a ES</option>
                          <option value="en">🇺🇸 EN</option>
                          <option value="pt">🇧🇷 PT</option>
                          <option value="fr">🇫🇷 FR</option>
                          <option value="de">🇩🇪 DE</option>
                          <option value="zh">🇨🇳 ZH</option>
                          <option value="ja">🇯🇵 JA</option>
                        </select>
                        <div className="flex w-full flex-wrap items-center gap-1 pt-1 text-[10px]">
                          <span className="text-slate-400">Idiomas de búsqueda:</span>
                          {['es', 'en', 'zh', 'fr', 'de', 'ja', 'pt'].map((lg) => (
                            <button
                              key={lg}
                              type="button"
                              onClick={() =>
                                setWrSearchLangs((prev) =>
                                  prev.includes(lg) ? prev.filter((x) => x !== lg) : [...prev, lg]
                                )
                              }
                              className={`rounded border px-1.5 py-0.5 uppercase ${
                                wrSearchLangs.includes(lg)
                                  ? 'border-cyan-400/60 bg-cyan-500/20 text-cyan-200'
                                  : 'border-white/10 bg-white/5 text-slate-400'
                              }`}
                            >
                              {lg === 'zh' ? 'ZH/Baidu' : lg}
                            </button>
                          ))}
                        </div>
                        <input
                          value={wrTargetGroup}
                          onChange={(e) => setWrTargetGroup(e.target.value)}
                          placeholder="Inyectar en grupo (ej. SHOPIFY-1M-EMPIRE)"
                          className="min-w-[180px] flex-1 rounded border border-white/15 bg-[#0f131c] px-2 py-1 text-xs text-white"
                        />
                      </div>
                      <Button
                        type="button"
                        size="sm"
                        disabled={wrBusy || !wrTopic.trim()}
                        onClick={async () => {
                          setWrBusy(true)
                          setWrOutput(`🔎 Investigando "${wrTopic}" en Web, YouTube y PDFs con motor Rust...`)
                          try {
                            const res = await bridgeFetch(`/research/to-skills`, {
                              method: 'POST',
                              headers: { 'Content-Type': 'application/json' },
                              body: JSON.stringify({
                                topic: wrTopic,
                                includeWeb: wrWeb,
                                includeYoutube: wrYt,
                                includePdfs: wrPdf,
                                targetGroup: wrTargetGroup.trim(),
                                targetLanguage: wrTargetLang,
                                searchLanguages: wrSearchLangs,
                                includeBaidu: wrBaidu,
                                useBrowser: wrUseBrowser
                              })
                            })
                            const d = (await res.json()) as {
                              ok?: boolean
                              skillSlug?: string
                              engineUsed?: string
                              llmUsed?: string
                              sourcesAnalyzed?: number
                              injection?: { injectedCount?: number }
                              cleanup?: { removed_files?: number; freed_mb?: number; engine?: string }
                              preview?: string
                              error?: string
                            }
                            if (d.ok) {
                              setWrOutput(
                                `✅ Investigación completada → Skill: ${d.skillSlug}\n🦀 Motor: ${d.engineUsed} · LLM: ${d.llmUsed} · Fuentes: ${d.sourcesAnalyzed}\n🧹 Auto-limpieza (${d.cleanup?.engine ?? 'ok'}): ${d.cleanup?.removed_files ?? 0} archivo(s) borrados (${(d.cleanup?.freed_mb ?? 0).toFixed(2)} MB liberados)\n💉 Inyectada en: ${d.injection?.injectedCount ?? 0} bot(s)\n\n${d.preview ?? ''}`
                              )
                            } else {
                              setWrOutput(`⚠️ ${d.error ?? 'Error'}`)
                            }
                          } catch (err) {
                            setWrOutput(`❌ Error: ${err instanceof Error ? err.message : String(err)}`)
                          } finally {
                            setWrBusy(false)
                          }
                        }}
                        className="bg-emerald-500 font-semibold text-black hover:bg-emerald-400"
                      >
                        {wrBusy ? <Loader2 className="mr-1.5 size-3.5 animate-spin" /> : null}
                        🔎 Investigar, Crear Skills y Auto-Limpiar
                      </Button>
                    </div>
                    {wrOutput ? (
                      <pre className="max-h-56 overflow-auto whitespace-pre-wrap rounded-lg border border-emerald-500/25 bg-[#090d16] p-3 text-[11px] text-emerald-200">
                        {wrOutput}
                      </pre>
                    ) : null}
                  </>
                ) : null}

                {/* TAB 12: SEGURIDAD APPSEC (AUDITORÍA DEFENSIVA SAST / OWASP) */}
                {tab === 'security' ? (
                  <>
                    <div className="rounded-lg border border-white/10 bg-[#090d16] p-3">
                      <div className="mb-1 flex items-center justify-between">
                        <span className="font-semibold text-white">
                          🛡️ Auditoría de Seguridad AppSec (SAST Defensivo · OWASP Top 10)
                        </span>
                        {secScore !== null ? (
                          <span
                            className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold ${
                              secScore >= 85
                                ? 'bg-emerald-500/20 text-emerald-300'
                                : secScore >= 60
                                  ? 'bg-amber-500/20 text-amber-300'
                                  : 'bg-red-500/20 text-red-300'
                            }`}
                          >
                            Security Score: {secScore}/100
                          </span>
                        ) : null}
                      </div>
                      <p className="mb-2 text-[11px] text-slate-400">
                        Audita código propio o de clientes (secretos expuestos, SQLi, XSS, Command Injection, IDOR, CORS, TLS) y entrega un plan de remediación <code>SECURITY_AUDIT.md</code> directo a la memoria de tu bot o grupo.
                      </p>
                      <div className="mb-2 grid grid-cols-1 gap-2 sm:grid-cols-2">
                        <input
                          value={secPath}
                          onChange={(e) => setSecPath(e.target.value)}
                          placeholder="Ruta del proyecto o carpeta de bot (ej. services/freefall-windows/src)"
                          className="rounded border border-white/15 bg-[#0f131c] px-2.5 py-1.5 text-xs text-white"
                        />
                        <input
                          value={secGroup}
                          onChange={(e) => setSecGroup(e.target.value)}
                          placeholder="Enviar reporte a grupo/bot (ej. SHOPIFY-1M-EMPIRE)"
                          className="rounded border border-white/15 bg-[#0f131c] px-2.5 py-1.5 text-xs text-white"
                        />
                      </div>
                      <Button
                        type="button"
                        size="sm"
                        disabled={secBusy || !secPath.trim()}
                        onClick={async () => {
                          setSecBusy(true)
                          setSecOutput('🛡️ Escaneando código con reglas defensivas SAST / OWASP Top 10...')
                          try {
                            const res = await bridgeFetch(`/security/audit`, {
                              method: 'POST',
                              headers: { 'Content-Type': 'application/json' },
                              body: JSON.stringify({ targetPath: secPath.trim(), sendToGroup: secGroup.trim() })
                            })
                            const d = (await res.json()) as {
                              ok?: boolean
                              score?: number
                              reportMarkdown?: string
                              notifiedBots?: string[]
                              markdown?: string
                              deliveredTo?: string[]
                              error?: string
                            }
                            if (d.ok) {
                              setSecScore(typeof d.score === 'number' ? d.score : null)
                              const bots = d.notifiedBots ?? d.deliveredTo ?? []
                              const deliv = bots.length ? `\n\nReporte entregado a ${bots.length} bot(s).` : ''
                              setSecOutput(`${d.reportMarkdown ?? d.markdown ?? ''}${deliv}`)
                            } else {
                              setSecOutput(`⚠️ ${d.error ?? 'Error ejecutando auditoría'}`)
                            }
                          } catch (err) {
                            setSecOutput(`❌ Error: ${err instanceof Error ? err.message : String(err)}`)
                          } finally {
                            setSecBusy(false)
                          }
                        }}
                        className="bg-emerald-500 font-semibold text-black hover:bg-emerald-400"
                      >
                        {secBusy ? <Loader2 className="mr-1.5 size-3.5 animate-spin" /> : <ShieldCheck className="mr-1.5 size-3.5" />}
                        Auditar Proyecto / Grupo
                      </Button>
                    </div>
                    {secOutput ? (
                      <pre className="max-h-64 overflow-auto whitespace-pre-wrap rounded-lg border border-emerald-500/25 bg-[#090d16] p-3 text-[11px] text-emerald-100">
                        {secOutput}
                      </pre>
                    ) : null}
                  </>
                ) : null}

                {/* TAB 13: CANVAS / A2UI + CREATOR MODE + SLIDES */}
                {tab === 'canvas-creator' ? (
                  <>
                    <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
                      <div className="rounded-lg border border-white/10 bg-[#090d16] p-3">
                        <div className="mb-1 flex items-center gap-1.5 font-semibold text-white">
                          <Palette className="size-3.5 text-emerald-400" />
                          ✨ Creator Mode (Micro-Plugins en Caliente)
                        </div>
                        <p className="mb-2 text-[11px] text-slate-400">
                          Pide cualquier widget, calculadora o dashboard interactivo. Andromeda lo programa e instala al instante sin reiniciar.
                        </p>
                        <input
                          value={cmName}
                          onChange={(e) => setCmName(e.target.value)}
                          placeholder="Nombre del widget (ej. Calculadora ROAS Shopify)"
                          className="mb-2 w-full rounded border border-white/15 bg-[#0f131c] px-2.5 py-1.5 text-xs text-white"
                        />
                        <textarea
                          value={cmPrompt}
                          onChange={(e) => setCmPrompt(e.target.value)}
                          rows={2}
                          placeholder="Describe el widget interactivo que quieres generar..."
                          className="mb-2 w-full rounded border border-white/15 bg-[#0f131c] p-2 text-xs text-white"
                        />
                        <Button
                          type="button"
                          size="sm"
                          disabled={cmBusy || !cmPrompt.trim()}
                          onClick={async () => {
                            setCmBusy(true)
                            setCmMsg('✨ Generando micro-plugin interactivo en caliente...')
                            try {
                              const res = await bridgeFetch(`/creator/build-plugin`, {
                                method: 'POST',
                                headers: { 'Content-Type': 'application/json' },
                                body: JSON.stringify({ prompt: cmPrompt, pluginName: cmName })
                              })
                              const d = (await res.json()) as {
                                ok?: boolean
                                html?: string
                                plugin?: { slug: string; name: string; llmUsed?: string }
                                error?: string
                              }
                              if (d.ok && d.html) {
                                setCanvasHtml(d.html)
                                setCmMsg(`✅ Plugin instalado en caliente: ${d.plugin?.name} (${d.plugin?.llmUsed ?? 'ok'})`)
                                const pl = (await (await bridgeFetch(`/plugins/list`)).json()) as {
                                  plugins?: Array<{ slug: string; name: string; html?: string }>
                                }
                                setPluginsList(pl.plugins ?? [])
                              } else {
                                setCmMsg(`Error: ${d.error ?? 'Error'}`)
                              }
                            } catch (err) {
                              setCmMsg(`Error: ${err instanceof Error ? err.message : String(err)}`)
                            } finally {
                              setCmBusy(false)
                            }
                          }}
                          className="bg-emerald-500 font-semibold text-black hover:bg-emerald-400"
                        >
                          {cmBusy ? <Loader2 className="mr-1.5 size-3.5 animate-spin" /> : null}
                          Crear e Instalar Plugin
                        </Button>
                      </div>

                      <div className="rounded-lg border border-white/10 bg-[#090d16] p-3">
                        <div className="mb-1 flex items-center gap-1.5 font-semibold text-white">
                          <Presentation className="size-3.5 text-sky-400" />
                          📊 Generador de Presentaciones (Andromeda Slides)
                        </div>
                        <p className="mb-2 text-[11px] text-slate-400">
                          Genera decks ejecutivos navegables con flechas del teclado directo en el Canvas.
                        </p>
                        <input
                          value={slideTopic}
                          onChange={(e) => setSlideTopic(e.target.value)}
                          placeholder="Tema de la presentación (ej. Plan Escala $1M/mes)"
                          className="mb-2 w-full rounded border border-white/15 bg-[#0f131c] px-2.5 py-1.5 text-xs text-white"
                        />
                        <div className="mb-2 flex gap-2">
                          <input
                            value={slideNotes}
                            onChange={(e) => setSlideNotes(e.target.value)}
                            placeholder="Notas opcionales..."
                            className="flex-1 rounded border border-white/15 bg-[#0f131c] px-2.5 py-1.5 text-xs text-white"
                          />
                          <input
                            type="number"
                            min={3}
                            max={15}
                            value={slideCount}
                            onChange={(e) => setSlideCount(Number(e.target.value) || 6)}
                            className="w-16 rounded border border-white/15 bg-[#0f131c] px-2 py-1.5 text-xs text-white"
                          />
                        </div>
                        <Button
                          type="button"
                          size="sm"
                          disabled={slideBusy || !slideTopic.trim()}
                          onClick={async () => {
                            setSlideBusy(true)
                            setCmMsg('📊 Generando presentación ejecutiva...')
                            try {
                              const res = await bridgeFetch(`/slides/generate`, {
                                method: 'POST',
                                headers: { 'Content-Type': 'application/json' },
                                body: JSON.stringify({ topic: slideTopic, notes: slideNotes, slidesCount: slideCount })
                              })
                              const d = (await res.json()) as {
                                ok?: boolean
                                html?: string
                                slidesCount?: number
                                title?: string
                                error?: string
                              }
                              if (d.ok && d.html) {
                                setCanvasHtml(d.html)
                                setCmMsg(`✅ Slides listas: "${d.title}" (${d.slidesCount} diapositivas)`)
                              } else {
                                setCmMsg(`Error: ${d.error ?? 'Error'}`)
                              }
                            } catch (err) {
                              setCmMsg(`Error: ${err instanceof Error ? err.message : String(err)}`)
                            } finally {
                              setSlideBusy(false)
                            }
                          }}
                          className="bg-sky-400 font-semibold text-black hover:bg-sky-300"
                        >
                          {slideBusy ? <Loader2 className="mr-1.5 size-3.5 animate-spin" /> : null}
                          Generar Slides
                        </Button>
                      </div>
                    </div>

                    {pluginsList.length > 0 ? (
                      <div className="flex flex-wrap items-center gap-1.5 rounded-lg border border-white/10 bg-[#090d16] px-3 py-2">
                        <span className="text-[11px] font-semibold text-slate-300">🧩 Plugins instalados ({pluginsList.length}):</span>
                        {pluginsList.map((p) => (
                          <div key={p.slug} className="flex items-center overflow-hidden rounded bg-white/10">
                            <button
                              type="button"
                              onClick={() => p.html && setCanvasHtml(p.html)}
                              className="px-2 py-0.5 text-[11px] text-emerald-300 hover:bg-emerald-500/20"
                            >
                              {p.name}
                            </button>
                            <a
                              href={bridgeAssetUrl(`/plugins/download/${p.slug}`)}
                              download={`andromeda-plugin-${p.slug}.html`}
                              title="Descargar plugin autocontenido (.html)"
                              className="border-l border-white/10 px-1.5 py-0.5 text-sky-300 hover:bg-sky-500/20"
                            >
                              <Download className="size-3" />
                            </a>
                          </div>
                        ))}
                      </div>
                    ) : null}

                    {cmMsg ? <div className="text-[11px] text-emerald-300">{cmMsg}</div> : null}

                    {canvasHtml ? (
                      <div className="overflow-hidden rounded-lg border border-emerald-500/30 bg-[#070b14]">
                        <iframe
                          title="Andromeda Canvas A2UI"
                          srcDoc={canvasHtml}
                          sandbox="allow-scripts"
                          className="h-[340px] w-full border-0"
                        />
                      </div>
                    ) : null}
                  </>
                ) : null}

                {/* TAB 14: GATEWAY OMNICANAL (IDEMPOTENCIA) + ANDROMEDA HUB */}
                {tab === 'gateway-hub' ? (
                  <>
                    <div className="rounded-lg border border-white/10 bg-[#090d16] p-3">
                      <div className="mb-1 flex items-center justify-between">
                        <span className="font-semibold text-white">
                          🌐 Gateway Omnicanal Unificado (WhatsApp, Telegram, Discord, Slack, Signal, iMessage, Teams)
                        </span>
                        <span className="text-[10px] text-emerald-300">
                          Idempotency-Key estricto · {gwStatus?.idempotencyKeysTracked ?? 0} llaves registradas
                        </span>
                      </div>
                      <div className="mb-2 flex flex-wrap gap-1.5">
                        {(gwStatus?.channels ?? []).map((ch) => (
                          <span key={ch.id} className="rounded bg-white/5 px-2 py-0.5 text-[10px] text-slate-300 ring-1 ring-white/10">
                            {ch.name}
                          </span>
                        ))}
                      </div>
                      <div className="mb-2 grid grid-cols-1 gap-2 sm:grid-cols-4">
                        <select
                          value={gwChannel}
                          onChange={(e) => setGwChannel(e.target.value)}
                          className="rounded border border-white/15 bg-[#0f131c] px-2 py-1.5 text-xs text-white"
                        >
                          <option value="whatsapp">WhatsApp</option>
                          <option value="telegram">Telegram</option>
                          <option value="discord">Discord</option>
                          <option value="slack">Slack</option>
                          <option value="signal">Signal</option>
                          <option value="imessage">iMessage</option>
                          <option value="teams">Teams</option>
                          <option value="webchat">WebChat</option>
                        </select>
                        <input
                          value={gwSender}
                          onChange={(e) => setGwSender(e.target.value)}
                          placeholder="Remitente"
                          className="rounded border border-white/15 bg-[#0f131c] px-2 py-1.5 text-xs text-white"
                        />
                        <input
                          value={gwTargetBot}
                          onChange={(e) => setGwTargetBot(e.target.value)}
                          placeholder="Bot destino (ej. NEXUS-CEO)"
                          className="rounded border border-white/15 bg-[#0f131c] px-2 py-1.5 text-xs text-white"
                        />
                        <input
                          value={gwIdemKey}
                          onChange={(e) => setGwIdemKey(e.target.value)}
                          placeholder="Idempotency-Key (opcional)"
                          className="rounded border border-white/15 bg-[#0f131c] px-2 py-1.5 text-xs text-white"
                        />
                      </div>
                      <div className="mb-2 flex gap-2">
                        <input
                          value={gwText}
                          onChange={(e) => setGwText(e.target.value)}
                          placeholder="Mensaje de prueba para la bandeja omnicanal..."
                          className="flex-1 rounded border border-white/15 bg-[#0f131c] px-2.5 py-1.5 text-xs text-white"
                        />
                        <Button
                          type="button"
                          size="sm"
                          disabled={!gwText.trim()}
                          onClick={async () => {
                            try {
                              const res = await bridgeFetch(`/gateway/inbound`, {
                                method: 'POST',
                                headers: { 'Content-Type': 'application/json' },
                                body: JSON.stringify({
                                  channel: gwChannel,
                                  sender: gwSender,
                                  text: gwText,
                                  idempotencyKey: gwIdemKey,
                                  targetBot: gwTargetBot
                                })
                              })
                              const d = (await res.json().catch(() => ({}))) as { ok?: boolean; deduplicated?: boolean; note?: string; error?: string; entry?: { id: string } }
                              if (!res.ok || d.ok === false) {
                                setGwLog(`Error: ${d.error || `HTTP ${res.status}`}`)
                                return
                              }
                              setGwLog(
                                d.deduplicated
                                  ? `Deduplicado por Idempotency-Key (${d.note})`
                                  : `OK: Ingresado en bandeja omnicanal: ${d.entry?.id ?? 'ok'}`
                              )
                              const st = (await (await bridgeFetch(`/gateway/status`)).json()) as typeof gwStatus
                              setGwStatus(st)
                            } catch (err) {
                              setGwLog(`Error: ${err instanceof Error ? err.message : String(err)}`)
                            }
                          }}
                          className="bg-emerald-500 font-semibold text-black hover:bg-emerald-400"
                        >
                          Enviar al Gateway
                        </Button>
                      </div>
                      {gwLog ? <div className="mb-2 text-[11px] text-emerald-300">{gwLog}</div> : null}
                      {(gwStatus?.recentMessages ?? []).length > 0 ? (
                        <div className="max-h-36 space-y-1 overflow-auto rounded border border-white/10 bg-[#0f131c] p-2 text-[11px]">
                          {(gwStatus?.recentMessages ?? []).slice(0, 8).map((m) => (
                            <div key={m.id} className="flex items-center justify-between gap-2 border-b border-white/5 pb-1">
                              <span>
                                <strong className="text-sky-300">[{m.channel}]</strong> {m.sender} →{' '}
                                <span className="text-emerald-300">{m.targetBot}</span>: {m.text}
                              </span>
                              <span className="text-[10px] text-slate-500">{m.idempotencyKey}</span>
                            </div>
                          ))}
                        </div>
                      ) : null}
                    </div>

                    <div className="rounded-lg border border-white/10 bg-[#090d16] p-3">
                      <div className="mb-1 flex items-center justify-between">
                        <span className="font-semibold text-white">🛒 Andromeda Hub (Marketplace de Skills y Plugins)</span>
                        <span className="text-[10px] text-sky-300">
                          {hubCatalog?.skillsCount ?? 0} skills · {hubCatalog?.pluginsCount ?? 0} plugins
                        </span>
                      </div>
                      <div className="flex max-h-40 flex-wrap gap-1.5 overflow-auto">
                        {(hubCatalog?.skills ?? []).map((s) => (
                          <span key={s.slug} className="rounded bg-emerald-500/10 px-2 py-0.5 text-[10px] text-emerald-200 ring-1 ring-emerald-500/25">
                            ⚡ {s.slug}
                          </span>
                        ))}
                        {(hubCatalog?.plugins ?? []).map((p) => (
                          <span key={p.slug} className="rounded bg-sky-500/10 px-2 py-0.5 text-[10px] text-sky-200 ring-1 ring-sky-500/25">
                            🧩 {p.name}
                          </span>
                        ))}
                      </div>
                    </div>
                  </>
                ) : null}

                {/* TAB 15: CREADOR SUPER EMPRESA (RUST + INVESTIGAR WEB + APRENDIZAJE SKILLS + BARRA/ETA + AUTO-MEJORA) */}
                {tab === 'super-company' ? (
                  <>
                    <div className="rounded-lg border border-emerald-500/30 bg-[#090d16] p-3">
                      <div className="mb-1 flex items-center justify-between">
                        <span className="flex items-center gap-1.5 font-semibold text-white">
                          <Rocket className="size-4 text-emerald-400" />
                          {detectedUiLang === 'en'
                            ? 'Super Company Builder (Rust + Research + Skills + Auto-Refresh)'
                            : 'Creador Super Empresa (Rust + Investigación + Skills + Auto-Mejora)'}
                        </span>
                        <span className="inline-flex items-center gap-1 rounded bg-emerald-500/15 px-2 py-0.5 text-[10px] font-semibold text-emerald-300">
                          <Cpu className="size-3" />
                          {scJob?.engineUsed ?? 'jp-rust-engine'} · {detectedUiLang === 'en' ? 'RAM/Disk Auto-Clean' : 'Auto-Limpieza RAM/Disco'}
                        </span>
                      </div>
                      <p className="mb-2 text-[11px] text-slate-400">
                        Escribe tu meta (ej. <em>&quot;Quiero crear un sistema de dropshipping que facture $1,000,000 USD/mes&quot;</em>). Andromeda primero investiga en Web, YouTube y PDFs con <strong>Rust</strong>, sintetiza las <code>SKILL.md</code>, borra todo el material descargado, diseña toda tu Super Empresa con esas skills inyectadas y programa su auto-mejora periódica.
                      </p>
                      <textarea
                        value={scGoal}
                        onChange={(e) => setScGoal(e.target.value)}
                        rows={2}
                        placeholder="Ej: Quiero crear un sistema de dropshipping que facture $1,000,000 USD/mes o una Agencia IA B2B a $100k/mes..."
                        className="mb-2 w-full rounded border border-white/15 bg-[#0f131c] p-2 text-xs text-white"
                      />
                      <AndromedaPreflightHelper
                        goal={scGoal}
                        contextModule="super-company"
                        bridgeFetch={bridgeFetch}
                        onApplyGoal={(txt) => setScGoal(txt)}
                        language={detectedUiLang || 'es'}
                      />
                      <div className="mb-2 grid grid-cols-1 gap-2 sm:grid-cols-4">
                        <input
                          value={scCompany}
                          onChange={(e) => setScCompany(e.target.value)}
                          placeholder="Nombre Super Empresa (opcional)"
                          className="rounded border border-white/15 bg-[#0f131c] px-2 py-1.5 text-xs text-white"
                        />
                        <label className="flex items-center justify-between rounded border border-white/15 bg-[#0f131c] px-2 py-1 text-[11px] text-slate-300">
                          <span>Bots:</span>
                          <input
                            type="number"
                            min={4}
                            max={16}
                            value={scBotCount}
                            onChange={(e) => setScBotCount(Number(e.target.value) || 8)}
                            className="w-12 bg-transparent text-right text-white outline-none"
                          />
                        </label>
                        <label className="flex items-center justify-between rounded border border-white/15 bg-[#0f131c] px-2 py-1 text-[11px] text-slate-300">
                          <span>Pilares:</span>
                          <input
                            type="number"
                            min={2}
                            max={4}
                            value={scPillars}
                            onChange={(e) => setScPillars(Number(e.target.value) || 3)}
                            className="w-12 bg-transparent text-right text-white outline-none"
                          />
                        </label>
                        <select
                          value={scRefreshHours}
                          onChange={(e) => setScRefreshHours(Number(e.target.value))}
                          className="rounded border border-white/15 bg-[#0f131c] px-2 py-1.5 text-xs text-white"
                        >
                          <option value={24}>Auto-mejora: Cada 24h</option>
                          <option value={72}>Auto-mejora: Cada 72h</option>
                          <option value={168}>Auto-mejora: Cada 7 días</option>
                          <option value={0}>Auto-mejora: Solo manual</option>
                        </select>
                      </div>
                      <div className="mb-2 flex flex-wrap items-center gap-3 text-[11px] text-slate-300">
                        <label className="flex items-center gap-1">
                          <input type="checkbox" checked={scWeb} onChange={(e) => setScWeb(e.target.checked)} className="accent-emerald-400" />
                          Web / Papers
                        </label>
                        <label className="flex items-center gap-1">
                          <input type="checkbox" checked={scYt} onChange={(e) => setScYt(e.target.checked)} className="accent-emerald-400" />
                          YouTube
                        </label>
                        <label className="flex items-center gap-1">
                          <input type="checkbox" checked={scPdf} onChange={(e) => setScPdf(e.target.checked)} className="accent-emerald-400" />
                          PDFs / Guías
                        </label>
                        <Button
                          type="button"
                          size="sm"
                          disabled={Boolean(scJobId) || !scGoal.trim()}
                          onClick={async () => {
                            setScDeployLog('')
                            try {
                              const res = await bridgeFetch(`/super-company/start`, {
                                method: 'POST',
                                headers: { 'Content-Type': 'application/json' },
                                body: JSON.stringify({
                                  goal: scGoal,
                                  companyName: scCompany,
                                  botCount: scBotCount,
                                  researchPillars: scPillars,
                                  refreshHours: scRefreshHours,
                                  includeWeb: scWeb,
                                  includeYoutube: scYt,
                                  includePdfs: scPdf,
                                  targetLanguage: detectedUiLang || 'es',
                                  includeBaidu: true,
                                  useBrowser: true
                                })
                              })
                              const d = (await res.json().catch(() => ({}))) as { ok?: boolean; jobId?: string; etaSeconds?: number; error?: string }
                              if (res.ok && d.ok && d.jobId) {
                                setScJobId(d.jobId)
                                setScJob({
                                  status: 'running',
                                  progress: 5,
                                  phase: 'Iniciando investigación profunda en Rust...',
                                  elapsedSeconds: 0,
                                  etaSeconds: d.etaSeconds ?? 55,
                                  logs: ['Job Super Empresa lanzado...']
                                })
                              } else {
                                setScDeployLog(`Error: ${d.error || `HTTP ${res.status}`}`)
                              }
                            } catch (err) {
                              setScDeployLog(`Error: ${err instanceof Error ? err.message : String(err)}`)
                            }
                          }}
                          className="ml-auto bg-emerald-500 font-semibold text-black hover:bg-emerald-400"
                        >
                          {scJobId ? <Loader2 className="mr-1.5 size-3.5 animate-spin" /> : <Rocket className="mr-1.5 size-3.5" />}
                          Crear Super Empresa con IA + Rust
                        </Button>
                      </div>

                      {/* Barra de Progreso + Temporizador ETA */}
                      {scJob ? (
                        <div className="mt-2 rounded-lg border border-sky-500/30 bg-[#0f131c] p-2.5">
                          <div className="mb-1 flex flex-wrap items-center justify-between gap-2 text-[11px]">
                            <span className="font-semibold text-sky-200">{scJob.phase ?? 'Procesando...'}</span>
                            <span className="inline-flex items-center gap-1 font-mono text-emerald-300">
                              <Clock className="size-3" />
                              {scJob.progress ?? 0}% · {detectedUiLang === 'en' ? 'Elapsed' : 'Transcurrido'}: {scJob.elapsedSeconds ?? 0}s · ETA: {scJob.etaSeconds ?? 0}s
                            </span>
                          </div>
                          <div className="mb-2 h-2.5 w-full overflow-hidden rounded-full bg-white/10">
                            <div
                              className="h-full rounded-full bg-gradient-to-r from-sky-400 via-emerald-400 to-teal-300 transition-all duration-500"
                              style={{ width: `${Math.min(100, Math.max(3, scJob.progress ?? 5))}%` }}
                            />
                          </div>
                          {(scJob.logs ?? []).length > 0 ? (
                            <pre className="max-h-32 overflow-auto whitespace-pre-wrap rounded bg-black/40 p-2 text-[10px] text-slate-300">
                              {(scJob.logs ?? []).join('\n')}
                            </pre>
                          ) : null}

                          {scJob.status === 'completed' && scJob.result ? (
                            <div className="mt-2 flex flex-wrap items-center justify-between gap-2 rounded border border-emerald-500/40 bg-emerald-500/10 p-2">
                              <div className="flex flex-wrap items-center gap-1.5 text-[11px] text-emerald-200">
                                <CheckCircle2 className="size-3.5 shrink-0 text-emerald-400" />
                                <strong>{scJob.result.groupName}</strong>
                                <span>
                                  {detectedUiLang === 'en' ? 'ready:' : 'lista:'} {scJob.result.botCount} bots ·{' '}
                                  {(scJob.result.deployedBots?.length ?? 0) > 0
                                    ? `${scJob.result.deployedBots?.length} ${detectedUiLang === 'en' ? 'auto-deployed on disk' : 'auto-desplegados en disco'} · `
                                    : ''}
                                  {scJob.result.skills?.length ?? 0} skills ·{' '}
                                  {scJob.result.cleanup?.removed_files ?? 0} {detectedUiLang === 'en' ? 'temp files cleaned.' : 'temporales borrados.'}
                                </span>
                              </div>
                              <div className="flex gap-2">
                                <Button
                                  type="button"
                                  size="xs"
                                  disabled={scDeploying}
                                  onClick={async () => {
                                    const resData = scJob.result
                                    if (!resData?.bots?.length) return
                                    setScDeploying(true)
                                    const lines = [`🚀 Desplegando Super Empresa ${resData.groupName} (${resData.bots.length} bots) en Andromeda...`]
                                    setScDeployLog(lines.join('\n'))
                                    try {
                                      const createdBots: Array<{ id: string; folder: string; name: string }> = []
                                      for (const spec of resData.bots) {
                                        const existing = existingBots.find(
                                          (b) =>
                                            b.name.toLowerCase() === spec.displayName.toLowerCase() ||
                                            b.folder.toLowerCase() === spec.slug.toLowerCase()
                                        )
                                        const bot =
                                          existing ??
                                          (await createBot(LOCAL_EXECUTION_HOST_ID, {
                                            name: spec.displayName,
                                            agent: bcAgent
                                          }))
                                        await bridgeFetch(`/bots/write-files`, {
                                          method: 'POST',
                                          headers: { 'Content-Type': 'application/json' },
                                          body: JSON.stringify({
                                            folder: bot.folder,
                                            name: spec.name,
                                            nickname: spec.nickname,
                                            prompt: spec.prompt,
                                            skills: spec.skills,
                                            avatar: spec.avatar,
                                            agent: bcAgent
                                          })
                                        })
                                        createdBots.push({ id: bot.id, folder: bot.folder, name: bot.name })
                                        lines.push(`✅ ${bot.name} (${spec.skills.length} skills)`)
                                        setScDeployLog(lines.join('\n'))
                                      }
                                      if (resData.groupName && createdBots.length >= 2) {
                                        await callBotGroupRpc(
                                          { hostId: LOCAL_EXECUTION_HOST_ID },
                                          'bots.groups.create',
                                          {
                                            name: resData.groupName,
                                            botIds: createdBots.map((b) => b.id)
                                          }
                                        )
                                        await refreshBotGroups()
                                        await bridgeFetch(`/bots/save-group-manifest`, {
                                          method: 'POST',
                                          headers: { 'Content-Type': 'application/json' },
                                          body: JSON.stringify({
                                            groupName: resData.groupName,
                                            members: createdBots
                                          })
                                        })
                                        lines.push(`\n🏢 Grupo desplegado en Andromeda: ${resData.groupName} (${createdBots.length} bots).`)
                                        setScDeployLog(lines.join('\n'))
                                      }
                                    } finally {
                                      setScDeploying(false)
                                    }
                                  }}
                                  className="bg-emerald-500 font-semibold text-black hover:bg-emerald-400"
                                >
                                  {scDeploying ? <Loader2 className="mr-1 size-3 animate-spin" /> : <Sparkles className="mr-1 size-3" />}
                                  {detectedUiLang === 'en' ? 'Sync to Bots & Groups (1 Click)' : 'Desplegar en Bots y Grupos (1 Clic)'}
                                </Button>
                                <Button
                                  type="button"
                                  size="xs"
                                  variant="outline"
                                  onClick={() => {
                                    setSaGoal(scGoal)
                                    setSaCompany(scJob.result?.groupName ?? scCompany)
                                    void onTabSelect('setup-auto')
                                  }}
                                >
                                  <Settings2 className="mr-1 size-3" />
                                  {detectedUiLang === 'en' ? 'Send to Setup Auto' : 'Pasar a Setup Auto'}
                                </Button>
                              </div>
                            </div>
                          ) : null}
                        </div>
                      ) : null}
                      {scDeployLog ? (
                        <pre className="mt-2 max-h-36 overflow-auto whitespace-pre-wrap rounded border border-emerald-500/25 bg-[#0f131c] p-2 text-[10px] text-emerald-200">
                          {scDeployLog}
                        </pre>
                      ) : null}
                    </div>

                    {/* Super Empresas Recientes (Live + Guardadas en disco) */}
                    {scRecentJobs.length > 0 ? (
                      <div className="rounded-lg border border-white/10 bg-[#090d16] p-3">
                        <div className="mb-2 flex items-center justify-between">
                          <span className="inline-flex items-center gap-1.5 font-semibold text-white">
                            <Rocket className="size-3.5 text-cyan-300" />
                            {detectedUiLang === 'en' ? 'Recent Super Companies' : 'Super Empresas Recientes'}
                          </span>
                          <span className="text-[10px] text-slate-400">{scRecentJobs.length}</span>
                        </div>
                        <div className="flex flex-wrap gap-1.5">
                          {scRecentJobs.slice(0, 8).map((rj) => {
                            const label = rj.result?.groupName || rj.companyName || rj.jobId || 'Studio'
                            const isRunning = rj.status === 'running'
                            const isSelected = scJob?.result?.groupName === label && !isRunning
                            return (
                              <button
                                key={rj.jobId || label}
                                type="button"
                                onClick={() => {
                                  if (rj.jobId && isRunning) {
                                    void attachSuperCompanyJob({ jobId: rj.jobId, companyName: label, goal: rj.goal })
                                  } else {
                                    setScJob(rj)
                                    setScJobId(null)
                                    if (rj.goal) setScGoal(rj.goal)
                                    setScCompany(label)
                                  }
                                }}
                                className={`inline-flex items-center gap-1.5 rounded-md border px-2 py-1 text-[10.5px] font-medium transition ${
                                  isRunning
                                    ? 'border-sky-400/60 bg-sky-500/20 text-sky-200'
                                    : isSelected
                                      ? 'border-emerald-400/60 bg-emerald-500/20 text-emerald-200'
                                      : 'border-white/10 bg-[#0f131c] text-slate-300 hover:border-white/25 hover:text-white'
                                }`}
                              >
                                {isRunning ? <Loader2 className="size-3 animate-spin" /> : <CheckCircle2 className="size-3 text-emerald-400" />}
                                <span>{label}</span>
                                <span className="text-[9.5px] opacity-75">
                                  {isRunning ? `${rj.progress ?? 0}%` : `${rj.result?.botCount ?? 0} bots`}
                                </span>
                              </button>
                            )
                          })}
                        </div>
                      </div>
                    ) : null}

                    {/* Auto-Mejora Periódica */}
                    <div className="rounded-lg border border-white/10 bg-[#090d16] p-3">
                      <div className="mb-1.5 flex flex-wrap items-center justify-between gap-2">
                        <span className="inline-flex items-center gap-1.5 font-semibold text-white">
                          <RefreshCw className={`size-3.5 text-emerald-400 ${scRefreshJob?.status === 'running' ? 'animate-spin' : ''}`} />
                          {detectedUiLang === 'en'
                            ? 'Scheduled Skills Auto-Refresh (Super Companies)'
                            : 'Auto-Mejora Periódica de Skills (Super Empresas)'}
                        </span>
                        <div className="flex items-center gap-2">
                          <button
                            type="button"
                            onClick={() => window.dispatchEvent(new Event('andromeda:open-activity-monitor'))}
                            className="rounded border border-cyan-400/35 bg-cyan-500/10 px-2 py-0.5 text-[10px] font-semibold text-cyan-200 hover:bg-cyan-500/20"
                          >
                            {detectedUiLang === 'en' ? 'Open Mission Control' : 'Abrir Centro de Control'}
                          </button>
                          <span className="text-[10px] text-slate-400">
                            {scSchedules.length}{' '}
                            {detectedUiLang === 'en' ? 'scheduled company(ies)' : 'empresa(s) programada(s)'}
                          </span>
                        </div>
                      </div>
                      {scRefreshJob ? (
                        <div
                          className={`mb-2 rounded-lg border p-2.5 text-[10.5px] ${
                            scRefreshJob.status === 'running'
                              ? 'border-emerald-400/50 bg-emerald-950/35 text-emerald-100'
                              : scRefreshJob.status === 'error'
                                ? 'border-rose-500/45 bg-rose-950/35 text-rose-100'
                                : 'border-cyan-500/40 bg-cyan-950/35 text-cyan-100'
                          }`}
                        >
                          <div className="mb-1 flex flex-wrap items-center justify-between gap-2">
                            <span className="font-semibold">
                              {scRefreshJob.status === 'running'
                                ? detectedUiLang === 'en'
                                  ? `Live Refresh · ${scRefreshJob.groupName}`
                                  : `Actualizando en vivo · ${scRefreshJob.groupName}`
                                : scRefreshJob.groupName}
                              {scRefreshJob.totalPillars
                                ? ` (${scRefreshJob.currentPillar ?? 0}/${scRefreshJob.totalPillars})`
                                : ''}
                            </span>
                            <span className="font-mono text-[10px]">
                              {scRefreshJob.progress ?? 0}% · {scRefreshJob.elapsedSeconds ?? 0}s
                              {(scRefreshJob.etaSeconds ?? 0) > 0 && scRefreshJob.status === 'running'
                                ? ` · ETA ~${scRefreshJob.etaSeconds}s`
                                : ''}
                            </span>
                          </div>
                          <div className="mb-1.5 text-[10.5px] opacity-90">{scRefreshJob.phase}</div>
                          <div className="mb-1.5 h-1.5 w-full overflow-hidden rounded-full bg-black/50">
                            <div
                              className={`h-full rounded-full transition-all duration-300 ${
                                scRefreshJob.status === 'error'
                                  ? 'bg-rose-400'
                                  : 'bg-gradient-to-r from-cyan-400 to-emerald-400'
                              }`}
                              style={{ width: `${Math.max(3, Math.min(100, scRefreshJob.progress ?? 5))}%` }}
                            />
                          </div>
                          {(scRefreshJob.refreshedSkills ?? []).length > 0 ? (
                            <div className="mb-1.5 flex flex-wrap gap-1">
                              {(scRefreshJob.refreshedSkills ?? []).map((sk, idx) => (
                                <span
                                  key={`${sk.skillSlug}-${idx}`}
                                  className="rounded border border-emerald-400/35 bg-emerald-500/15 px-1.5 py-0.5 font-mono text-[9.5px] text-emerald-200"
                                >
                                  {sk.skillSlug} ({sk.sources ?? 0})
                                </span>
                              ))}
                            </div>
                          ) : null}
                          {(scRefreshJob.logs ?? []).length > 0 ? (
                            <div className="max-h-20 space-y-0.5 overflow-y-auto rounded bg-black/45 p-1.5 font-mono text-[9.5px] text-slate-300">
                              {(scRefreshJob.logs ?? []).slice(-3).map((ln, idx) => (
                                <div key={idx}>{ln}</div>
                              ))}
                            </div>
                          ) : null}
                        </div>
                      ) : scScheduleMsg ? (
                        <div className="mb-2 rounded border border-cyan-500/30 bg-cyan-950/40 px-2.5 py-1 text-[10.5px] text-cyan-200">
                          {scScheduleMsg}
                        </div>
                      ) : null}
                      {scSchedules.length === 0 ? (
                        <p className="text-[11px] text-slate-400">
                          {detectedUiLang === 'en'
                            ? 'When you create a Super Company with auto-refresh enabled, it appears here so its skills update automatically.'
                            : 'Cuando crees una Super Empresa con auto-mejora activada, aparecerá aquí para actualizar sus skills automáticamente.'}
                        </p>
                      ) : (
                        <div className="space-y-1.5">
                          {scSchedules.map((s) => (
                            <div key={s.id} className="flex flex-wrap items-center justify-between gap-2 rounded border border-white/10 bg-[#0f131c] px-2.5 py-1.5 text-[11px]">
                              <div className="min-w-0 flex-1 break-words">
                                <div>
                                  <strong className="text-emerald-300">{s.groupName}</strong> ·{' '}
                                  {detectedUiLang === 'en' ? `every ${s.intervalHours}h · cycles:` : `cada ${s.intervalHours}h · ciclos:`}{' '}
                                  {s.runsCount ?? 1}
                                  {s.lastRunAt ? (
                                    <span className="ml-1.5 text-[10px] text-slate-400">
                                      · {detectedUiLang === 'en' ? 'last:' : 'últ.:'}{' '}
                                      {new Date(s.lastRunAt).toLocaleString()}
                                    </span>
                                  ) : null}
                                </div>
                                {(s.lastRefreshedSkills ?? []).length > 0 ? (
                                  <div className="mt-1 flex flex-wrap gap-1">
                                    {(s.lastRefreshedSkills ?? []).map((sk, idx) => (
                                      <span
                                        key={`${s.id}-${sk.skillSlug}-${idx}`}
                                        className="rounded bg-white/5 px-1.5 py-0.5 font-mono text-[9.5px] text-cyan-200 ring-1 ring-white/10"
                                      >
                                        {sk.skillSlug}
                                      </span>
                                    ))}
                                  </div>
                                ) : null}
                              </div>
                              <div className="flex shrink-0 items-center gap-1.5">
                                <Button
                                  type="button"
                                  size="xs"
                                  variant="outline"
                                  className="border-white/20 bg-slate-800 text-slate-100 hover:bg-slate-700 hover:text-white"
                                  disabled={scRefreshingId === s.id || scDeletingId === s.id}
                                  onClick={async () => {
                                    setScRefreshingId(s.id)
                                    setScScheduleMsg(
                                      detectedUiLang === 'en'
                                        ? `Starting live refresh for ${s.groupName}...`
                                        : `Iniciando actualización en vivo de ${s.groupName}...`
                                    )
                                    try {
                                      const r = await bridgeFetch(`/super-company/refresh-start`, {
                                        method: 'POST',
                                        headers: { 'Content-Type': 'application/json' },
                                        body: JSON.stringify({ scheduleId: s.id })
                                      })
                                      const d = (await r.json()) as {
                                        ok?: boolean
                                        error?: string
                                        jobId?: string
                                        job?: NonNullable<typeof scRefreshJob>
                                      }
                                      if (d.ok && d.jobId) {
                                        setScRefreshJobId(d.jobId)
                                        setScRefreshJob(d.job ?? { jobId: d.jobId, scheduleId: s.id, groupName: s.groupName, status: 'running', progress: 5, phase: 'Iniciando...' })
                                        window.dispatchEvent(new Event('andromeda:activity-refresh'))
                                      } else {
                                        setScRefreshingId(null)
                                        setScScheduleMsg(d.error || (detectedUiLang === 'en' ? 'Refresh failed.' : 'Error al iniciar refresco.'))
                                      }
                                    } catch (err) {
                                      setScRefreshingId(null)
                                      setScScheduleMsg(String(err))
                                    }
                                  }}
                                >
                                  <RefreshCw className={`mr-1 size-3 ${scRefreshingId === s.id ? 'animate-spin' : ''}`} />
                                  {scRefreshingId === s.id
                                    ? detectedUiLang === 'en'
                                      ? `Refreshing ${scRefreshJob?.progress ?? 0}%`
                                      : `Actualizando ${scRefreshJob?.progress ?? 0}%`
                                    : detectedUiLang === 'en'
                                      ? 'Refresh Skills Now'
                                      : 'Refrescar Skills Ahora'}
                                </Button>
                                <Button
                                  type="button"
                                  size="xs"
                                  variant="destructive"
                                  disabled={scDeletingId === s.id || scRefreshingId === s.id}
                                  title={detectedUiLang === 'en' ? 'Delete schedule' : 'Eliminar programación'}
                                  aria-label={detectedUiLang === 'en' ? `Delete ${s.groupName}` : `Eliminar ${s.groupName}`}
                                  className="border-rose-500/60 bg-rose-600 text-white hover:bg-rose-500 hover:text-white"
                                  onClick={async () => {
                                    setScDeletingId(s.id)
                                    try {
                                      const r = await bridgeFetch(`/super-company/schedules/delete`, {
                                        method: 'POST',
                                        headers: { 'Content-Type': 'application/json' },
                                        body: JSON.stringify({ scheduleId: s.id })
                                      })
                                      const d = (await r.json()) as { ok?: boolean; error?: string }
                                      if (d.ok) {
                                        setScSchedules((prev) => prev.filter((item) => item.id !== s.id))
                                        setScScheduleMsg(
                                          detectedUiLang === 'en'
                                            ? `Deleted schedule "${s.groupName}".`
                                            : `Programación "${s.groupName}" eliminada.`
                                        )
                                      } else {
                                        setScScheduleMsg(d.error || (detectedUiLang === 'en' ? 'Could not delete.' : 'No se pudo eliminar.'))
                                      }
                                    } catch (err) {
                                      setScScheduleMsg(String(err))
                                    } finally {
                                      setScDeletingId(null)
                                    }
                                  }}
                                >
                                  {scDeletingId === s.id ? (
                                    <Loader2 className="mr-1 size-3 animate-spin" />
                                  ) : (
                                    <Trash2 className="mr-1 size-3" />
                                  )}
                                  {detectedUiLang === 'en' ? 'Delete' : 'Eliminar'}
                                </Button>
                              </div>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  </>
                ) : null}

                {/* TAB 16: AUTOMATIZACIÓN SETUP (NAVEGADOR GUIADO + HITL CON AUTO-DETECCIÓN) */}
                {tab === 'setup-auto' ? (
                  <>
                    <div className="rounded-lg border border-sky-500/30 bg-[#090d16] p-3">
                      <div className="mb-1 flex items-center justify-between">
                        <span className="flex items-center gap-1.5 font-semibold text-white">
                          <Settings2 className="size-4 text-sky-400" />
                          ⚙️ Automatización Setup (Cuentas, APIs, Redes y Hosting · HITL Automático)
                        </span>
                        <span className="text-[10px] text-sky-300">
                          Pausa solo en 2FA / teléfono / clave y reanuda solo
                        </span>
                      </div>
                      <p className="mb-2 text-[11px] text-slate-400">
                        Genera el plan de cuentas, APIs, CRM, redes o hosting <strong>100% adaptado a tu proyecto</strong> (o agrega cualquier URL personalizada). Andromeda abre el navegador persistente, avanza solo y <strong>se detiene únicamente cuando necesitas poner tu teléfono, clave, SMS o CAPTCHA</strong>; al completarlo, detecta el cambio y sigue automáticamente.
                      </p>
                      <div className="mb-2 grid grid-cols-1 gap-2 sm:grid-cols-3">
                        <input
                          value={saGoal}
                          onChange={(e) => setSaGoal(e.target.value)}
                          placeholder="Describe tu proyecto o empresa (ej. Clínica, Agencia B2B, SaaS, Canal YouTube...)"
                          className="rounded border border-white/15 bg-[#0f131c] px-2.5 py-1.5 text-xs text-white sm:col-span-2"
                        />
                        <input
                          value={saCompany}
                          onChange={(e) => setSaCompany(e.target.value)}
                          placeholder="Nombre empresa (opcional)"
                          className="rounded border border-white/15 bg-[#0f131c] px-2.5 py-1.5 text-xs text-white"
                        />
                      </div>
                      <div className="mb-2 flex flex-wrap gap-2">
                        <input
                          value={saCustomName}
                          onChange={(e) => setSaCustomName(e.target.value)}
                          placeholder="Agregar plataforma propia (ej. HubSpot, Supabase...)"
                          className="min-w-[160px] flex-1 rounded border border-white/15 bg-[#0f131c] px-2 py-1 text-xs text-white"
                        />
                        <input
                          value={saCustomUrl}
                          onChange={(e) => setSaCustomUrl(e.target.value)}
                          placeholder="https://url-de-registro-o-panel.com"
                          className="min-w-[180px] flex-1 rounded border border-white/15 bg-[#0f131c] px-2 py-1 text-xs text-white"
                        />
                        <Button
                          type="button"
                          size="xs"
                          variant="outline"
                          disabled={!saCustomName.trim() || !saCustomUrl.trim()}
                          onClick={() => {
                            setSaSteps((prev) => [
                              ...prev,
                              {
                                id: `custom-${Date.now()}`,
                                platform: saCustomName.trim(),
                                category: 'Personalizado',
                                url: saCustomUrl.trim(),
                                action: `Configurar cuenta o API en ${saCustomName.trim()}`,
                                requiresHuman: true,
                                status: 'pending'
                              }
                            ])
                            setSaCustomName('')
                            setSaCustomUrl('')
                          }}
                        >
                          + Añadir URL
                        </Button>
                      </div>
                      {saCatalog.length > 0 ? (
                        <div className="mb-2 flex flex-wrap gap-1.5">
                          {saCatalog.map((p) => {
                            const active = saSelectedPlats.includes(p.id)
                            return (
                              <button
                                key={p.id}
                                type="button"
                                onClick={() =>
                                  setSaSelectedPlats((prev) =>
                                    prev.includes(p.id) ? prev.filter((x) => x !== p.id) : [...prev, p.id]
                                  )
                                }
                                className={`rounded px-2 py-0.5 text-[10px] transition ${
                                  active
                                    ? 'bg-sky-500/25 text-sky-200 ring-1 ring-sky-400'
                                    : 'bg-white/5 text-slate-300 hover:bg-white/10'
                                }`}
                              >
                                {active ? '✓ ' : '+ '}
                                {p.name}
                              </button>
                            )
                          })}
                        </div>
                      ) : null}
                      <div className="flex flex-wrap gap-2">
                        <Button
                          type="button"
                          size="sm"
                          disabled={saPlanning || (!saGoal.trim() && saSelectedPlats.length === 0)}
                          onClick={async () => {
                            setSaPlanning(true)
                            try {
                              const res = await bridgeFetch(`/setup/plan`, {
                                method: 'POST',
                                headers: { 'Content-Type': 'application/json' },
                                body: JSON.stringify({
                                  goal: saGoal,
                                  companyName: saCompany,
                                  selectedPlatforms: saSelectedPlats.length ? saSelectedPlats : undefined
                                })
                              })
                              const d = (await res.json().catch(() => ({}))) as { ok?: boolean; steps?: typeof saSteps; error?: string }
                              if (res.ok && d.ok && d.steps) setSaSteps(d.steps)
                              else setSaSession({ status: 'failed', currentStep: 0, logs: [`Error: ${d.error || `HTTP ${res.status}`}`] })
                            } catch (err) {
                              setSaSession({ status: 'failed', currentStep: 0, logs: [`Error: ${err instanceof Error ? err.message : String(err)}`] })
                            } finally {
                              setSaPlanning(false)
                            }
                          }}
                          className="bg-sky-400 font-semibold text-black hover:bg-sky-300"
                        >
                          {saPlanning ? <Loader2 className="mr-1.5 size-3.5 animate-spin" /> : null}
                          📋 Generar Plan de Setup
                        </Button>

                        {saSteps.length > 0 ? (
                          <Button
                            type="button"
                            size="sm"
                            disabled={Boolean(saSessionId)}
                            onClick={async () => {
                              try {
                                const res = await bridgeFetch(`/setup/start`, {
                                  method: 'POST',
                                  headers: { 'Content-Type': 'application/json' },
                                  body: JSON.stringify({ steps: saSteps, headless: false })
                                })
                                const d = (await res.json().catch(() => ({}))) as { ok?: boolean; sessionId?: string; error?: string }
                                if (res.ok && d.ok && d.sessionId) setSaSessionId(d.sessionId)
                                else setSaSession({ status: 'failed', currentStep: 0, logs: [`Error: ${d.error || `HTTP ${res.status}`}`] })
                              } catch (err) {
                                setSaSession({ status: 'failed', currentStep: 0, logs: [`Error: ${err instanceof Error ? err.message : String(err)}`] })
                              }
                            }}
                            className="bg-emerald-500 font-semibold text-black hover:bg-emerald-400"
                          >
                            {saSessionId ? <Loader2 className="mr-1.5 size-3.5 animate-spin" /> : <Play className="mr-1.5 size-3.5" />}
                            Iniciar Setup Automático en Navegador
                          </Button>
                        ) : null}
                      </div>
                    </div>

                    {/* Alerta HITL en vivo */}
                    {saSession?.status === 'waiting_human' && saSession.humanGate ? (
                      <div className="rounded-lg border border-amber-400/60 bg-amber-500/15 p-3 text-amber-100">
                        <div className="mb-1 flex items-center justify-between">
                          <span className="font-bold">
                            ⏸️ PAUSA HITL ({saSession.humanGate.platform}): {saSession.humanGate.reason}
                          </span>
                        </div>
                        <p className="mb-2 text-[11px]">{saSession.humanGate.instruction}</p>
                        <div className="flex flex-wrap gap-2">
                          <Button
                            type="button"
                            size="xs"
                            onClick={async () => {
                              if (!saSessionId) return
                              await bridgeFetch(`/setup/resume`, {
                                method: 'POST',
                                headers: { 'Content-Type': 'application/json' },
                                body: JSON.stringify({ sessionId: saSessionId, skip: false })
                              })
                            }}
                            className="bg-emerald-500 font-semibold text-black hover:bg-emerald-400"
                          >
                            ✅ Ya lo completé, continuar
                          </Button>
                          <Button
                            type="button"
                            size="xs"
                            variant="outline"
                            onClick={async () => {
                              if (!saSessionId) return
                              await bridgeFetch(`/setup/resume`, {
                                method: 'POST',
                                headers: { 'Content-Type': 'application/json' },
                                body: JSON.stringify({ sessionId: saSessionId, skip: true })
                              })
                            }}
                          >
                            ⏭️ Saltar este paso
                          </Button>
                          <Button
                            type="button"
                            size="xs"
                            variant="outline"
                            onClick={async () => {
                              if (!saSessionId) return
                              await bridgeFetch(`/setup/stop`, {
                                method: 'POST',
                                headers: { 'Content-Type': 'application/json' },
                                body: JSON.stringify({ sessionId: saSessionId })
                              })
                            }}
                          >
                            ⏹️ Detener
                          </Button>
                        </div>
                      </div>
                    ) : null}

                    {/* Lista de Pasos de Setup */}
                    {saSteps.length > 0 ? (
                      <div className="space-y-1.5 rounded-lg border border-white/10 bg-[#090d16] p-3">
                        <div className="text-[11px] font-semibold text-slate-300">
                          Checklist de Setup ({saSteps.filter((s) => s.status === 'done').length}/{saSteps.length} completados)
                        </div>
                        {saSteps.map((st, idx) => (
                          <div
                            key={st.id}
                            className={`flex items-center justify-between gap-2 rounded border px-2.5 py-1.5 text-[11px] ${
                              st.status === 'done'
                                ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-200'
                                : st.status === 'running'
                                  ? 'border-sky-400/50 bg-sky-500/15 text-sky-100'
                                  : 'border-white/10 bg-[#0f131c] text-slate-300'
                            }`}
                          >
                            <div>
                              <strong>
                                {idx + 1}. {st.platform}
                              </strong>{' '}
                              <span className="text-[10px] text-slate-400">({st.category})</span>
                              <div className="text-[10px] text-slate-400">{st.action}</div>
                            </div>
                            <span className="rounded bg-black/40 px-2 py-0.5 text-[10px] uppercase">{st.status}</span>
                          </div>
                        ))}
                      </div>
                    ) : null}

                    {(saSession?.logs ?? []).length > 0 ? (
                      <pre className="max-h-36 overflow-auto whitespace-pre-wrap rounded-lg border border-white/10 bg-[#090d16] p-2.5 text-[10px] text-slate-300">
                        {(saSession?.logs ?? []).join('\n')}
                      </pre>
                    ) : null}
                  </>
                ) : null}

                {/* TAB 17: ENTERPRISE (VAULT AES-256, FINANZAS ROI & P&L, KNOWLEDGE GRAPH, AUDIT TRAIL, MI LICENCIA) */}
                {tab === 'enterprise' ? (
                  <>
                    <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-violet-500/30 bg-[#090d16] px-3 py-2">
                      <div className="flex flex-wrap gap-1.5 text-[11px]">
                        {[
                          { id: 'vault' as const, label: '🔐 Vault AES-256' },
                          { id: 'finance' as const, label: '📊 Finanzas ROI & P&L' },
                          { id: 'kg' as const, label: '🕸️ Knowledge Graph' },
                          { id: 'audit' as const, label: '🎥 Audit Trail' },
                          { id: 'license' as const, label: '🔑 Mi Plan / Licencia' }
                        ].map((s) => (
                          <button
                            key={s.id}
                            type="button"
                            onClick={() => setEntSub(s.id)}
                            className={`rounded px-2.5 py-1 font-medium transition ${
                              entSub === s.id
                                ? 'bg-violet-500/25 text-violet-200 ring-1 ring-violet-400/50'
                                : 'text-slate-400 hover:bg-white/5 hover:text-slate-200'
                            }`}
                          >
                            {s.label}
                          </button>
                        ))}
                      </div>
                      <input
                        value={entWs}
                        onChange={(e) => setEntWs(e.target.value)}
                        placeholder="Filtrar / asignar empresa (vacío = todas)"
                        className="w-56 rounded border border-white/15 bg-[#0f131c] px-2 py-1 text-[11px] text-white"
                      />
                    </div>
                    {entMsg ? <div className="text-[11px] text-emerald-300">{entMsg}</div> : null}
                    <AndromedaCloudMobileCard />

                    {entSub === 'vault' ? (
                      <div className="space-y-2 rounded-lg border border-white/10 bg-[#090d16] p-3">
                        <div className="font-semibold text-white">🔐 Andromeda Vault — Bóveda Cifrada Local (AES-256-GCM)</div>
                        <p className="text-[11px] text-slate-400">
                          Guarda cualquier API key o credencial de tus proyectos cifrada localmente. Nunca se expone en texto plano en prompts.
                        </p>
                        <div className="grid grid-cols-1 gap-2 sm:grid-cols-4">
                          <input value={vService} onChange={(e) => setVService(e.target.value)} placeholder="Servicio (ej. Stripe, HubSpot, AWS)" className="rounded border border-white/15 bg-[#0f131c] px-2 py-1.5 text-xs text-white" />
                          <input value={vKeyName} onChange={(e) => setVKeyName(e.target.value)} placeholder="Nombre clave (ej. API_KEY)" className="rounded border border-white/15 bg-[#0f131c] px-2 py-1.5 text-xs text-white" />
                          <input type="password" value={vValue} onChange={(e) => setVValue(e.target.value)} placeholder="Valor secreto..." className="rounded border border-white/15 bg-[#0f131c] px-2 py-1.5 text-xs text-white" />
                          <Button
                            type="button"
                            size="sm"
                            disabled={!vService.trim() || !vValue.trim()}
                            onClick={async () => {
                              try {
                                const resp = await bridgeFetch(`/vault/set`, {
                                  method: 'POST',
                                  headers: { 'Content-Type': 'application/json' },
                                  body: JSON.stringify({ workspace: entWs || 'default', service: vService, keyName: vKeyName, value: vValue })
                                })
                                const r = (await resp.json().catch(() => ({}))) as { ok?: boolean; algo?: string; masked?: string; error?: string }
                                if (resp.ok && r.ok) {
                                  setEntMsg(`Secreto cifrado con ${r.algo}: ${r.masked}`)
                                  setVValue('')
                                  const vl = (await (await bridgeFetch(`/vault/list${entWs ? `?workspace=${encodeURIComponent(entWs)}` : ""}`)).json()) as { secrets?: typeof vSecrets }
                                  setVSecrets(vl.secrets ?? [])
                                } else {
                                  setEntMsg(`Error: ${r.error || `HTTP ${resp.status}`}`)
                                }
                              } catch (err) {
                                setEntMsg(`Error: ${err instanceof Error ? err.message : String(err)}`)
                              }
                            }}
                            className="bg-emerald-500 font-semibold text-black hover:bg-emerald-400"
                          >
                            Guardar Cifrado
                          </Button>
                        </div>
                        <div className="max-h-48 space-y-1 overflow-auto">
                          {vSecrets.map((s) => (
                            <div key={s.id} className="flex items-center justify-between rounded border border-white/10 bg-[#0f131c] px-2.5 py-1.5 text-[11px]">
                              <span>
                                <strong className="text-sky-300">[{s.workspace}]</strong> {s.service} / <code>{s.keyName}</code> ={' '}
                                <span className="font-mono text-emerald-300">{s.masked}</span>{' '}
                                <span className="text-[10px] text-slate-500">({s.algo})</span>
                              </span>
                              <button
                                type="button"
                                onClick={async () => {
                                  await bridgeFetch(`/vault/delete`, {
                                    method: 'POST',
                                    headers: { 'Content-Type': 'application/json' },
                                    body: JSON.stringify({ id: s.id })
                                  })
                                  const vl = (await (await bridgeFetch(`/vault/list${entWs ? `?workspace=${encodeURIComponent(entWs)}` : ""}`)).json()) as { secrets?: typeof vSecrets }
                                  setVSecrets(vl.secrets ?? [])
                                }}
                                className="text-red-400 hover:text-red-300"
                              >
                                <Trash2 className="size-3.5" />
                              </button>
                            </div>
                          ))}
                        </div>
                      </div>
                    ) : null}

                    {entSub === 'finance' ? (
                      <div className="space-y-2 rounded-lg border border-white/10 bg-[#090d16] p-3">
                        <div className="flex items-center justify-between">
                          <div className="font-semibold text-white">📊 Mission Control Financiero — ROI & Utilidad Neta Real</div>
                          <span
                            className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                              tokenSaver?.installed ? 'bg-emerald-500/20 text-emerald-300' : 'bg-amber-500/20 text-amber-300'
                            }`}
                          >
                            ⚡ Token Saver ({tokenSaver?.installed ? tokenSaver.version || 'lean-ctx ON' : 'pendiente'})
                          </span>
                        </div>
                        {tokenSaver?.statusText ? (
                          <pre className="max-h-24 overflow-auto whitespace-pre-wrap rounded border border-emerald-500/20 bg-[#0f131c] p-2 text-[10px] text-emerald-200">
                            {tokenSaver.statusText}
                          </pre>
                        ) : null}
                        <div className="grid grid-cols-2 gap-2 sm:grid-cols-5">
                          <div className="rounded border border-white/10 bg-[#0f131c] p-2">
                            <div className="text-[10px] text-slate-400">Ingresos</div>
                            <div className="text-sm font-bold text-emerald-300">${fSummary?.revenueUsd ?? 0}</div>
                          </div>
                          <div className="rounded border border-white/10 bg-[#0f131c] p-2">
                            <div className="text-[10px] text-slate-400">Costos Totales</div>
                            <div className="text-sm font-bold text-amber-300">${fSummary?.totalCostsUsd ?? 0}</div>
                          </div>
                          <div className="rounded border border-white/10 bg-[#0f131c] p-2">
                            <div className="text-[10px] text-slate-400">Utilidad Neta</div>
                            <div className="text-sm font-bold text-sky-300">${fSummary?.netProfitUsd ?? 0}</div>
                          </div>
                          <div className="rounded border border-white/10 bg-[#0f131c] p-2">
                            <div className="text-[10px] text-slate-400">Margen Neto</div>
                            <div className="text-sm font-bold text-white">{fSummary?.marginPct ?? 0}%</div>
                          </div>
                          <div className="rounded border border-white/10 bg-[#0f131c] p-2">
                            <div className="text-[10px] text-slate-400">ROI</div>
                            <div className="text-sm font-bold text-emerald-400">{fSummary?.roiPct ?? 0}%</div>
                          </div>
                        </div>
                        <div className="grid grid-cols-1 gap-2 sm:grid-cols-4">
                          <select value={fCat} onChange={(e) => setFCat(e.target.value)} className="rounded border border-white/15 bg-[#0f131c] px-2 py-1.5 text-xs text-white">
                            <option value="revenue">Ingreso (+)</option>
                            <option value="marketing">Marketing / Ads (-)</option>
                            <option value="ops">Operación / Infra (-)</option>
                            <option value="llm_tokens">Tokens LLM (-)</option>
                            <option value="refund">Reembolso (-)</option>
                          </select>
                          <input type="number" value={fAmt} onChange={(e) => setFAmt(e.target.value)} placeholder="Monto USD" className="rounded border border-white/15 bg-[#0f131c] px-2 py-1.5 text-xs text-white" />
                          <input value={fNote} onChange={(e) => setFNote(e.target.value)} placeholder="Concepto..." className="rounded border border-white/15 bg-[#0f131c] px-2 py-1.5 text-xs text-white" />
                          <Button
                            type="button"
                            size="sm"
                            disabled={!fAmt.trim()}
                            onClick={async () => {
                              try {
                                const resp = await bridgeFetch(`/finance/entry`, {
                                  method: 'POST',
                                  headers: { 'Content-Type': 'application/json' },
                                  body: JSON.stringify({ workspace: entWs || 'default', category: fCat, amountUsd: Number(fAmt), note: fNote })
                                })
                                const fd = (await resp.json().catch(() => ({}))) as { ok?: boolean; error?: string }
                                if (!resp.ok || fd.ok === false) {
                                  setEntMsg(`Error: ${fd.error || `HTTP ${resp.status}`}`)
                                  return
                                }
                                setFAmt('')
                                setFNote('')
                                const fn = (await (await bridgeFetch(`/finance/summary${entWs ? `?workspace=${encodeURIComponent(entWs)}` : ""}`)).json()) as typeof fSummary
                                setFSummary(fn)
                                setEntMsg('Movimiento financiero registrado.')
                              } catch (err) {
                                setEntMsg(`Error: ${err instanceof Error ? err.message : String(err)}`)
                              }
                            }}
                            className="bg-emerald-500 font-semibold text-black hover:bg-emerald-400"
                          >
                            Registrar
                          </Button>
                        </div>
                      </div>
                    ) : null}

                    {entSub === 'kg' ? (
                      <div className="space-y-2 rounded-lg border border-white/10 bg-[#090d16] p-3">
                        <div className="font-semibold text-white">🕸️ Memoria Episódica Compartida (Shared Knowledge Graph)</div>
                        <p className="text-[11px] text-slate-400">
                          Cualquier bot del grupo guarda descubrimientos, decisiones o errores para que todo el equipo aprenda y no repita fallos.
                        </p>
                        <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
                          <input value={kgBot} onChange={(e) => setKgBot(e.target.value)} placeholder="Bot autor (ej. Investigador)" className="rounded border border-white/15 bg-[#0f131c] px-2 py-1.5 text-xs text-white" />
                          <select value={kgKind} onChange={(e) => setKgKind(e.target.value)} className="rounded border border-white/15 bg-[#0f131c] px-2 py-1.5 text-xs text-white">
                            <option value="lesson">Lección aprendida</option>
                            <option value="error">Error a evitar</option>
                            <option value="decision">Decisión estratégica</option>
                            <option value="fact">Dato verificado</option>
                            <option value="sop">SOP / Proceso</option>
                          </select>
                          <input value={kgTitle} onChange={(e) => setKgTitle(e.target.value)} placeholder="Título breve..." className="rounded border border-white/15 bg-[#0f131c] px-2 py-1.5 text-xs text-white" />
                        </div>
                        <div className="flex gap-2">
                          <input value={kgContent} onChange={(e) => setKgContent(e.target.value)} placeholder="Detalle de la lección o descubrimiento..." className="flex-1 rounded border border-white/15 bg-[#0f131c] px-2.5 py-1.5 text-xs text-white" />
                          <Button
                            type="button"
                            size="sm"
                            disabled={!kgTitle.trim() || !kgContent.trim()}
                            onClick={async () => {
                              try {
                                const r = await bridgeFetch(`/kg/add`, {
                                  method: 'POST',
                                  headers: { 'Content-Type': 'application/json' },
                                  body: JSON.stringify({ workspace: entWs || 'default', authorBot: kgBot || 'user', kind: kgKind, title: kgTitle, content: kgContent })
                                })
                                const kd = (await r.json().catch(() => ({}))) as { ok?: boolean; error?: string }
                                if (!r.ok || !kd.ok) {
                                  setEntMsg(`Error: ${kd.error || `HTTP ${r.status}`}`)
                                  return
                                }
                                setKgTitle('')
                                setKgContent('')
                                const kg = (await (await bridgeFetch(`/kg/graph${entWs ? `?workspace=${encodeURIComponent(entWs)}` : ""}`)).json()) as { nodes?: typeof kgNodes }
                                setKgNodes(kg.nodes ?? [])
                                setEntMsg('Nodo guardado en Knowledge Graph.')
                              } catch (err) {
                                setEntMsg(`Error: ${err instanceof Error ? err.message : String(err)}`)
                              }
                            }}
                            className="bg-emerald-500 font-semibold text-black hover:bg-emerald-400"
                          >
                            Publicar
                          </Button>
                        </div>
                        <input
                          value={kgSearch}
                          onChange={(e) => {
                            const val = e.target.value
                            setKgSearch(val)
                            if (kgTimerRef.current) window.clearTimeout(kgTimerRef.current)
                            const seq = ++kgReqSeqRef.current
                            kgTimerRef.current = window.setTimeout(() => {
                              void bridgeFetch(`/kg/query`, {
                                method: 'POST',
                                headers: { 'Content-Type': 'application/json' },
                                body: JSON.stringify({ query: val, workspace: entWs })
                              })
                                .then((r) => r.json())
                                .then((kg: { nodes?: typeof kgNodes }) => {
                                  if (seq === kgReqSeqRef.current) setKgNodes(kg.nodes ?? [])
                                })
                                .catch(() => {})
                            }, 250)
                          }}
                          placeholder="Buscar en el grafo de conocimiento..."
                          className="w-full rounded border border-white/15 bg-[#0f131c] px-2.5 py-1 text-xs text-white"
                        />
                        <div className="max-h-40 space-y-1 overflow-auto">
                          {kgNodes.map((n) => (
                            <div key={n.id} className="rounded border border-white/10 bg-[#0f131c] p-2 text-[11px]">
                              <div className="flex items-center justify-between">
                                <strong className="text-emerald-300">[{n.kind.toUpperCase()}] {n.title}</strong>
                                <span className="text-[10px] text-slate-400">{n.workspace} · {n.authorBot}</span>
                              </div>
                              <div className="text-slate-300">{n.content}</div>
                            </div>
                          ))}
                        </div>
                      </div>
                    ) : null}

                    {entSub === 'audit' ? (
                      <div className="space-y-2 rounded-lg border border-white/10 bg-[#090d16] p-3">
                        <div className="flex items-center justify-between">
                          <span className="font-semibold text-white">🎥 Audit Trail Replay — Trazabilidad Inmutable</span>
                          <Button
                            type="button"
                            size="xs"
                            variant="outline"
                            onClick={async () => {
                              const au = (await (await bridgeFetch(`/audit/events${entWs ? `?workspace=${encodeURIComponent(entWs)}` : ""}`)).json()) as { events?: typeof auditEvents }
                              setAuditEvents(au.events ?? [])
                            }}
                          >
                            Actualizar
                          </Button>
                        </div>
                        <div className="max-h-56 space-y-1 overflow-auto">
                          {auditEvents.map((e) => (
                            <div key={e.id} className="flex items-center justify-between gap-2 rounded border border-white/10 bg-[#0f131c] px-2.5 py-1.5 text-[11px]">
                              <span>
                                <strong className="text-sky-300">[{e.action}]</strong> {e.summary}{' '}
                                <span className="text-[10px] text-slate-500">({e.workspace} · {e.actor})</span>
                              </span>
                              <span className="rounded bg-emerald-500/15 px-1.5 py-0.5 text-[10px] text-emerald-300">{e.status}</span>
                            </div>
                          ))}
                        </div>
                      </div>
                    ) : null}

                    {entSub === 'license' ? (
                      <div className="space-y-2 rounded-lg border border-amber-400/30 bg-[#090d16] p-3">
                        <div className="flex items-center justify-between">
                          <span className="font-semibold text-white">🔑 Mi Plan de ANDROMEDA OS</span>
                          <span className="rounded-full bg-emerald-500/20 px-2.5 py-0.5 text-[11px] font-bold text-emerald-300">
                            PLAN: {licStatus?.plan ?? 'COMMUNITY'}
                          </span>
                        </div>
                        <p className="text-[11px] text-slate-400">
                          Pega aquí tu clave de licencia <code>ANDR-PRO-...</code> o <code>ANDR-AGENCY-...</code> emitida desde el portal web de Andromeda.
                        </p>
                        <div className="flex gap-2">
                          <input
                            value={licKeyInput}
                            onChange={(e) => setLicKeyInput(e.target.value)}
                            placeholder="ANDR-PRO-TENANT-FIRMA"
                            className="flex-1 rounded border border-white/15 bg-[#0f131c] px-2.5 py-1.5 font-mono text-xs text-white"
                          />
                          <Button
                            type="button"
                            size="sm"
                            disabled={!licKeyInput.trim()}
                            onClick={async () => {
                              const r = (await (
                                await bridgeFetch(`/license/activate`, {
                                  method: 'POST',
                                  headers: { 'Content-Type': 'application/json' },
                                  body: JSON.stringify({ licenseKey: licKeyInput })
                                })
                              ).json()) as { ok?: boolean; plan?: string; error?: string }
                              if (r.ok) {
                                setEntMsg(`🎉 Licencia ${r.plan} activada correctamente.`)
                                setLicKeyInput('')
                                const lc = (await (await bridgeFetch(`/license/status`)).json()) as typeof licStatus
                                setLicStatus(lc)
                              } else {
                                setEntMsg(`⚠️ ${r.error ?? 'Licencia inválida'}`)
                              }
                            }}
                            className="bg-amber-400 font-semibold text-black hover:bg-amber-300"
                          >
                            Activar Licencia
                          </Button>
                        </div>
                        {(licStatus?.entitlements?.features ?? []).length > 0 ? (
                          <div className="flex flex-wrap gap-1.5 pt-1">
                            {(licStatus?.entitlements?.features ?? []).map((f) => (
                              <span key={f} className="rounded bg-white/5 px-2 py-0.5 text-[10px] text-emerald-200 ring-1 ring-white/10">
                                ✓ {f}
                              </span>
                            ))}
                          </div>
                        ) : null}
                      </div>
                    ) : null}
                  </>
                ) : null}

                {/* TAB 18: VIDEO & YOUTUBE STUDIO (OpenMontage, Explainer, Manim, FFmpeg, edge-tts, fal.ai) */}
                {tab === 'video-studio' ? (
                  <div className="flex flex-col gap-3">
                    <div className="rounded-lg border border-purple-500/30 bg-[#090d16] p-3">
                      <div className="mb-1 flex flex-wrap items-center justify-between gap-2">
                        <span className="font-semibold text-white">🎬 ANDROMEDA Video & YouTube Studio</span>
                        <div className="flex flex-wrap gap-1 text-[10px]">
                          <span className="rounded bg-emerald-500/20 px-2 py-0.5 text-emerald-300">
                            FFmpeg: {videoStatus?.ffmpeg ? 'OK' : 'OFF'}
                          </span>
                          <span className="rounded bg-sky-500/20 px-2 py-0.5 text-sky-300">
                            edge-tts ($0): {videoStatus?.edgeTts ? 'OK' : 'OFF'}
                          </span>
                          <span className="rounded bg-purple-500/20 px-2 py-0.5 text-purple-300">
                            fal.ai: {videoStatus?.falConfigured ? 'OK · Key activa' : 'Guardar FAL_KEY en Vault'}
                          </span>
                        </div>
                      </div>
                      <div className="mb-2 flex flex-wrap gap-1.5">
                        {(videoStatus?.engines ?? []).map((en) => (
                          <span
                            key={en.id}
                            className={`rounded px-2 py-0.5 text-[10px] ${
                              en.installed ? 'bg-emerald-500/15 text-emerald-200' : 'bg-white/5 text-slate-400'
                            }`}
                          >
                            {en.installed ? '✓' : '○'} {en.name}
                          </span>
                        ))}
                      </div>
                      <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
                        <input
                          value={videoTitle}
                          onChange={(e) => setVideoTitle(e.target.value)}
                          placeholder="Tema o título del video (ej. Cómo crear agentes IA)"
                          className="rounded border border-white/15 bg-[#0f131c] px-2.5 py-1.5 text-xs text-white sm:col-span-2"
                        />
                        <div className="flex gap-1.5">
                          <select
                            value={videoRatio}
                            onChange={(e) => setVideoRatio(e.target.value as '16:9' | '9:16')}
                            className="flex-1 rounded border border-white/15 bg-[#0f131c] px-2 py-1.5 text-xs text-white"
                          >
                            <option value="9:16">📱 9:16 Shorts/Reels</option>
                            <option value="16:9">🖥️ 16:9 YouTube</option>
                          </select>
                          <select
                            value={videoStyle}
                            onChange={(e) => setVideoStyle(e.target.value)}
                            className="flex-1 rounded border border-white/15 bg-[#0f131c] px-2 py-1.5 text-xs text-white"
                          >
                            <option value="explainer">Explainer 3D</option>
                            <option value="documentary">Documental</option>
                            <option value="stickman">Stickman</option>
                            <option value="manim">Manim Math</option>
                          </select>
                        </div>
                      </div>
                      <textarea
                        rows={3}
                        value={videoScript}
                        onChange={(e) => setVideoScript(e.target.value)}
                        placeholder="Guion narrado para renderizar MP4 + voz neural (o pulsa 'Generar Paquete Viral' primero)..."
                        className="mt-2 w-full rounded border border-white/15 bg-[#0f131c] p-2 text-xs text-white"
                      />
                      <div className="mt-2 flex flex-wrap items-center gap-2">
                        <select
                          value={videoVoice}
                          onChange={(e) => setVideoVoice(e.target.value)}
                          className="rounded border border-white/15 bg-[#0f131c] px-2 py-1.5 text-xs text-white"
                        >
                          <option value="es-CO-SalomeNeural">🎙️ Salomé (ES-CO)</option>
                          <option value="es-CO-GonzaloNeural">🎙️ Gonzalo (ES-CO)</option>
                          <option value="es-MX-DaliaNeural">🎙️ Dalia (ES-MX)</option>
                          <option value="en-US-AndrewNeural">🎙️ Andrew (EN-US)</option>
                        </select>
                        <Button
                          type="button"
                          size="xs"
                          disabled={videoBusy || !videoTitle.trim()}
                          onClick={async () => {
                            setVideoBusy(true)
                            setVideoOut('✨ Generando paquete viral de YouTube (títulos CTR, guion, miniaturas, fal.ai)...')
                            try {
                              const d = (await (
                                await bridgeFetch(`/video/youtube-script`, {
                                  method: 'POST',
                                  headers: { 'Content-Type': 'application/json' },
                                  body: JSON.stringify({
                                    topic: videoTitle,
                                    format: videoRatio,
                                    style: videoStyle,
                                    modelId: globalModel
                                  })
                                })
                              ).json()) as { ok?: boolean; package?: string; error?: string }
                              setVideoOut(d.ok ? (d.package ?? '') : `⚠️ ${d.error ?? 'Error'}`)
                            } finally {
                              setVideoBusy(false)
                            }
                          }}
                          className="bg-purple-500 font-semibold text-white hover:bg-purple-400"
                        >
                          ✨ Generar Paquete Viral YouTube
                        </Button>
                        <Button
                          type="button"
                          size="xs"
                          disabled={videoBusy || (!videoTitle.trim() && !videoScript.trim())}
                          onClick={async () => {
                            setVideoBusy(true)
                            setVideoOut('🎞️ Renderizando MP4 real con voz neural edge-tts + FFmpeg...')
                            setVideoDownloadUrl('')
                            try {
                              const d = (await (
                                await bridgeFetch(`/video/render-quick`, {
                                  method: 'POST',
                                  headers: { 'Content-Type': 'application/json' },
                                  body: JSON.stringify({
                                    title: videoTitle || 'Andromeda Video',
                                    scriptText: videoScript || videoTitle,
                                    aspectRatio: videoRatio,
                                    voice: videoVoice
                                  })
                                })
                              ).json()) as { ok?: boolean; downloadUrl?: string; filename?: string; sizeKb?: number; error?: string }
                              if (d.ok && d.downloadUrl) {
                                setVideoDownloadUrl(bridgeAssetUrl(d.downloadUrl))
                                setVideoOut(`✅ MP4 renderizado: ${d.filename} (${d.sizeKb} KB)`)
                                const vs = (await (await bridgeFetch(`/video/status`)).json()) as typeof videoStatus
                                setVideoStatus(vs)
                              } else {
                                setVideoOut(`Error: ${d.error ?? 'Error renderizando MP4'}`)
                              }
                            } catch (err) {
                              setVideoOut(`Error: ${err instanceof Error ? err.message : String(err)}`)
                            } finally {
                              setVideoBusy(false)
                            }
                          }}
                          className="bg-emerald-500 font-semibold text-black hover:bg-emerald-400"
                        >
                          🎞️ Renderizar MP4 ({videoRatio})
                        </Button>
                        {videoDownloadUrl ? (
                          <a
                            href={videoDownloadUrl}
                            download
                            className="inline-flex items-center gap-1 rounded bg-sky-400 px-2.5 py-1 text-[11px] font-bold text-black hover:bg-sky-300"
                          >
                            <Download className="size-3" /> Descargar MP4
                          </a>
                        ) : null}
                      </div>
                    </div>

                    {/* fal.ai Generator */}
                    <div className="rounded-lg border border-white/10 bg-[#090d16] p-3">
                      <div className="mb-1.5 font-semibold text-white">⚡ Generador fal.ai (Avatares, Kling Video, Wan, Flux)</div>
                      <div className="flex flex-wrap gap-2">
                        <select
                          value={falEndpoint}
                          onChange={(e) => setFalEndpoint(e.target.value)}
                          className="rounded border border-white/15 bg-[#0f131c] px-2 py-1 text-xs text-white"
                        >
                          <option value="fal-ai/flux/schnell">🖼️ Flux Schnell (Miniaturas)</option>
                          <option value="fal-ai/kling-video/v1.6/standard/text-to-video">🎥 Kling Video v1.6</option>
                          <option value="fal-ai/wan-t2v">🎥 Wan Text-to-Video</option>
                          <option value="fal-ai/sadtalker">🗣️ Talking Avatar</option>
                        </select>
                        <input
                          value={falPrompt}
                          onChange={(e) => setFalPrompt(e.target.value)}
                          placeholder="Prompt visual para fal.ai..."
                          className="flex-1 rounded border border-white/15 bg-[#0f131c] px-2.5 py-1 text-xs text-white"
                        />
                        <Button
                          type="button"
                          size="xs"
                          disabled={videoBusy || !falPrompt.trim()}
                          onClick={async () => {
                            setVideoBusy(true)
                            setVideoOut('⚡ Enviando a fal.ai...')
                            try {
                              const d = await (
                                await bridgeFetch(`/video/fal-generate`, {
                                  method: 'POST',
                                  headers: { 'Content-Type': 'application/json' },
                                  body: JSON.stringify({ modelEndpoint: falEndpoint, prompt: falPrompt })
                                })
                              ).json()
                              setVideoOut(JSON.stringify(d, null, 2))
                            } finally {
                              setVideoBusy(false)
                            }
                          }}
                          className="bg-sky-400 font-semibold text-black hover:bg-sky-300"
                        >
                          Generar con fal.ai
                        </Button>
                      </div>
                    </div>

                    {videoOut ? (
                      <pre className="max-h-56 overflow-auto whitespace-pre-wrap rounded-lg border border-purple-500/25 bg-[#090d16] p-3 text-[11px] text-slate-200">
                        {videoOut}
                      </pre>
                    ) : null}
                  </div>
                ) : null}

                {tab === 'openmodel-ollama' ? (
                  <AndromedaOpenModelOllamaTab
                    selectedModel={globalModel}
                    onSelectModel={(modelId) => setGlobalModel(modelId)}
                  />
                ) : null}

                {tab === 'mcp-connectors' ? <AndromedaMcpConnectorsHub /> : null}
                {tab === 'blood-browser' ? <AndromedaBloodBrowserTab /> : null}
                {tab === 'research-lab' ? <AndromedaResearchInvestigationTab /> : null}
                {tab === 'cybersecurity-lab' ? (
                  <AndromedaCybersecurityTab onOpenTab={(t) => void onTabSelect(t as TabId)} />
                ) : null}
                {tab === 'practical-guide' ? (
                  <AndromedaPracticalGuideTab onOpenTab={(t) => void onTabSelect(t as TabId)} />
                ) : null}
                {tab === 'marketplace' ? (
                  <AndromedaMarketplaceTab onOpenTab={(t) => void onTabSelect(t as TabId)} />
                ) : null}
                {tab === 'app-factory' ? (
                  <AndromedaAppFactoryTab
                    onOpenTab={(t) => void onTabSelect(t as TabId)}
                    onLaunchSuperCompanyJob={(info) => void attachSuperCompanyJob(info)}
                  />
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
        title="ANDROMEDA — Suite Autónoma (Freefall, Consejo Multi-LLM, Org & Swarm, Seguridad AppSec, Canvas & Creator Mode, Gateway Omnicanal)"
        aria-label="Andromeda Suite Autónoma"
        onClick={() => {
          setOpen(true)
          void checkFreefall()
        }}
        className="gap-1 text-emerald-400 hover:bg-emerald-500/15 hover:text-emerald-300"
      >
        <AndromedaLogo className="size-3.5 shrink-0" />
        <span className="hidden text-[11px] font-semibold sm:inline">Andromeda</span>
      </Button>
      {modal}
    </>
  )
}
