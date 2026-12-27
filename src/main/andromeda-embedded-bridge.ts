import { execFileSync, spawn } from 'node:child_process'
import { createHash, createHmac, randomBytes } from 'node:crypto'
import { existsSync, mkdirSync, readdirSync, readFileSync, rmSync, statfsSync, writeFileSync } from 'node:fs'
import { createServer, request as httpRequest, type IncomingMessage, type ServerResponse } from 'node:http'
import { cpus, freemem, homedir, totalmem } from 'node:os'
import { join } from 'node:path'
import { handleAndromedaV206Route } from './andromeda-v206-routes'
import { handleAndromedaV207Route } from './andromeda-v207-routes'

const BRIDGE_HOST = process.env.ANDROMEDA_BRIDGE_HOST || '127.0.0.1'
const BRIDGE_PORT = Number(process.env.ANDROMEDA_BRIDGE_PORT || 4849)
const OLLAMA_BASE = (process.env.OLLAMA_HOST || 'http://127.0.0.1:11434').replace(/\/+$/, '')
const FREELMMAPI_BASE = (process.env.FREELMMAPI_BASE_URL || 'http://127.0.0.1:3001/v1').replace(/\/+$/, '')
const REMOTE_WEB_URL = process.env.ANDROMEDA_WEB_URL || 'http://77.216.162.95:4880'
const LICENSE_SECRET = process.env.ANDROMEDA_LICENSE_SECRET || 'andromeda-os-hmac-v1-signing-secret'
const APP_VERSION = '2.0.9'

const HOME_DIR = homedir()
const ANDROMEDA_DIR = join(HOME_DIR, '.andromeda')
const AGENTS_SKILLS_DIR = join(HOME_DIR, '.agents', 'skills')
const REGISTRY_PATH = join(ANDROMEDA_DIR, 'hub_registry.json')
const LICENSE_PATH = join(ANDROMEDA_DIR, 'license.json')
const ACTIVE_MODEL_PATH = join(ANDROMEDA_DIR, 'active_model.json')
const CACHE_PATH = join(ANDROMEDA_DIR, 'semantic_cache_node.json')
const CONNECTORS_PATH = join(ANDROMEDA_DIR, 'connectors_node.json')
const OLLAMA_KEEP_ALIVE = process.env.OLLAMA_KEEP_ALIVE || '30m'
const SAFE_MODEL_RE = /^[a-zA-Z0-9._:/-]+$/

const CATEGORIES = [
  { id: 'web-design', label: 'Desarrollo Web & Landing', icon: 'globe' },
  { id: 'marketing-sales', label: 'Marketing & Ventas', icon: 'megaphone' },
  { id: 'automation-apis', label: 'Automatización & APIs', icon: 'cpu' },
  { id: 'security-audit', label: 'Seguridad & Auditoría', icon: 'shield' },
  { id: 'finance-ops', label: 'Finanzas & Operaciones', icon: 'chart' },
  { id: 'productivity-system', label: 'Productividad & Sistema', icon: 'wrench' }
] as const

const CATEGORY_MAP = new Map<string, string>(CATEGORIES.map((c) => [c.id, c.label]))

type HubRecord = {
  slug: string
  kind: 'skill' | 'plugin'
  name: string
  category: string
  description: string
  aliases: string[]
  author: string
  sourceRepo: string
  version: string
  priceUsd: number
  content: string
  published: boolean
  downloads: number
  createdAt: string
}

type OpenModelDef = {
  id: string
  ollamaName: string
  label: string
  provider: string
  kind: 'router' | 'cloud-free' | 'ollama'
  category: string
  sizeGb: number
  sizeLabel: string
  minRamGb: number
  recRamGb: number
  uncensored: boolean
  cost: string
  tag: string
  description: string
}

type PullJob = {
  model: string
  status: string
  percent: number
  completedMb: number
  totalMb: number
  done: boolean
  error: string | null
}

const CURATED_OPEN_MODELS: OpenModelDef[] = [
  {
    id: 'freellmapi/auto-free',
    ollamaName: '',
    label: 'FreeLLMAPI Auto-Free Router',
    provider: 'freellmapi',
    kind: 'router',
    category: 'router',
    sizeGb: 0,
    sizeLabel: '0 MB',
    minRamGb: 0,
    recRamGb: 0,
    uncensored: false,
    cost: '$0 · 0 MB',
    tag: '0 MB · Listo',
    description: 'Router gratuito automático sin descargas (FreeLLMAPI / OpenRouter Free / Groq / fallback a Ollama local).'
  },
  {
    id: 'opencode/iceman-free',
    ollamaName: '',
    label: 'OpenCode · Iceman Free',
    provider: 'opencode',
    kind: 'cloud-free',
    category: 'cloud-free',
    sizeGb: 0,
    sizeLabel: '0 MB',
    minRamGb: 0,
    recRamGb: 0,
    uncensored: false,
    cost: '$0 · 0 MB',
    tag: '0 MB · Cloud Free',
    description: 'Modelo gratuito remoto vía ecosistema OpenCode / router automático.'
  },
  {
    id: 'opencode/mimo-v2.6-flash-free',
    ollamaName: '',
    label: 'OpenCode · MiMo V2.6 Flash Free',
    provider: 'opencode',
    kind: 'cloud-free',
    category: 'cloud-free',
    sizeGb: 0,
    sizeLabel: '0 MB',
    minRamGb: 0,
    recRamGb: 0,
    uncensored: false,
    cost: '$0 · 0 MB',
    tag: '0 MB · Cloud Free',
    description: 'Modelo rápido gratuito para tareas de código y chat general.'
  },
  {
    id: 'opencode/muse-ember-1.1-free',
    ollamaName: '',
    label: 'OpenCode · Muse Ember 1.1 Free',
    provider: 'opencode',
    kind: 'cloud-free',
    category: 'cloud-free',
    sizeGb: 0,
    sizeLabel: '0 MB',
    minRamGb: 0,
    recRamGb: 0,
    uncensored: false,
    cost: '$0 · 0 MB',
    tag: '0 MB · Cloud Free',
    description: 'Modelo gratuito creativo y de redacción sin consumo de disco local.'
  },
  {
    id: 'opencode/nemotron-3.5-lightning-free',
    ollamaName: '',
    label: 'OpenCode · Nemotron 3.5 Lightning Free',
    provider: 'opencode',
    kind: 'cloud-free',
    category: 'cloud-free',
    sizeGb: 0,
    sizeLabel: '0 MB',
    minRamGb: 0,
    recRamGb: 0,
    uncensored: false,
    cost: '$0 · 0 MB',
    tag: '0 MB · Cloud Free',
    description: 'Modelo NVIDIA Nemotron gratuito de baja latencia.'
  },
  {
    id: 'opencode/nemotron-3.5-super-vl-free',
    ollamaName: '',
    label: 'OpenCode · Nemotron 3.5 Super VL Free',
    provider: 'opencode',
    kind: 'cloud-free',
    category: 'cloud-free',
    sizeGb: 0,
    sizeLabel: '0 MB',
    minRamGb: 0,
    recRamGb: 0,
    uncensored: false,
    cost: '$0 · 0 MB',
    tag: '0 MB · Cloud Free',
    description: 'Modelo multimodal visión+lenguaje gratuito en la nube.'
  },
  {
    id: 'opencode/deepseek-v4.1-flash-free',
    ollamaName: '',
    label: 'OpenCode · DeepSeek V4.1 Flash Free',
    provider: 'opencode',
    kind: 'cloud-free',
    category: 'cloud-free',
    sizeGb: 0,
    sizeLabel: '0 MB',
    minRamGb: 0,
    recRamGb: 0,
    uncensored: false,
    cost: '$0 · 0 MB',
    tag: '0 MB · Cloud Free',
    description: 'Modelo de razonamiento y programación rápido en capa gratuita.'
  },
  {
    id: 'ollama/qwen2.5-coder:1.5b',
    ollamaName: 'qwen2.5-coder:1.5b',
    label: 'Qwen 2.5 Coder 1.5B (Ultra ligero)',
    provider: 'ollama',
    kind: 'ollama',
    category: 'coding',
    sizeGb: 1.0,
    sizeLabel: '~1.0 GB',
    minRamGb: 3,
    recRamGb: 4,
    uncensored: false,
    cost: '$0 local',
    tag: 'Programación · Ligero',
    description: 'Ideal para laptops con 4 GB de RAM. Rápido para scripts, código y autocompletado offline.'
  },
  {
    id: 'ollama/huihui_ai/qwen2.5-abliterate:3b',
    ollamaName: 'huihui_ai/qwen2.5-abliterate:3b',
    label: 'Qwen 2.5 Abliterate 3B (Uncensored)',
    provider: 'ollama',
    kind: 'ollama',
    category: 'uncensored',
    sizeGb: 1.9,
    sizeLabel: '~1.9 GB',
    minRamGb: 4,
    recRamGb: 6,
    uncensored: true,
    cost: '$0 local',
    tag: 'Uncensored · 3B',
    description: 'Modelo local sin censura compacto y veloz. Corre fluido en la mayoría de PCs y VPS.'
  },
  {
    id: 'ollama/qwen2.5-coder:7b',
    ollamaName: 'qwen2.5-coder:7b',
    label: 'Qwen 2.5 Coder 7B (Especialista Código)',
    provider: 'ollama',
    kind: 'ollama',
    category: 'coding',
    sizeGb: 4.7,
    sizeLabel: '~4.7 GB',
    minRamGb: 8,
    recRamGb: 12,
    uncensored: false,
    cost: '$0 local',
    tag: 'Programación · 7B',
    description: 'Excelente modelo local para arquitectura, depuración, Python, TypeScript y Rust.'
  },
  {
    id: 'ollama/huihui_ai/qwen2.5-abliterate:7b',
    ollamaName: 'huihui_ai/qwen2.5-abliterate:7b',
    label: 'Qwen 2.5 Abliterate 7B (Uncensored)',
    provider: 'ollama',
    kind: 'ollama',
    category: 'uncensored',
    sizeGb: 4.7,
    sizeLabel: '~4.7 GB',
    minRamGb: 8,
    recRamGb: 12,
    uncensored: true,
    cost: '$0 local',
    tag: 'Uncensored · 7B',
    description: 'Potente modelo sin censura para investigación, automatización y tareas avanzadas locales.'
  },
  {
    id: 'ollama/dolphin-llama3:8b',
    ollamaName: 'dolphin-llama3:8b',
    label: 'Dolphin Llama 3 8B (Uncensored)',
    provider: 'ollama',
    kind: 'ollama',
    category: 'uncensored',
    sizeGb: 4.7,
    sizeLabel: '~4.7 GB',
    minRamGb: 8,
    recRamGb: 12,
    uncensored: true,
    cost: '$0 local',
    tag: 'Uncensored · 8B',
    description: 'Basado en Llama 3 8B fine-tuned sin restricciones innecesarias. Gran calidad en español e inglés.'
  }
]

const pullJobs = new Map<string, PullJob>()

const SEED_ITEMS: Omit<HubRecord, 'published' | 'downloads' | 'createdAt'>[] = [
  {
    slug: 'motionsites-web-builder',
    kind: 'skill',
    name: 'MotionSites Cinematic Web Builder',
    category: 'web-design',
    description: '16 diseños web de clase mundial, efectos liquid-glass y autoverificación visual para crear landings cinematográficas.',
    aliases: ['web-builder', 'landing-builder', 'motionsites'],
    author: 'Motionsites-AI / Andromeda',
    sourceRepo: 'https://github.com/Motionsites-AI/claude-skill',
    version: '1.2.0',
    priceUsd: 0,
    content: '# MotionSites Cinematic Web Builder\n\nConstruye landing pages modernas con Bento Grids, tipografía editorial y alta conversión.\n'
  },
  {
    slug: 'hormozi-marketing-team',
    kind: 'skill',
    name: 'Hormozi Marketing Team & Council',
    category: 'marketing-sales',
    description: 'Frameworks de Grand Slam Offers, pricing, hooks, anuncios y consejo de estrategia.',
    aliases: ['marketing-team', 'hormozi', 'offer'],
    author: 'Hormozi Skills / Andromeda',
    sourceRepo: 'https://github.com/elkadrinaoufal1996/hormozi-marketing-ultimate',
    version: '1.1.0',
    priceUsd: 0,
    content: '# Hormozi Marketing Team\n\nValor = (Resultado Soñado × Probabilidad) / (Demora × Esfuerzo).\n'
  },
  {
    slug: 'growth-100k-users',
    kind: 'skill',
    name: 'Growth 100K Users Engine',
    category: 'marketing-sales',
    description: 'Playbook de adquisición viral, loops de referidos y retención para escalar de 0 a 100K usuarios.',
    aliases: ['growth-100k', 'growth'],
    author: 'Andromeda Growth Lab',
    sourceRepo: '',
    version: '1.0.0',
    priceUsd: 0,
    content: '# Growth 100K Users Engine\n\nDistribución en video corto, PLG y loops virales.\n'
  },
  {
    slug: 'dropship-claude-animation',
    kind: 'skill',
    name: 'Dropship & Interactive Animation Studio',
    category: 'web-design',
    description: 'Guía y prompts para tiendas dropshipping con micro-animaciones interactivas.',
    aliases: ['dropship', 'animation-studio'],
    author: 'Andromeda Studio',
    sourceRepo: '',
    version: '1.0.0',
    priceUsd: 0,
    content: '# Dropship & Animation Studio\n\nPáginas de producto animadas de alta conversión.\n'
  },
  {
    slug: 'skills-directory-installer',
    kind: 'skill',
    name: 'Skills Directory Searcher & Installer',
    category: 'productivity-system',
    description: 'Busca e instala automáticamente la mejor skill para cualquier tarea.',
    aliases: ['find-skills', 'skills-dir'],
    author: 'Andromeda Core',
    sourceRepo: 'https://github.com/google/skills',
    version: '1.0.0',
    priceUsd: 0,
    content: '# Skills Directory Searcher\n\nConsulta /hub/items y activa skills relevantes con /comando o @mención.\n'
  },
  {
    slug: 'reverse-api-engineer',
    kind: 'plugin',
    name: 'Reverse API Engineer (Web → Typed API)',
    category: 'automation-apis',
    description: 'Convierte endpoints HTTP/XHR de cualquier sitio web en clientes API tipados.',
    aliases: ['reverse-api', 'rae'],
    author: 'kalil0321 / Andromeda',
    sourceRepo: 'https://github.com/kalil0321/reverse-api-engineer',
    version: '1.0.0',
    priceUsd: 0,
    content: '<!doctype html><html><body style="background:#070b14;color:#e6eefc;font-family:system-ui;padding:20px"><h2>Reverse API Engineer</h2><p>Usa /reverse-api o @reverse-api en tus bots.</p></body></html>'
  },
  {
    slug: 'sellbird-b2b-outreach',
    kind: 'plugin',
    name: 'Sellbird B2B Lead Finder & Outreach',
    category: 'marketing-sales',
    description: 'Encuentra prospectos B2B por ciudad e industria con secuencias de prospección.',
    aliases: ['sellbird', 'leads'],
    author: 'ethanplusai / Andromeda',
    sourceRepo: 'https://github.com/ethanplusai/sellbird',
    version: '1.0.0',
    priceUsd: 0,
    content: '<!doctype html><html><body style="background:#070b14;color:#e6eefc;font-family:system-ui;padding:20px"><h2>Sellbird B2B Outreach</h2><p>Usa /sellbird o @sellbird en tus bots.</p></body></html>'
  },
  {
    slug: 'andromeda-commerce-licenses',
    kind: 'plugin',
    name: 'Andromeda Commerce & Licenses Cockpit',
    category: 'finance-ops',
    description: 'Conecta con el portal comercial para gestionar planes y licencias ANDR-...',
    aliases: ['commerce', 'licenses'],
    author: 'Andromeda Core',
    sourceRepo: 'https://github.com/enfocadosenfocados-bot/JP-AI-HARNESS',
    version: '1.0.0',
    priceUsd: 0,
    content: '<!doctype html><html><body style="background:#070b14;color:#e6eefc;font-family:system-ui;padding:20px"><h2>Andromeda Commerce</h2><p>Portal activo en http://77.216.162.95:4880</p></body></html>'
  },
  {
    slug: 'appsec-health-guard',
    kind: 'plugin',
    name: 'AppSec & Service Health Guard',
    category: 'security-audit',
    description: 'Escáner defensivo rápido OWASP Top 10 y monitor de salud local.',
    aliases: ['appsec-guard', 'health-guard'],
    author: 'Andromeda Security',
    sourceRepo: 'https://github.com/enfocadosenfocados-bot/JP-AI-HARNESS',
    version: '1.0.0',
    priceUsd: 0,
    content: '<!doctype html><html><body style="background:#070b14;color:#e6eefc;font-family:system-ui;padding:20px"><h2>AppSec Guard</h2><p>Usa /appsec-guard o @appsec-guard en tus bots.</p></body></html>'
  }
]

const PLAN_FEATURES: Record<string, { priceUsd: number; maxWorkspaces: number; maxSuperCompanies: number; features: string[] }> = {
  COMMUNITY: { priceUsd: 0, maxWorkspaces: 1, maxSuperCompanies: 1, features: ['Harness Local (BYOK/Ollama)', 'Plugins & Skills (/ y @)', 'Bridge embebido'] },
  PRO: { priceUsd: 29, maxWorkspaces: 5, maxSuperCompanies: 999, features: ['Super Empresas Ilimitadas', 'Setup Auto HITL', 'Vault AES-256', 'AppSec'] },
  CLOUD: { priceUsd: 79, maxWorkspaces: 10, maxSuperCompanies: 999, features: ['Todo lo de Pro', 'Instancia Cloud 24/7', 'Acceso Móvil PWA'] },
  AGENCY: { priceUsd: 199, maxWorkspaces: 25, maxSuperCompanies: 999, features: ['25 sub-licencias', '3 nodos Cloud 24/7', 'White-Label'] },
  CLIENT: { priceUsd: 0, maxWorkspaces: 3, maxSuperCompanies: 5, features: ['Sub-licencia Agency', 'Super Empresas', 'Vault AES-256'] }
}

function slugify(s: string): string {
  return s.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 64) || 'custom-item'
}

function stripOllamaPrefix(name: string): string {
  const n = (name || '').trim()
  return n.startsWith('ollama/') ? n.slice('ollama/'.length) : n
}

function isOllamaInstalled(): boolean {
  try {
    execFileSync('ollama', ['--version'], { stdio: 'ignore', timeout: 1500 })
    return true
  } catch {
    return false
  }
}

function detectGpu(): { gpuName: string; vramGb: number } {
  try {
    const out = execFileSync('nvidia-smi', ['--query-gpu=name,memory.total', '--format=csv,noheader,nounits'], {
      encoding: 'utf8',
      stdio: ['ignore', 'pipe', 'ignore'],
      timeout: 2000
    }).trim()
    if (out) {
      const parts = out.split(/\r?\n/)[0].split(',')
      const name = (parts[0] || 'NVIDIA GPU').trim()
      const mb = Number((parts[1] || '0').trim())
      return { gpuName: name, vramGb: Number.isFinite(mb) ? Math.round((mb / 1024) * 10) / 10 : 0 }
    }
  } catch {
    // no nvidia-smi
  }
  if (process.platform === 'darwin' && process.arch === 'arm64') {
    return { gpuName: 'Apple Silicon (Memoria Unificada)', vramGb: 0 }
  }
  return { gpuName: 'CPU (sin GPU dedicada detectada)', vramGb: 0 }
}

function detectDiskGb(): { diskFreeGb: number; diskTotalGb: number } {
  try {
    const st = statfsSync(HOME_DIR)
    const free = (Number(st.bavail) * Number(st.bsize)) / (1024 ** 3)
    const total = (Number(st.blocks) * Number(st.bsize)) / (1024 ** 3)
    return { diskFreeGb: Math.round(free * 10) / 10, diskTotalGb: Math.round(total * 10) / 10 }
  } catch {
    return { diskFreeGb: 0, diskTotalGb: 0 }
  }
}

function evaluateCompatibility(
  model: Pick<OpenModelDef, 'sizeGb' | 'minRamGb' | 'recRamGb'>,
  hw: { ramTotalGb: number; vramGb: number; diskFreeGb: number }
): { status: 'recommended' | 'tight' | 'incompatible'; reason: string } {
  if (model.sizeGb <= 0) {
    return { status: 'recommended', reason: '0 MB — listo para usar al instante sin descargar ni gastar RAM local.' }
  }
  if (hw.diskFreeGb > 0 && hw.diskFreeGb < model.sizeGb + 1.5) {
    return {
      status: 'incompatible',
      reason: `Espacio insuficiente en disco (${hw.diskFreeGb.toFixed(1)} GB libres, se recomiendan ${(model.sizeGb + 1.5).toFixed(1)} GB).`
    }
  }
  const effective = Math.max(hw.ramTotalGb, hw.vramGb)
  if (effective > 0 && effective < model.minRamGb) {
    return {
      status: 'incompatible',
      reason: `Requiere al menos ${model.minRamGb} GB de RAM (detectados ${hw.ramTotalGb.toFixed(1)} GB).`
    }
  }
  if (effective > 0 && effective < model.recRamGb) {
    return {
      status: 'tight',
      reason: `RAM justa (${hw.ramTotalGb.toFixed(1)} GB / ideal ${model.recRamGb} GB). Funcionará más lento.`
    }
  }
  if (hw.vramGb >= model.sizeGb + 1) {
    return {
      status: 'recommended',
      reason: `Compatible con aceleración GPU (${hw.vramGb.toFixed(1)} GB VRAM · ${hw.diskFreeGb.toFixed(1)} GB libres).`
    }
  }
  return {
    status: 'recommended',
    reason: `Compatible con tu equipo (${hw.ramTotalGb.toFixed(1)} GB RAM · ${hw.diskFreeGb.toFixed(1)} GB disco libre).`
  }
}

function getSelectedModel(): string {
  if (existsSync(ACTIVE_MODEL_PATH)) {
    try {
      const rec = JSON.parse(readFileSync(ACTIVE_MODEL_PATH, 'utf8')) as { modelId?: string }
      if (rec.modelId && rec.modelId.trim()) return rec.modelId.trim()
    } catch {
      // ignore
    }
  }
  return 'freellmapi/auto-free'
}

function saveSelectedModel(modelId: string): string {
  mkdirSync(ANDROMEDA_DIR, { recursive: true })
  writeFileSync(ACTIVE_MODEL_PATH, JSON.stringify({ modelId, updatedAt: new Date().toISOString() }, null, 2), 'utf8')
  return modelId
}

async function fetchOllamaTags(): Promise<{ online: boolean; models: Array<{ name: string; size?: number }> }> {
  const res = (await fetchJsonWithTimeout(`${OLLAMA_BASE}/api/tags`, {}, 1500)) as { models?: Array<{ name: string; size?: number }> } | null
  if (!res) return { online: false, models: [] }
  return { online: true, models: Array.isArray(res.models) ? res.models : [] }
}

async function ensureOllamaRunning(): Promise<boolean> {
  if ((await fetchOllamaTags()).online) return true
  if (!isOllamaInstalled()) return false
  try {
    const child = spawn('ollama', ['serve'], { detached: true, stdio: 'ignore' })
    child.unref()
    for (let i = 0; i < 10; i++) {
      await new Promise((r) => setTimeout(r, 500))
      if ((await fetchOllamaTags()).online) return true
    }
  } catch {
    return false
  }
  return false
}

function startPullJob(rawName: string): { ok: boolean; error?: string; model?: string; started?: boolean; alreadyRunning?: boolean; ollamaMissing?: boolean; downloadUrl?: string } {
  const clean = stripOllamaPrefix(rawName)
  if (!clean || !SAFE_MODEL_RE.test(clean)) {
    return { ok: false, error: 'Nombre de modelo inválido.' }
  }
  if (!isOllamaInstalled()) {
    return {
      ok: false,
      error: "Ollama no está instalado en este equipo. Pulsa 'Instalar Ollama' primero.",
      ollamaMissing: true,
      downloadUrl: 'https://ollama.com/download'
    }
  }
  const existing = pullJobs.get(clean)
  if (existing && !existing.done) {
    return { ok: true, model: clean, alreadyRunning: true }
  }
  pullJobs.set(clean, {
    model: clean,
    status: 'Iniciando descarga...',
    percent: 0,
    completedMb: 0,
    totalMb: 0,
    done: false,
    error: null
  })

  void (async () => {
    const ok = await ensureOllamaRunning()
    if (!ok) {
      pullJobs.set(clean, {
        model: clean,
        status: 'Ollama no está activo',
        percent: 0,
        completedMb: 0,
        totalMb: 0,
        done: true,
        error: 'Instala o inicia Ollama primero (https://ollama.com/download).'
      })
      return
    }
    const target = new URL(`${OLLAMA_BASE}/api/pull`)
    const payload = Buffer.from(JSON.stringify({ name: clean, stream: true }), 'utf8')
    const req = httpRequest(
      {
        hostname: target.hostname,
        port: target.port || 11434,
        path: target.pathname,
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Content-Length': String(payload.length) }
      },
      (resp) => {
        if ((resp.statusCode || 500) >= 400) {
          pullJobs.set(clean, {
            model: clean,
            status: `HTTP ${resp.statusCode}`,
            percent: 0,
            completedMb: 0,
            totalMb: 0,
            done: true,
            error: `Ollama devolvió HTTP ${resp.statusCode}`
          })
          return
        }
        let buf = ''
        resp.on('data', (chunk) => {
          buf += String(chunk)
          const lines = buf.split('\n')
          buf = lines.pop() || ''
          for (const line of lines) {
            if (!line.trim()) continue
            try {
              const ev = JSON.parse(line) as { status?: string; completed?: number; total?: number; error?: string }
              if (ev.error) {
                pullJobs.set(clean, {
                  model: clean,
                  status: 'Error',
                  percent: 0,
                  completedMb: 0,
                  totalMb: 0,
                  done: true,
                  error: String(ev.error)
                })
                return
              }
              const completed = Number(ev.completed || 0)
              const total = Number(ev.total || 0)
              const pct = total > 0 ? Math.round((completed / total) * 1000) / 10 : ev.status === 'success' ? 100 : 0
              pullJobs.set(clean, {
                model: clean,
                status: ev.status || 'descargando...',
                percent: pct,
                completedMb: Math.round((completed / (1024 * 1024)) * 10) / 10,
                totalMb: Math.round((total / (1024 * 1024)) * 10) / 10,
                done: ev.status === 'success',
                error: null
              })
            } catch {
              // ignore partial line
            }
          }
        })
        resp.on('end', () => {
          const cur = pullJobs.get(clean)
          if (cur && !cur.done) {
            pullJobs.set(clean, { ...cur, status: 'success', percent: 100, done: true, error: null })
          }
        })
      }
    )
    req.on('error', (err) => {
      pullJobs.set(clean, {
        model: clean,
        status: 'Error',
        percent: 0,
        completedMb: 0,
        totalMb: 0,
        done: true,
        error: err.message
      })
    })
    req.write(payload)
    req.end()
  })()

  return { ok: true, model: clean, started: true }
}

async function buildOpenModelsStatus() {
  const ramTotalGb = Math.round((totalmem() / (1024 ** 3)) * 10) / 10
  const ramFreeGb = Math.round((freemem() / (1024 ** 3)) * 10) / 10
  const { diskFreeGb, diskTotalGb } = detectDiskGb()
  const { gpuName, vramGb } = detectGpu()
  const ollamaInstalled = isOllamaInstalled()
  const tags = await fetchOllamaTags()

  const hw = {
    platform: process.platform,
    arch: process.arch,
    cpuCores: cpus().length || 1,
    ramTotalGb,
    ramFreeGb,
    diskFreeGb,
    diskTotalGb,
    gpuName,
    vramGb,
    ollamaInstalled,
    ollamaOnline: tags.online
  }

  const installedMap = new Map<string, { name: string; size?: number }>()
  const installedOllamaModels: string[] = []
  for (const t of tags.models) {
    if (t.name) {
      installedMap.set(t.name, t)
      installedOllamaModels.push(t.name)
    }
  }

  const downloadsObj: Record<string, PullJob> = {}
  for (const [k, v] of pullJobs.entries()) {
    downloadsObj[k] = v
  }

  const seenOllama = new Set<string>()
  const models = CURATED_OPEN_MODELS.map((m) => {
    if (m.kind === 'router' || m.kind === 'cloud-free') {
      return {
        ...m,
        installed: true,
        installedBytes: 0,
        compatibility: evaluateCompatibility(m, hw),
        activeDownload: null
      }
    }
    seenOllama.add(m.ollamaName)
    const tag = installedMap.get(m.ollamaName)
    const installedBytes = Number(tag?.size || 0)
    return {
      ...m,
      sizeLabel: installedBytes > 0 ? `${(installedBytes / (1024 ** 3)).toFixed(1)} GB` : m.sizeLabel,
      installed: Boolean(tag),
      installedBytes,
      compatibility: evaluateCompatibility(m, hw),
      activeDownload: downloadsObj[m.ollamaName] || null
    }
  })

  for (const name of installedOllamaModels.sort()) {
    if (seenOllama.has(name)) continue
    const szBytes = Number(installedMap.get(name)?.size || 0)
    const szGb = szBytes > 0 ? Math.round((szBytes / (1024 ** 3)) * 10) / 10 : 2.0
    const low = name.toLowerCase()
    const isUnc = low.includes('abliterat') || low.includes('dolphin') || low.includes('uncensor')
    const extra: OpenModelDef = {
      id: `ollama/${name}`,
      ollamaName: name,
      label: `${name} (Local instalado)`,
      provider: 'ollama',
      kind: 'ollama',
      category: isUnc ? 'uncensored' : 'coding',
      sizeGb: szGb,
      sizeLabel: `${szGb.toFixed(1)} GB`,
      minRamGb: Math.max(3, Math.round(szGb * 1.5)),
      recRamGb: Math.max(4, Math.round(szGb * 2.2)),
      uncensored: isUnc,
      cost: '$0 local',
      tag: 'Local · Instalado',
      description: 'Modelo adicional detectado automáticamente en tu Ollama local.'
    }
    models.push({
      ...extra,
      installed: true,
      installedBytes: szBytes,
      compatibility: evaluateCompatibility(extra, hw),
      activeDownload: downloadsObj[name] || null
    })
  }

  return {
    ok: true,
    hardware: hw,
    installedOllamaModels,
    downloads: downloadsObj,
    selectedModel: getSelectedModel(),
    models
  }
}

async function runChatInference(modelId: string, systemPrompt: string, userPrompt: string, maxTokens = 256, timeoutMs = 45000): Promise<{ ok: boolean; providerUsed?: string; reply?: string; error?: string; latencyMs: number }> {
  const t0 = Date.now()
  const candidates: Array<{ provider: string; url: string; key: string; model: string; timeout: number }> = []
  const mid = (modelId || '').trim()

  if (mid.startsWith('ollama/')) {
    candidates.push({ provider: 'ollama', url: `${OLLAMA_BASE}/v1/chat/completions`, key: 'ollama', model: stripOllamaPrefix(mid), timeout: timeoutMs })
  } else if (mid.startsWith('freellmapi/')) {
    candidates.push({ provider: 'freellmapi', url: `${FREELMMAPI_BASE}/chat/completions`, key: process.env.FREELMMAPI_API_KEY || 'free', model: 'auto', timeout: 2500 })
  }

  if (process.env.OPENROUTER_API_KEY) {
    candidates.push({ provider: 'openrouter', url: 'https://openrouter.ai/api/v1/chat/completions', key: process.env.OPENROUTER_API_KEY, model: 'deepseek/deepseek-chat', timeout: 20000 })
  }
  if (!mid.startsWith('freellmapi/')) {
    candidates.push({ provider: 'freellmapi', url: `${FREELMMAPI_BASE}/chat/completions`, key: process.env.FREELMMAPI_API_KEY || 'free', model: 'auto', timeout: 2000 })
  }
  const tags = await fetchOllamaTags()
  if (tags.online && tags.models.length > 0 && !mid.startsWith('ollama/')) {
    candidates.push({ provider: 'ollama', url: `${OLLAMA_BASE}/v1/chat/completions`, key: 'ollama', model: tags.models[0].name, timeout: timeoutMs })
  }

  for (const c of candidates) {
    const res = (await fetchJsonWithTimeout(
      c.url,
      {
        method: 'POST',
        headers: { Authorization: `Bearer ${c.key}`, 'Content-Type': 'application/json' },
        body: JSON.stringify({
          model: c.model,
          messages: [
            { role: 'system', content: systemPrompt },
            { role: 'user', content: userPrompt }
          ],
          temperature: 0.2,
          max_tokens: maxTokens,
          ...(c.provider === 'ollama' ? { keep_alive: OLLAMA_KEEP_ALIVE } : {})
        })
      },
      c.timeout
    )) as { choices?: Array<{ message?: { content?: string } }> } | null
    const text = res?.choices?.[0]?.message?.content?.trim()
    if (text) {
      return { ok: true, providerUsed: `${c.provider}/${c.model}`, reply: text, latencyMs: Date.now() - t0 }
    }
  }
  return {
    ok: false,
    error: 'No se encontró un modelo activo. Inicia FreeLLMAPI (:3001), configura OPENROUTER_API_KEY o descarga un modelo en OpenModel & Ollama.',
    latencyMs: Date.now() - t0
  }
}


type CacheEntry = {
  modelKey: string
  sysNorm: string
  promptNorm: string
  tokens: string[]
  reply: string
  providerUsed: string
  hits: number
  expiresAt: number
}

type CacheStore = {
  entries: CacheEntry[]
  totalHits: number
  totalMisses: number
  savedMs: number
}

const STOPWORDS = new Set(['el', 'la', 'los', 'las', 'un', 'una', 'de', 'del', 'en', 'y', 'o', 'a', 'que', 'es', 'the', 'an', 'of', 'in', 'to', 'is', 'for'])

function normText(s: string): string {
  return (s || '').trim().toLowerCase().replace(/\s+/g, ' ')
}

function tokenizeText(s: string): string[] {
  const words = normText(s).match(/[a-z0-9áéíóúñü]+/g) || []
  const filtered = words.filter((w) => w.length > 1 && !STOPWORDS.has(w))
  return Array.from(new Set(filtered.length > 0 ? filtered : words))
}

function jaccardSim(a: string[], b: string[]): number {
  if (a.length === 0 || b.length === 0) return 0
  const sb = new Set(b)
  let inter = 0
  for (const t of a) {
    if (sb.has(t)) inter += 1
  }
  const union = a.length + b.length - inter
  return union > 0 ? inter / union : 0
}

function loadCacheStore(): CacheStore {
  mkdirSync(ANDROMEDA_DIR, { recursive: true })
  if (existsSync(CACHE_PATH)) {
    try {
      const p = JSON.parse(readFileSync(CACHE_PATH, 'utf8')) as Partial<CacheStore>
      if (Array.isArray(p.entries)) {
        return {
          entries: p.entries,
          totalHits: Number(p.totalHits || 0),
          totalMisses: Number(p.totalMisses || 0),
          savedMs: Number(p.savedMs || 0)
        }
      }
    } catch {
      // reset corrupt cache
    }
  }
  return { entries: [], totalHits: 0, totalMisses: 0, savedMs: 0 }
}

function saveCacheStore(store: CacheStore): void {
  mkdirSync(ANDROMEDA_DIR, { recursive: true })
  writeFileSync(CACHE_PATH, JSON.stringify(store), 'utf8')
}

function nodeCacheLookup(modelId: string, systemPrompt: string, userPrompt: string): { reply: string; providerUsed: string; matchType: string; similarity: number } | null {
  const pNorm = normText(userPrompt)
  if (!pNorm || pNorm.length > 8000) return null
  const mKey = (modelId || 'auto').trim().toLowerCase()
  const sNorm = normText(systemPrompt).slice(0, 200)
  const qTokens = tokenizeText(pNorm)
  const now = Date.now()
  const store = loadCacheStore()
  store.entries = store.entries.filter((e) => e.expiresAt > now)

  let hit = store.entries.find((e) => e.modelKey === mKey && e.sysNorm === sNorm && e.promptNorm === pNorm)
  let matchType = 'exact'
  let similarity = 1
  if (!hit && qTokens.length >= 3) {
    let best = 0
    for (const e of store.entries) {
      if (e.modelKey !== mKey || e.sysNorm !== sNorm) continue
      const sim = jaccardSim(qTokens, e.tokens)
      if (sim > best) {
        best = sim
        hit = e
      }
    }
    if (best < 0.86) hit = undefined
    else {
      matchType = 'semantic'
      similarity = Math.round(best * 1000) / 1000
    }
  }
  if (hit) {
    hit.hits += 1
    store.totalHits += 1
    store.savedMs += 850
    saveCacheStore(store)
    return { reply: hit.reply, providerUsed: hit.providerUsed, matchType, similarity }
  }
  store.totalMisses += 1
  saveCacheStore(store)
  return null
}

function nodeCacheStore(modelId: string, systemPrompt: string, userPrompt: string, reply: string, providerUsed: string): void {
  const pNorm = normText(userPrompt)
  const cleanReply = (reply || '').trim()
  if (!pNorm || !cleanReply || pNorm.length > 8000 || cleanReply.length > 16000) return
  const mKey = (modelId || 'auto').trim().toLowerCase()
  const sNorm = normText(systemPrompt).slice(0, 200)
  const store = loadCacheStore()
  const now = Date.now()
  store.entries = store.entries.filter((e) => e.expiresAt > now && !(e.modelKey === mKey && e.sysNorm === sNorm && e.promptNorm === pNorm))
  store.entries.unshift({
    modelKey: mKey,
    sysNorm: sNorm,
    promptNorm: pNorm,
    tokens: tokenizeText(pNorm),
    reply: cleanReply,
    providerUsed,
    hits: 0,
    expiresAt: now + 86400 * 1000
  })
  store.entries = store.entries.slice(0, 300)
  saveCacheStore(store)
}

async function prewarmOllama(modelId = '', keepAlive = OLLAMA_KEEP_ALIVE) {
  const t0 = Date.now()
  let target = stripOllamaPrefix(modelId)
  if (!target || (target.includes('/') && !target.startsWith('huihui_ai/'))) {
    const tags = await fetchOllamaTags()
    if (tags.online && tags.models.length > 0) {
      const pref = 'huihui_ai/qwen2.5-abliterate:3b'
      target = tags.models.some((m) => m.name === pref) ? pref : tags.models[0].name
    }
  }
  if (!target) return { ok: false, error: 'No hay modelo Ollama instalado para pre-calentar.' }
  const res = await fetchJsonWithTimeout(`${OLLAMA_BASE}/api/generate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ model: target, prompt: '', keep_alive: keepAlive, stream: false })
  }, 45000)
  if (res) {
    return { ok: true, model: `ollama/${target}`, keepAlive, latencyMs: Date.now() - t0, status: 'warm' }
  }
  return { ok: false, model: target, error: 'Ollama no respondió al pre-calentamiento.', latencyMs: Date.now() - t0 }
}

function detectLeanCtx() {
  const binName = process.platform === 'win32' ? 'lean-ctx.exe' : 'lean-ctx'
  const resourcesPath = (process as { resourcesPath?: string }).resourcesPath || ''
  const candidates = [
    resourcesPath ? join(resourcesPath, 'bin', binName) : '',
    join(process.cwd(), 'resources', 'bin', binName),
    join(HOME_DIR, '.cargo', 'bin', binName),
    join(HOME_DIR, '.local', 'bin', binName),
    '/usr/local/bin/lean-ctx'
  ].filter(Boolean)

  for (const c of candidates) {
    if (existsSync(c)) {
      let version = ''
      try {
        version = execFileSync(c, ['--version'], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'], timeout: 2500 }).trim()
      } catch {
        // ignore
      }
      const bundled = c.includes(join('resources', 'bin')) || (resourcesPath !== '' && c.startsWith(resourcesPath))
      return { ok: true, installed: true, bundled, engine: 'lean-ctx', binaryPath: c, version, savingsPct: '60-95%', statusText: `${version || 'lean-ctx'} activo${bundled ? ' (empaquetado de fábrica)' : ''}.` }
    }
  }
  try {
    const ver = execFileSync('lean-ctx', ['--version'], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'], timeout: 2500 }).trim()
    return { ok: true, installed: true, bundled: false, engine: 'lean-ctx', binaryPath: 'PATH', version: ver, savingsPct: '60-95%', statusText: `${ver || 'lean-ctx'} activo en PATH.` }
  } catch {
    return { ok: true, installed: false, bundled: false, engine: 'lean-ctx', version: '', savingsPct: '60-95%', statusText: 'No detectado. Usa el instalador oficial v2.0.4+ (ya incluye lean-ctx).' }
  }
}

function writeSse(res: ServerResponse, payload: unknown): void {
  res.write(`data: ${JSON.stringify(payload)}\n\n`)
}

async function streamChatToSse(
  res: ServerResponse,
  modelId: string,
  systemPrompt: string,
  userPrompt: string,
  maxTokens = 400,
  useCache = true,
  onDoneState?: (fullReply: string, providerUsed: string, cached: boolean) => unknown
): Promise<void> {
  res.writeHead(200, {
    'Content-Type': 'text/event-stream; charset=utf-8',
    'Cache-Control': 'no-cache',
    Connection: 'keep-alive',
    'Access-Control-Allow-Origin': '*',
    'Access-Control-Allow-Headers': 'Content-Type, Authorization',
    'Access-Control-Allow-Methods': 'GET, POST, OPTIONS'
  })
  const t0 = Date.now()
  if (useCache) {
    const hit = nodeCacheLookup(modelId, systemPrompt, userPrompt)
    if (hit) {
      const ms = Math.max(1, Date.now() - t0)
      writeSse(res, { type: 'meta', providerUsed: hit.providerUsed, cached: true, matchType: hit.matchType, similarity: hit.similarity })
      writeSse(res, { type: 'token', delta: hit.reply })
      writeSse(res, {
        type: 'done',
        reply: hit.reply,
        providerUsed: hit.providerUsed,
        cached: true,
        matchType: hit.matchType,
        ttftMs: ms,
        latencyMs: ms,
        ...(onDoneState ? { state: onDoneState(hit.reply, hit.providerUsed, true) } : {})
      })
      res.end()
      return
    }
  }

  const candidates: Array<{ provider: string; url: string; key: string; model: string }> = []
  const mid = (modelId || '').trim()
  if (mid.startsWith('ollama/')) {
    candidates.push({ provider: 'ollama', url: `${OLLAMA_BASE}/v1/chat/completions`, key: 'ollama', model: stripOllamaPrefix(mid) })
  } else if (mid.startsWith('freellmapi/')) {
    candidates.push({ provider: 'freellmapi', url: `${FREELMMAPI_BASE}/chat/completions`, key: process.env.FREELMMAPI_API_KEY || 'free', model: 'auto' })
  }
  if (process.env.OPENROUTER_API_KEY) {
    candidates.push({ provider: 'openrouter', url: 'https://openrouter.ai/api/v1/chat/completions', key: process.env.OPENROUTER_API_KEY, model: 'deepseek/deepseek-chat' })
  }
  const tags = await fetchOllamaTags()
  if (tags.online && tags.models.length > 0 && !mid.startsWith('ollama/')) {
    candidates.push({ provider: 'ollama', url: `${OLLAMA_BASE}/v1/chat/completions`, key: 'ollama', model: tags.models[0].name })
  }

  for (const c of candidates) {
    try {
      const payload: Record<string, unknown> = {
        model: c.model,
        messages: [
          { role: 'system', content: systemPrompt },
          { role: 'user', content: userPrompt }
        ],
        temperature: 0.25,
        max_tokens: maxTokens,
        stream: true
      }
      if (c.provider === 'ollama') payload.keep_alive = OLLAMA_KEEP_ALIVE
      const ac = new AbortController()
      const timer = setTimeout(() => ac.abort(), c.provider === 'freellmapi' ? 2500 : 45000)
      const r = await fetch(c.url, {
        method: 'POST',
        headers: { Authorization: `Bearer ${c.key}`, 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
        signal: ac.signal
      })
      clearTimeout(timer)
      if (!r.ok || !r.body) continue

      const providerUsed = `${c.provider}/${c.model}`
      writeSse(res, { type: 'meta', providerUsed, cached: false })
      const reader = r.body.getReader()
      const dec = new TextDecoder('utf-8')
      let buf = ''
      let acc = ''
      let ttftMs = 0
      while (true) {
        const { value, done } = await reader.read()
        if (done) break
        buf += dec.decode(value, { stream: true })
        const lines = buf.split('\n')
        buf = lines.pop() || ''
        for (const rawLine of lines) {
          const line = rawLine.trim()
          if (!line.startsWith('data:')) continue
          const dataStr = line.slice(5).trim()
          if (!dataStr || dataStr === '[DONE]') continue
          try {
            const ev = JSON.parse(dataStr) as { choices?: Array<{ delta?: { content?: string } }> }
            const delta = ev.choices?.[0]?.delta?.content || ''
            if (delta) {
              if (!ttftMs) ttftMs = Date.now() - t0
              acc += delta
              writeSse(res, { type: 'token', delta })
            }
          } catch {
            // partial
          }
        }
      }
      const fullReply = acc.trim()
      if (fullReply) {
        if (useCache) nodeCacheStore(modelId, systemPrompt, userPrompt, fullReply, providerUsed)
        const totalMs = Date.now() - t0
        writeSse(res, {
          type: 'done',
          reply: fullReply,
          providerUsed,
          cached: false,
          ttftMs: ttftMs || totalMs,
          latencyMs: totalMs,
          ...(onDoneState ? { state: onDoneState(fullReply, providerUsed, false) } : {})
        })
        res.end()
        return
      }
    } catch {
      continue
    }
  }
  writeSse(res, { type: 'error', error: 'No se pudo obtener respuesta en streaming de ningún proveedor.' })
  res.end()
}


type NodeConnector = {
  slug: string
  name: string
  kind: 'mcp-stdio' | 'mcp-http' | 'rest-api'
  description: string
  config: Record<string, unknown>
  tools: Array<{ name: string; description?: string }>
  lastStatus: string
  lastError: string
  createdAt: string
}

type NodeApiKey = {
  keyId: string
  label: string
  keyPrefix: string
  keyHash: string
  revoked: boolean
  createdAt: string
  lastUsedAt: string
}

type ConnectorsStore = {
  connectors: NodeConnector[]
  apiKeys: NodeApiKey[]
  logs: Array<{ id: number; slug: string; tool_name: string; ok: number; latency_ms: number; summary: string; created_at: string }>
}

function loadConnectorsStore(): ConnectorsStore {
  mkdirSync(ANDROMEDA_DIR, { recursive: true })
  if (existsSync(CONNECTORS_PATH)) {
    try {
      const p = JSON.parse(readFileSync(CONNECTORS_PATH, 'utf8')) as Partial<ConnectorsStore>
      if (Array.isArray(p.connectors)) {
        return { connectors: p.connectors, apiKeys: Array.isArray(p.apiKeys) ? p.apiKeys : [], logs: Array.isArray(p.logs) ? p.logs : [] }
      }
    } catch {
      // reset
    }
  }
  const now = new Date().toISOString()
  const seeded: ConnectorsStore = {
    connectors: [
      {
        slug: 'andromeda-self-mcp',
        name: 'ANDROMEDA OS Native MCP Server',
        kind: 'mcp-http',
        description: 'Servidor HTTP MCP nativo de ANDROMEDA OS (tools/list, tools/call).',
        config: { url: `http://${BRIDGE_HOST}:${BRIDGE_PORT}/mcp`, headers: {} },
        tools: [],
        lastStatus: 'ready',
        lastError: '',
        createdAt: now
      },
      {
        slug: 'github-public-api',
        name: 'GitHub REST API Pública',
        kind: 'rest-api',
        description: 'Consulta repositorios y releases reales de GitHub.',
        config: {
          baseUrl: 'https://api.github.com',
          authType: 'none',
          headers: { Accept: 'application/vnd.github+json', 'User-Agent': 'andromeda-os' },
          endpoints: [
            { name: 'get_repo', method: 'GET', path: '/repos/{owner}/{repo}' },
            { name: 'list_releases', method: 'GET', path: '/repos/{owner}/{repo}/releases' }
          ]
        },
        tools: [
          { name: 'get_repo', description: 'GET /repos/{owner}/{repo}' },
          { name: 'list_releases', description: 'GET /repos/{owner}/{repo}/releases' }
        ],
        lastStatus: 'ready',
        lastError: '',
        createdAt: now
      }
    ],
    apiKeys: [],
    logs: []
  }
  writeFileSync(CONNECTORS_PATH, JSON.stringify(seeded, null, 2), 'utf8')
  return seeded
}

function saveConnectorsStore(s: ConnectorsStore): void {
  mkdirSync(ANDROMEDA_DIR, { recursive: true })
  writeFileSync(CONNECTORS_PATH, JSON.stringify(s, null, 2), 'utf8')
}

function verifyNodeBearer(authHeader: string): { ok: boolean; error?: string } {
  const hdr = (authHeader || '').trim()
  if (!hdr) return { ok: true }
  if (!hdr.toLowerCase().startsWith('bearer ')) return { ok: false, error: 'Usa Authorization: Bearer <ANDR-API-...>' }
  const token = hdr.slice(7).trim()
  if (!token) return { ok: false, error: 'Token vacío' }
  const hash = createHash('sha256').update(token).digest('hex')
  const st = loadConnectorsStore()
  const found = st.apiKeys.find((k) => k.keyHash === hash && !k.revoked)
  if (!found) return { ok: false, error: 'API Key inválida o revocada.' }
  found.lastUsedAt = new Date().toISOString()
  saveConnectorsStore(st)
  return { ok: true }
}

const NODE_MCP_TOOLS = [
  { name: 'andromeda_list_skills', description: 'Lista skills y plugins del Hub local.', inputSchema: { type: 'object', properties: {} } },
  { name: 'andromeda_list_models', description: 'Lista modelos gratuitos y Ollama instalados.', inputSchema: { type: 'object', properties: {} } },
  { name: 'andromeda_list_connectors', description: 'Lista conectores MCP y REST API.', inputSchema: { type: 'object', properties: {} } },
  { name: 'andromeda_chat', description: 'Envía un prompt al router de ANDROMEDA OS.', inputSchema: { type: 'object', properties: { prompt: { type: 'string' }, model: { type: 'string' } }, required: ['prompt'] } }
]

function loadRegistry(): Record<string, HubRecord> {
  mkdirSync(ANDROMEDA_DIR, { recursive: true })
  let items: Record<string, HubRecord> = {}
  if (existsSync(REGISTRY_PATH)) {
    try {
      const parsed = JSON.parse(readFileSync(REGISTRY_PATH, 'utf8'))
      if (parsed && typeof parsed.items === 'object') {
        items = parsed.items as Record<string, HubRecord>
      }
    } catch {
      items = {}
    }
  }
  let changed = false
  for (const seed of SEED_ITEMS) {
    if (!items[seed.slug]) {
      items[seed.slug] = { ...seed, published: true, downloads: 1, createdAt: new Date().toISOString() }
      changed = true
      if (seed.kind === 'skill') {
        materializeSkill(items[seed.slug])
      }
    }
  }
  if (changed || !existsSync(REGISTRY_PATH)) {
    writeFileSync(REGISTRY_PATH, JSON.stringify({ items, seededAt: new Date().toISOString() }, null, 2), 'utf8')
  }
  return items
}

function saveRegistry(items: Record<string, HubRecord>): void {
  mkdirSync(ANDROMEDA_DIR, { recursive: true })
  writeFileSync(REGISTRY_PATH, JSON.stringify({ items, updatedAt: new Date().toISOString() }, null, 2), 'utf8')
}

function materializeSkill(item: HubRecord): void {
  const dir = join(AGENTS_SKILLS_DIR, item.slug)
  mkdirSync(dir, { recursive: true })
  writeFileSync(join(dir, 'SKILL.md'), item.content || `# ${item.name}\n\n${item.description}\n`, 'utf8')
}

function isItemInstalled(item: HubRecord): boolean {
  if (item.kind === 'skill') {
    return existsSync(join(AGENTS_SKILLS_DIR, item.slug, 'SKILL.md'))
  }
  return existsSync(join(ANDROMEDA_DIR, 'plugins', item.slug, 'index.html'))
}

function buildHubItems(query: URLSearchParams) {
  const reg = loadRegistry()
  const kindFilter = (query.get('kind') || '').trim()
  const catFilter = (query.get('category') || '').trim()
  const instFilter = (query.get('installed') || '').trim()
  const q = (query.get('q') || '').trim().toLowerCase()

  const all = Object.values(reg).map((raw) => {
    const installed = isItemInstalled(raw)
    const triggers = [`/${raw.slug}`, `@${raw.slug}`, ...raw.aliases.flatMap((a) => [`/${a}`, `@${a}`])]
    return {
      slug: raw.slug,
      kind: raw.kind,
      name: raw.name,
      category: raw.category,
      categoryLabel: CATEGORY_MAP.get(raw.category) || 'Productividad & Sistema',
      description: raw.description,
      aliases: raw.aliases,
      slashCommand: `/${raw.slug}`,
      mentionTag: `@${raw.slug}`,
      triggers,
      author: raw.author,
      sourceRepo: raw.sourceRepo,
      version: raw.version,
      priceUsd: raw.priceUsd,
      installed,
      published: raw.published,
      downloads: raw.downloads,
      downloadUrl: `/hub/download/${raw.slug}`
    }
  })

  if (existsSync(AGENTS_SKILLS_DIR)) {
    const seen = new Set(all.map((i) => i.slug))
    for (const d of readdirSync(AGENTS_SKILLS_DIR)) {
      if (!seen.has(d) && existsSync(join(AGENTS_SKILLS_DIR, d, 'SKILL.md'))) {
        all.push({
          slug: d,
          kind: 'skill',
          name: d.replace(/-/g, ' '),
          category: 'productivity-system',
          categoryLabel: 'Productividad & Sistema',
          description: `Skill local instalada en ~/.agents/skills/${d}/SKILL.md`,
          aliases: [],
          slashCommand: `/${d}`,
          mentionTag: `@${d}`,
          triggers: [`/${d}`, `@${d}`],
          author: 'Local',
          sourceRepo: '',
          version: '1.0.0',
          priceUsd: 0,
          installed: true,
          published: false,
          downloads: 1,
          downloadUrl: `/hub/download/${d}`
        })
      }
    }
  }

  const counts = {
    all: all.length,
    skills: all.filter((x) => x.kind === 'skill').length,
    plugins: all.filter((x) => x.kind === 'plugin').length,
    installed: all.filter((x) => x.installed).length,
    available: all.filter((x) => !x.installed).length
  }

  const filtered = all.filter((x) => {
    if ((kindFilter === 'skill' || kindFilter === 'plugin') && x.kind !== kindFilter) return false
    if (catFilter && catFilter !== 'all' && x.category !== catFilter) return false
    if (instFilter === 'true' && !x.installed) return false
    if (instFilter === 'false' && x.installed) return false
    if (q) {
      const hay = `${x.name} ${x.slug} ${x.description} ${x.categoryLabel} ${x.triggers.join(' ')}`.toLowerCase()
      if (!hay.includes(q)) return false
    }
    return true
  })

  return { ok: true, categories: CATEGORIES, counts, items: filtered }
}

function verifyLocalHmac(licenseKey: string) {
  const raw = (licenseKey || '').trim().toUpperCase()
  const parts = raw.split('-')
  if (parts.length !== 4 || parts[0] !== 'ANDR') {
    return { ok: false, valid: false, error: 'Formato inválido (ANDR-PLAN-TENANT-FIRMA).' }
  }
  const [, plan, tenant, sig] = parts
  if (!PLAN_FEATURES[plan]) {
    return { ok: false, valid: false, error: `Plan desconocido: ${plan}` }
  }
  const expected = createHmac('sha256', LICENSE_SECRET).update(`ANDR-${plan}-${tenant}`).digest('hex').slice(0, 10).toUpperCase()
  if (sig !== expected) {
    return { ok: false, valid: false, error: 'Firma criptográfica inválida.' }
  }
  return { ok: true, valid: true, plan, tenant, entitlements: PLAN_FEATURES[plan] }
}

async function fetchJsonWithTimeout(url: string, opts: RequestInit = {}, timeoutMs = 1500): Promise<unknown | null> {
  const ac = new AbortController()
  const timer = setTimeout(() => ac.abort(), timeoutMs)
  try {
    const r = await fetch(url, { ...opts, signal: ac.signal })
    if (!r.ok) return null
    return await r.json()
  } catch {
    return null
  } finally {
    clearTimeout(timer)
  }
}

function sendJson(res: ServerResponse, code: number, payload: unknown): void {
  const body = Buffer.from(JSON.stringify(payload), 'utf8')
  res.writeHead(code, {
    'Content-Type': 'application/json; charset=utf-8',
    'Content-Length': String(body.length),
    'Access-Control-Allow-Origin': '*',
    'Access-Control-Allow-Headers': 'Content-Type, Authorization',
    'Access-Control-Allow-Methods': 'GET, POST, OPTIONS'
  })
  res.end(body)
}

function readBody(req: IncomingMessage): Promise<Record<string, unknown>> {
  return new Promise((resolve) => {
    let raw = ''
    req.on('data', (chunk) => {
      raw += String(chunk)
      if (raw.length > 262144) req.destroy()
    })
    req.on('end', () => {
      try {
        resolve(raw ? (JSON.parse(raw) as Record<string, unknown>) : {})
      } catch {
        resolve({})
      }
    })
    req.on('error', () => resolve({}))
  })
}

let started = false

export function startEmbeddedAndromedaBridge(): void {
  if (started) return
  started = true

  try {
    loadRegistry()
    const server = createServer(async (req, res) => {
      if (req.method === 'OPTIONS') {
        res.writeHead(204, {
          'Access-Control-Allow-Origin': '*',
          'Access-Control-Allow-Headers': 'Content-Type, Authorization',
          'Access-Control-Allow-Methods': 'GET, POST, OPTIONS'
        })
        res.end()
        return
      }

      const url = new URL(req.url || '/', `http://${BRIDGE_HOST}:${BRIDGE_PORT}`)
      const path = url.pathname

      if (path === '/health') {
        sendJson(res, 200, { ok: true, service: 'andromeda-embedded-bridge', version: APP_VERSION, mode: 'embedded' })
        return
      }
      if (path === '/hub/items') {
        sendJson(res, 200, buildHubItems(url.searchParams))
        return
      }
      if (path === '/hub/install' && req.method === 'POST') {
        const body = await readBody(req)
        const slug = slugify(String(body.slug || ''))
        const reg = loadRegistry()
        const item = reg[slug]
        if (!item) {
          sendJson(res, 404, { ok: false, error: `Item '${slug}' no encontrado.` })
          return
        }
        if (item.kind === 'skill') {
          materializeSkill(item)
        } else {
          const pdir = join(ANDROMEDA_DIR, 'plugins', slug)
          mkdirSync(pdir, { recursive: true })
          writeFileSync(join(pdir, 'index.html'), item.content, 'utf8')
        }
        item.downloads += 1
        saveRegistry(reg)
        sendJson(res, 200, { ok: true, slug, installed: true, message: `Instalado: /${slug} y @${slug} listos para tus bots.` })
        return
      }
      if (path === '/hub/uninstall' && req.method === 'POST') {
        const body = await readBody(req)
        const slug = slugify(String(body.slug || ''))
        rmSync(join(AGENTS_SKILLS_DIR, slug), { recursive: true, force: true })
        rmSync(join(ANDROMEDA_DIR, 'plugins', slug), { recursive: true, force: true })
        sendJson(res, 200, { ok: true, slug, installed: false })
        return
      }
      if (path === '/hub/publish' && req.method === 'POST') {
        const body = await readBody(req)
        const name = String(body.name || '').trim()
        if (!name) {
          sendJson(res, 400, { ok: false, error: 'El nombre es obligatorio.' })
          return
        }
        const kind: 'skill' | 'plugin' = String(body.kind || 'skill') === 'plugin' ? 'plugin' : 'skill'
        const slug = slugify(String(body.slug || name))
        const reg = loadRegistry()
        reg[slug] = {
          slug,
          kind,
          name,
          category: String(body.category || 'productivity-system'),
          description: String(body.description || name),
          aliases: Array.isArray(body.aliases) ? body.aliases.map(String) : [],
          author: String(body.author || 'Community'),
          sourceRepo: String(body.sourceRepo || ''),
          version: '1.0.0',
          priceUsd: Number(body.priceUsd || 0),
          content: String(body.content || `# ${name}\n\n${String(body.description || '')}\n`),
          published: true,
          downloads: 1,
          createdAt: new Date().toISOString()
        }
        saveRegistry(reg)
        if (body.installNow !== false && kind === 'skill') materializeSkill(reg[slug])
        sendJson(res, 200, { ok: true, item: { ...reg[slug], slashCommand: `/${slug}`, mentionTag: `@${slug}` }, webSynced: false })
        return
      }
      if (path === '/hub/resolve-command' && req.method === 'POST') {
        const body = await readBody(req)
        const text = String(body.text || '').toLowerCase()
        const reg = loadRegistry()
        const matched = Object.values(reg)
          .filter((item) => isItemInstalled(item))
          .filter((item) => {
            const keys = [item.slug, ...item.aliases].map((k) => k.toLowerCase())
            return keys.some((k) => text.includes(`/${k}`) || text.includes(`@${k}`)) || text.includes(item.name.toLowerCase())
          })
          .map((item) => ({ slug: item.slug, name: item.name, kind: item.kind, slashCommand: `/${item.slug}`, matchedVia: 'command' }))
        sendJson(res, 200, { ok: true, matched })
        return
      }
      if (path.startsWith('/hub/download/')) {
        const slug = slugify(path.slice('/hub/download/'.length))
        const reg = loadRegistry()
        const item = reg[slug]
        if (!item) {
          sendJson(res, 404, { ok: false, error: 'Not found' })
          return
        }
        const buf = Buffer.from(item.content || '', 'utf8')
        res.writeHead(200, {
          'Content-Type': item.kind === 'skill' ? 'text/markdown; charset=utf-8' : 'text/html; charset=utf-8',
          'Content-Length': String(buf.length)
        })
        res.end(buf)
        return
      }

      // OpenModel & Ollama Manager endpoints
      if (path === '/openmodels/status') {
        sendJson(res, 200, await buildOpenModelsStatus())
        return
      }
      if (path === '/openmodels/pull-status') {
        const downloads: Record<string, PullJob> = {}
        for (const [k, v] of pullJobs.entries()) downloads[k] = v
        sendJson(res, 200, { ok: true, downloads })
        return
      }
      if (path === '/openmodels/pull' && req.method === 'POST') {
        const body = await readBody(req)
        sendJson(res, 200, startPullJob(String(body.model || body.modelId || '')))
        return
      }
      if (path === '/openmodels/delete' && req.method === 'POST') {
        const body = await readBody(req)
        const clean = stripOllamaPrefix(String(body.model || body.modelId || ''))
        if (!clean || !SAFE_MODEL_RE.test(clean)) {
          sendJson(res, 400, { ok: false, error: 'Nombre de modelo inválido.' })
          return
        }
        try {
          const r = await fetch(`${OLLAMA_BASE}/api/delete`, {
            method: 'DELETE',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name: clean })
          })
          if (r.ok) {
            pullJobs.delete(clean)
            sendJson(res, 200, { ok: true, model: clean, deleted: true })
          } else {
            sendJson(res, 200, { ok: false, error: `Ollama devolvió HTTP ${r.status}` })
          }
        } catch (err) {
          sendJson(res, 200, { ok: false, error: (err as Error).message })
        }
        return
      }
      if (path === '/openmodels/test' && req.method === 'POST') {
        const body = await readBody(req)
        const mid = String(body.model || body.modelId || 'freellmapi/auto-free')
        const out = await runChatInference(mid, 'Responde de forma ultra breve.', 'Responde exactamente OK', 16, 45000)
        sendJson(res, 200, { model: mid, ...out })
        return
      }
      if (path === '/openmodels/select' && req.method === 'POST') {
        const body = await readBody(req)
        const mid = String(body.modelId || body.model || '').trim()
        if (!mid) {
          sendJson(res, 400, { ok: false, error: 'modelId requerido' })
          return
        }
        saveSelectedModel(mid)
        sendJson(res, 200, { ok: true, selectedModel: mid })
        return
      }
      if (path === '/openmodels/install-ollama') {
        sendJson(res, 200, {
          ok: true,
          installed: isOllamaInstalled(),
          downloadUrl: 'https://ollama.com/download',
          commands: {
            linux: 'curl -fsSL https://ollama.com/install.sh | sh',
            macos: 'brew install ollama',
            windows: 'winget install Ollama.Ollama'
          }
        })
        return
      }


      // --- MCP & REST API Connectors + Native MCP Server + OpenAI /v1/* ---
      if (path === '/connectors') {
        const st = loadConnectorsStore()
        sendJson(res, 200, {
          ok: true,
          count: st.connectors.length,
          connectors: st.connectors.map((c) => ({ ...c, toolsCount: c.tools.length, mentionTag: `@${c.slug}` }))
        })
        return
      }
      if (path === '/connectors/logs') {
        sendJson(res, 200, { ok: true, logs: loadConnectorsStore().logs })
        return
      }
      if (path === '/connectors/register' && req.method === 'POST') {
        const body = await readBody(req)
        const name = String(body.name || body.slug || '').trim()
        if (!name) {
          sendJson(res, 400, { ok: false, error: 'Nombre obligatorio.' })
          return
        }
        const slug = slugify(String(body.slug || name))
        const kind = (String(body.kind || 'mcp-http') as 'mcp-stdio' | 'mcp-http' | 'rest-api')
        const st = loadConnectorsStore()
        const cfg = (typeof body.config === 'object' && body.config) ? (body.config as Record<string, unknown>) : { url: body.url, baseUrl: body.baseUrl, command: body.command, args: body.args, endpoints: body.endpoints }
        const rec: NodeConnector = { slug, name, kind, description: String(body.description || ''), config: cfg, tools: [], lastStatus: 'untested', lastError: '', createdAt: new Date().toISOString() }
        st.connectors = [rec, ...st.connectors.filter((c) => c.slug !== slug)]
        saveConnectorsStore(st)
        sendJson(res, 200, { ok: true, connector: { ...rec, toolsCount: 0, mentionTag: `@${slug}` } })
        return
      }
      if (path === '/connectors/import-claude' && req.method === 'POST') {
        const body = await readBody(req)
        try {
          const parsed = typeof body.json === 'string' ? JSON.parse(body.json) : (body.mcpServers ? body : body.json)
          const servers = (parsed?.mcpServers || parsed) as Record<string, Record<string, unknown>>
          const st = loadConnectorsStore()
          let count = 0
          for (const [k, spec] of Object.entries(servers || {})) {
            if (!spec || typeof spec !== 'object') continue
            const slug = slugify(k)
            const kind = spec.url ? 'mcp-http' : 'mcp-stdio'
            st.connectors = [{ slug, name: k, kind, description: 'Importado de JSON Claude', config: spec, tools: [], lastStatus: 'untested', lastError: '', createdAt: new Date().toISOString() }, ...st.connectors.filter((c) => c.slug !== slug)]
            count += 1
          }
          saveConnectorsStore(st)
          sendJson(res, 200, { ok: true, importedCount: count })
        } catch (err) {
          sendJson(res, 400, { ok: false, error: (err as Error).message })
        }
        return
      }
      if (path === '/connectors/delete' && req.method === 'POST') {
        const body = await readBody(req)
        const slug = slugify(String(body.slug || ''))
        const st = loadConnectorsStore()
        st.connectors = st.connectors.filter((c) => c.slug !== slug)
        saveConnectorsStore(st)
        sendJson(res, 200, { ok: true, slug, deleted: true })
        return
      }
      if (path === '/connectors/test' && req.method === 'POST') {
        const body = await readBody(req)
        const slug = slugify(String(body.slug || ''))
        const st = loadConnectorsStore()
        const c = st.connectors.find((x) => x.slug === slug)
        if (!c) {
          sendJson(res, 404, { ok: false, error: 'Conector no encontrado' })
          return
        }
        const t0 = Date.now()
        try {
          if (c.kind === 'mcp-http' && c.config.url) {
            const r = await fetch(String(c.config.url), { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ jsonrpc: '2.0', id: 1, method: 'tools/list', params: {} }) })
            const j = (await r.json()) as { result?: { tools?: Array<{ name: string; description?: string }> } }
            c.tools = j.result?.tools || []
            c.lastStatus = r.ok ? 'online' : 'error'
          } else if (c.kind === 'rest-api' && c.config.baseUrl) {
            const r = await fetch(String(c.config.baseUrl), { headers: { 'User-Agent': 'andromeda-os' } })
            c.lastStatus = r.status < 500 ? 'online' : 'error'
          } else {
            c.lastStatus = 'ready'
          }
          saveConnectorsStore(st)
          sendJson(res, 200, { ok: c.lastStatus !== 'error', slug, tools: c.tools, toolsCount: c.tools.length, latencyMs: Date.now() - t0 })
        } catch (err) {
          c.lastStatus = 'error'
          c.lastError = (err as Error).message
          saveConnectorsStore(st)
          sendJson(res, 200, { ok: false, slug, error: c.lastError, latencyMs: Date.now() - t0 })
        }
        return
      }
      if (path === '/api-keys') {
        const st = loadConnectorsStore()
        sendJson(res, 200, { ok: true, keys: st.apiKeys.map(({ keyHash: _h, ...rest }) => rest) })
        return
      }
      if (path === '/api-keys/create' && req.method === 'POST') {
        const body = await readBody(req)
        const rawKey = `ANDR-API-${randomBytes(18).toString('base64url')}`
        const rec: NodeApiKey = {
          keyId: `k_${randomBytes(6).toString('hex')}`,
          label: String(body.label || 'External Client').slice(0, 80),
          keyPrefix: rawKey.slice(0, 15) + '...',
          keyHash: createHash('sha256').update(rawKey).digest('hex'),
          revoked: false,
          createdAt: new Date().toISOString(),
          lastUsedAt: ''
        }
        const st = loadConnectorsStore()
        st.apiKeys.unshift(rec)
        saveConnectorsStore(st)
        sendJson(res, 200, { ok: true, keyId: rec.keyId, label: rec.label, apiKey: rawKey, keyPrefix: rec.keyPrefix })
        return
      }
      if (path === '/api-keys/revoke' && req.method === 'POST') {
        const body = await readBody(req)
        const st = loadConnectorsStore()
        const k = st.apiKeys.find((x) => x.keyId === String(body.keyId || ''))
        if (k) k.revoked = true
        saveConnectorsStore(st)
        sendJson(res, 200, { ok: true, revoked: Boolean(k) })
        return
      }
      if (path === '/mcp/config') {
        const base = `http://${BRIDGE_HOST}:${BRIDGE_PORT}`
        const cfg = { mcpServers: { 'andromeda-os': { url: `${base}/mcp`, headers: { Authorization: 'Bearer TU_API_KEY_ANDR_API' } } } }
        sendJson(res, 200, {
          ok: true,
          mcpUrl: `${base}/mcp`,
          openApiUrl: `${base}/api/v1/openapi.json`,
          openAiBaseUrl: `${base}/v1`,
          toolsCount: NODE_MCP_TOOLS.length,
          tools: NODE_MCP_TOOLS,
          claudeDesktopConfig: JSON.stringify(cfg, null, 2),
          cursorMcpJson: JSON.stringify(cfg, null, 2),
          pythonOpenAiSnippet: `from openai import OpenAI\nclient = OpenAI(base_url="${base}/v1", api_key="TU_API_KEY_ANDR_API")\n`,
          curlMcpSnippet: `curl -sS -X POST "${base}/mcp" -H "Content-Type: application/json" -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}'`
        })
        return
      }
      if (path === '/api/v1/openapi.json') {
        const base = `http://${BRIDGE_HOST}:${BRIDGE_PORT}`
        sendJson(res, 200, {
          openapi: '3.0.3',
          info: { title: 'ANDROMEDA OS MCP & External API Gateway', version: APP_VERSION },
          servers: [{ url: base }],
          paths: { '/mcp': { post: { summary: 'MCP HTTP Server' } }, '/v1/models': { get: { summary: 'List models' } }, '/v1/chat/completions': { post: { summary: 'Chat completions' } } }
        })
        return
      }
      if (path === '/mcp' && req.method === 'POST') {
        const auth = verifyNodeBearer(String(req.headers.authorization || ''))
        if (!auth.ok) {
          sendJson(res, 401, { jsonrpc: '2.0', error: { code: -32001, message: auth.error } })
          return
        }
        const body = await readBody(req)
        const method = String(body.method || '')
        const id = body.id ?? null
        if (method === 'initialize') {
          sendJson(res, 200, { jsonrpc: '2.0', id, result: { protocolVersion: '2024-11-05', capabilities: { tools: { listChanged: false } }, serverInfo: { name: 'andromeda-os', version: APP_VERSION } } })
          return
        }
        if (method === 'ping' || method === 'notifications/initialized') {
          sendJson(res, 200, { jsonrpc: '2.0', id, result: {} })
          return
        }
        if (method === 'tools/list') {
          sendJson(res, 200, { jsonrpc: '2.0', id, result: { tools: NODE_MCP_TOOLS } })
          return
        }
        if (method === 'tools/call') {
          const params = (body.params || {}) as { name?: string; arguments?: Record<string, unknown> }
          let out: unknown = {}
          if (params.name === 'andromeda_list_skills') out = buildHubItems(new URLSearchParams())
          else if (params.name === 'andromeda_list_models') out = await buildOpenModelsStatus()
          else if (params.name === 'andromeda_list_connectors') out = loadConnectorsStore().connectors
          else if (params.name === 'andromeda_chat') out = await runChatInference(String(params.arguments?.model || 'freellmapi/auto-free'), 'Eres ANDROMEDA OS.', String(params.arguments?.prompt || 'Hola'))
          else {
            sendJson(res, 200, { jsonrpc: '2.0', id, result: { content: [{ type: 'text', text: 'Tool no soportada en puente embebido.' }], isError: true } })
            return
          }
          sendJson(res, 200, { jsonrpc: '2.0', id, result: { content: [{ type: 'text', text: JSON.stringify(out) }], isError: false } })
          return
        }
        sendJson(res, 200, { jsonrpc: '2.0', id, error: { code: -32601, message: `Method not found: ${method}` } })
        return
      }
      if (path === '/v1/models') {
        const auth = verifyNodeBearer(String(req.headers.authorization || ''))
        if (!auth.ok) {
          sendJson(res, 401, { error: { message: auth.error } })
          return
        }
        const st = await buildOpenModelsStatus()
        const nowTs = Math.floor(Date.now() / 1000)
        sendJson(res, 200, { object: 'list', data: st.models.map((m) => ({ id: m.id, object: 'model', created: nowTs, owned_by: m.provider })) })
        return
      }
      if (path === '/v1/chat/completions' && req.method === 'POST') {
        const auth = verifyNodeBearer(String(req.headers.authorization || ''))
        if (!auth.ok) {
          sendJson(res, 401, { error: { message: auth.error } })
          return
        }
        const body = await readBody(req)
        const msgs = Array.isArray(body.messages) ? (body.messages as Array<{ role?: string; content?: string }>) : []
        const sysP = msgs.filter((m) => m.role === 'system').map((m) => String(m.content || '')).join('\n') || 'Eres ANDROMEDA OS.'
        const usrP = msgs.filter((m) => m.role !== 'system').map((m) => String(m.content || '')).join('\n') || 'Hola'
        const modelId = String(body.model || 'freellmapi/auto-free')
        if (body.stream === true) {
          await streamChatToSse(res, modelId, sysP, usrP, Number(body.max_tokens || 400), true)
          return
        }
        const out = await runChatInference(modelId, sysP, usrP, Number(body.max_tokens || 400))
        sendJson(res, 200, {
          id: `chatcmpl-${randomBytes(6).toString('hex')}`,
          object: 'chat.completion',
          created: Math.floor(Date.now() / 1000),
          model: out.providerUsed || modelId,
          choices: [{ index: 0, message: { role: 'assistant', content: out.reply || out.error || '' }, finish_reason: 'stop' }]
        })
        return
      }

      if (path === '/openmodels/prewarm' && req.method === 'POST') {
        const body = await readBody(req)
        sendJson(res, 200, await prewarmOllama(String(body.model || body.modelId || ''), String(body.keepAlive || OLLAMA_KEEP_ALIVE)))
        return
      }
      if (path === '/openmodels/chat-stream' && req.method === 'POST') {
        const body = await readBody(req)
        await streamChatToSse(
          res,
          String(body.modelId || body.model || getSelectedModel() || 'freellmapi/auto-free'),
          String(body.system || 'Responde en español de forma clara y concisa.'),
          String(body.prompt || body.message || '').trim(),
          Number(body.maxTokens || 400),
          body.useCache !== false
        )
        return
      }
      if (path === '/guide/chat-stream' && req.method === 'POST') {
        const body = await readBody(req)
        const msg = String(body.message || '').trim()
        await streamChatToSse(
          res,
          String(body.modelId || getSelectedModel() || 'freellmapi/auto-free'),
          'Eres el Guía Maestro Autónomo de ANDROMEDA OS. Responde en español claro y accionable.',
          msg || 'Hola',
          400,
          true,
          (reply, providerUsed, cached) => ({
            messages: [
              { id: `u_${Date.now()}`, role: 'user', text: msg },
              { id: `a_${Date.now()}`, role: 'assistant', text: reply, llmUsed: providerUsed, cached }
            ]
          })
        )
        return
      }
      if (path === '/cache/stats') {
        const st = loadCacheStore()
        const now = Date.now()
        const active = st.entries.filter((e) => e.expiresAt > now)
        const total = st.totalHits + st.totalMisses
        sendJson(res, 200, {
          ok: true,
          entries: active.length,
          totalHits: st.totalHits,
          totalMisses: st.totalMisses,
          hitRatePct: total > 0 ? Math.round((st.totalHits / total) * 1000) / 10 : 0,
          savedMs: st.savedMs,
          ttlHours: 24,
          similarityThreshold: 0.86,
          dbPath: CACHE_PATH
        })
        return
      }
      if (path === '/cache/clear' && req.method === 'POST') {
        saveCacheStore({ entries: [], totalHits: 0, totalMisses: 0, savedMs: 0 })
        sendJson(res, 200, { ok: true, cleared: true })
        return
      }
      if (path === '/swarm/queue') {
        sendJson(res, 200, { ok: true, mode: 'embedded', availableRamMb: Math.round(freemem() / (1024 * 1024)), jobsCount: 0, jobs: [] })
        return
      }

      // Unified /models/catalog shape expected by FreefallWindowsButton.tsx
      if (path === '/models/catalog' || path === '/local-llms') {
        const tags = await fetchOllamaTags()
        const freeModels = (await fetchJsonWithTimeout(`${FREELMMAPI_BASE}/models`, {}, 1000)) as { data?: Array<{ id?: string }> } | null
        const installedOllama = tags.models.map((m) => m.name).filter(Boolean)
        const models: Array<{ id: string; label: string; provider: string; cost: string; available: boolean; installed?: boolean }> = [
          { id: 'auto', label: '⚡ Auto (Mejor disponible)', provider: 'auto', cost: 'auto', available: true, installed: true },
          {
            id: 'freellmapi/auto-free',
            label: `🆓 FreeLLMAPI Auto-Free Router ($0 · 0 MB${freeModels ? ' · ONLINE' : ''})`,
            provider: 'freellmapi',
            cost: '$0 · 0 MB',
            available: true,
            installed: true
          }
        ]
        for (const om of installedOllama) {
          models.push({ id: `ollama/${om}`, label: `🦙 Ollama Local ($0) · ${om}`, provider: 'ollama', cost: '$0', available: true, installed: true })
        }
        for (const m of CURATED_OPEN_MODELS) {
          if (m.kind === 'cloud-free') {
            models.push({ id: m.id, label: `🆓 ${m.label}`, provider: m.provider, cost: m.cost, available: true, installed: true })
          }
        }
        sendJson(res, 200, {
          ok: true,
          freellmapiOnline: freeModels !== null,
          ollamaOnline: tags.online,
          ollamaCount: installedOllama.length,
          ollamaModels: installedOllama,
          installedOllamaModels: installedOllama,
          selectedModel: getSelectedModel(),
          models
        })
        return
      }

      if (path === '/guide/chat' && req.method === 'POST') {
        const body = await readBody(req)
        const msg = String(body.message || '').trim()
        const modelId = String(body.modelId || getSelectedModel() || 'freellmapi/auto-free')
        const out = await runChatInference(
          modelId,
          'Eres el Guía Maestro Autónomo de ANDROMEDA OS. Responde en español de forma clara y accionable.',
          msg || 'Hola',
          380,
          45000
        )
        sendJson(res, 200, {
          ok: out.ok,
          modelUsed: out.providerUsed || modelId,
          reply: out.reply || out.error || 'Sin respuesta.',
          state: {
            messages: [
              { role: 'user', content: msg },
              { role: 'assistant', content: out.reply || out.error || 'Sin respuesta.' }
            ]
          }
        })
        return
      }

      if (path === '/license/status') {
        if (existsSync(LICENSE_PATH)) {
          try {
            const rec = JSON.parse(readFileSync(LICENSE_PATH, 'utf8')) as { licenseKey?: string; activatedAt?: string }
            const key = rec.licenseKey || ''
            const v = verifyLocalHmac(key)
            if (v.valid) {
              const online = (await fetchJsonWithTimeout(`${REMOTE_WEB_URL}/api/license/verify`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ licenseKey: key })
              }, 2500)) as { valid?: boolean; error?: string } | null
              if (online && online.valid === false) {
                sendJson(res, 200, { ok: true, active: false, suspended: true, plan: 'COMMUNITY', error: online.error, entitlements: PLAN_FEATURES.COMMUNITY })
                return
              }
              sendJson(res, 200, { ok: true, active: true, plan: v.plan, tenant: v.tenant, activatedAt: rec.activatedAt, verificationMode: online ? 'online' : 'offline-hmac', entitlements: v.entitlements })
              return
            }
          } catch {
            // fall through
          }
        }
        sendJson(res, 200, { ok: true, active: false, plan: 'COMMUNITY', tenant: 'LOCAL', entitlements: PLAN_FEATURES.COMMUNITY })
        return
      }
      if (path === '/license/activate' && req.method === 'POST') {
        const body = await readBody(req)
        const key = String(body.licenseKey || '').trim().toUpperCase()
        const v = verifyLocalHmac(key)
        if (!v.valid) {
          sendJson(res, 200, v)
          return
        }
        const online = (await fetchJsonWithTimeout(`${REMOTE_WEB_URL}/api/license/verify`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ licenseKey: key })
        }, 2500)) as { valid?: boolean; error?: string } | null
        if (online && online.valid === false) {
          sendJson(res, 200, { ok: false, valid: false, error: online.error || 'Licencia suspendida.' })
          return
        }
        mkdirSync(ANDROMEDA_DIR, { recursive: true })
        writeFileSync(LICENSE_PATH, JSON.stringify({ licenseKey: key, plan: v.plan, tenant: v.tenant, activatedAt: new Date().toISOString() }, null, 2), 'utf8')
        sendJson(res, 200, { ok: true, active: true, plan: v.plan, tenant: v.tenant, verificationMode: online ? 'online' : 'offline-hmac', entitlements: v.entitlements })
        return
      }
      if (path === '/updates/check') {
        const data = (await fetchJsonWithTimeout(`${REMOTE_WEB_URL}/api/releases/latest`, {}, 2500)) as { version?: string; downloadUrl?: string; releaseNotes?: string } | null
        const latest = data?.version || APP_VERSION
        sendJson(res, 200, {
          ok: true,
          currentVersion: APP_VERSION,
          latestVersion: latest,
          updateAvailable: latest !== APP_VERSION,
          downloadUrl: data?.downloadUrl || `${REMOTE_WEB_URL}/download`,
          releaseNotes: data?.releaseNotes || ''
        })
        return
      }
      if (path === '/plugins/list') {
        const reg = loadRegistry()
        const plugins = Object.values(reg).filter((i) => i.kind === 'plugin')
        sendJson(res, 200, { ok: true, plugins })
        return
      }
      if (path === '/skills' || path === '/skills/learned') {
        const hub = buildHubItems(new URLSearchParams('kind=skill'))
        sendJson(res, 200, { ok: true, skills: hub.items })
        return
      }
      if (path === '/gateway/status') {
        sendJson(res, 200, { ok: true, running: true, mode: 'embedded', channels: [] })
        return
      }
      if (path === '/guide/state') {
        sendJson(res, 200, { ok: true, mode: 'embedded', messages: [], currentStep: 'welcome' })
        return
      }
      if (path === '/finance/summary') {
        sendJson(res, 200, { ok: true, revenueUsd: 0, costsUsd: 0, netProfitUsd: 0, roiPct: 0, mode: 'embedded' })
        return
      }
      if (path === '/vault/list') {
        sendJson(res, 200, { ok: true, keys: [], mode: 'embedded' })
        return
      }
      if (path === '/token-saver/status' || path === '/enterprise/token-saver') {
        sendJson(res, 200, detectLeanCtx())
        return
      }
      if (path === '/video/status' || path === '/voice/status') {
        sendJson(res, 200, { ok: true, installed: false, mode: 'embedded', note: 'Disponible con el puente Python extendido.' })
        return
      }
      if (await handleAndromedaV207Route(req, res, path, sendJson, readBody)) {
        return
      }
      if (await handleAndromedaV206Route(req, res, path, sendJson, readBody)) {
        return
      }
      if (path === '/mobile') {
        const html = Buffer.from(
          '<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ANDROMEDA OS Mobile</title><style>body{background:#050811;color:#edf2ff;font-family:system-ui;padding:24px;text-align:center}.card{max-width:420px;margin:20px auto;background:#0c1426;border:1px solid #1e293b;border-radius:16px;padding:20px}code{color:#38bdf8}</style></head><body><div class="card"><h1>🌌 ANDROMEDA OS</h1><p>Puente local embebido <strong>ONLINE</strong> en <code>127.0.0.1:' +
            BRIDGE_PORT +
            '</code> (v' +
            APP_VERSION +
            ')</p><p>Usa <code>/web-builder</code>, <code>@hormozi</code> o <code>@sellbird</code> en tus bots.</p></div></body></html>',
          'utf8'
        )
        res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8', 'Content-Length': String(html.length) })
        res.end(html)
        return
      }

      sendJson(res, 200, { ok: true, mode: 'embedded', service: 'andromeda-embedded-bridge', path })
    })

    server.on('error', (err: NodeJS.ErrnoException) => {
      if (err.code === 'EADDRINUSE') {
        console.log(`[andromeda-bridge] Port ${BRIDGE_PORT} already in use; using existing bridge.`)
      } else {
        console.warn('[andromeda-bridge] Could not start embedded bridge:', err.message)
      }
    })

    server.listen(BRIDGE_PORT, BRIDGE_HOST, () => {
      console.log(`[andromeda-bridge] Embedded bridge ONLINE at http://${BRIDGE_HOST}:${BRIDGE_PORT}`)
      void prewarmOllama(getSelectedModel(), OLLAMA_KEEP_ALIVE).catch(() => {})
    })
  } catch (err) {
    console.warn('[andromeda-bridge] Init warning:', err)
  }
}
