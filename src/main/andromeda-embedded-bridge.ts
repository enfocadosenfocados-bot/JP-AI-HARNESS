import { createHmac } from 'node:crypto'
import { existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { createServer, type IncomingMessage, type ServerResponse } from 'node:http'
import { homedir } from 'node:os'
import { join } from 'node:path'

const BRIDGE_HOST = '127.0.0.1'
const BRIDGE_PORT = 4849
const REMOTE_WEB_URL = process.env.ANDROMEDA_WEB_URL || 'http://77.216.162.95:4880'
const LICENSE_SECRET = process.env.ANDROMEDA_LICENSE_SECRET || 'andromeda-os-hmac-v1-signing-secret'
const APP_VERSION = '2.0.1'

const HOME_DIR = homedir()
const ANDROMEDA_DIR = join(HOME_DIR, '.andromeda')
const AGENTS_SKILLS_DIR = join(HOME_DIR, '.agents', 'skills')
const REGISTRY_PATH = join(ANDROMEDA_DIR, 'hub_registry.json')
const LICENSE_PATH = join(ANDROMEDA_DIR, 'license.json')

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

const OFFICIAL_OLLAMA_MODELS = [
  { id: 'qwen2.5-coder:7b', label: 'Qwen 2.5 Coder 7B ($0 local)', size: '~4.7 GB', uncensored: false, pullCmd: 'ollama pull qwen2.5-coder:7b' },
  { id: 'huihui_ai/qwen2.5-abliterate:3b', label: 'Qwen 2.5 Abliterate 3B (Uncensored · $0)', size: '~2.0 GB', uncensored: true, pullCmd: 'ollama pull huihui_ai/qwen2.5-abliterate:3b' },
  { id: 'huihui_ai/qwen2.5-abliterate:7b', label: 'Qwen 2.5 Abliterate 7B (Uncensored · $0)', size: '~4.7 GB', uncensored: true, pullCmd: 'ollama pull huihui_ai/qwen2.5-abliterate:7b' },
  { id: 'dolphin-llama3:8b', label: 'Dolphin Llama 3 8B (Uncensored · $0)', size: '~4.7 GB', uncensored: true, pullCmd: 'ollama pull dolphin-llama3:8b' }
]

const FREE_REMOTE_MODELS = [
  { id: 'opencode/Iceman Free', provider: 'opencode', cost: '$0 Free' },
  { id: 'opencode/MiMo-V2.6-Flash Free', provider: 'opencode', cost: '$0 Free' },
  { id: 'opencode/Muse Ember 1.1 Free', provider: 'opencode', cost: '$0 Free' },
  { id: 'opencode/Nemotron 3.5 Lightning Free', provider: 'opencode', cost: '$0 Free' },
  { id: 'opencode/Nemotron 3.5 Super VL Free', provider: 'opencode', cost: '$0 Free' },
  { id: 'opencode/SubQ Savant 1.4 Free', provider: 'opencode', cost: '$0 Free' },
  { id: 'freellmapi/auto-free', provider: 'freellmapi', cost: '$0 Free Router' }
]

function slugify(s: string): string {
  return s.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 64) || 'custom-item'
}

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
    'Access-Control-Allow-Headers': 'Content-Type',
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
          'Access-Control-Allow-Headers': 'Content-Type',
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
      if (path === '/models/catalog' || path === '/local-llms') {
        const tags = (await fetchJsonWithTimeout('http://127.0.0.1:11434/api/tags', {}, 1000)) as { models?: { name: string }[] } | null
        const installedOllama = (tags?.models || []).map((m) => m.name)
        sendJson(res, 200, {
          ok: true,
          ollamaOnline: tags !== null,
          installedOllamaModels: installedOllama,
          recommendedOllamaModels: OFFICIAL_OLLAMA_MODELS,
          freeRemoteModels: FREE_REMOTE_MODELS,
          note: 'Los modelos locales/uncensored de Ollama pesan ~14-16 GB en total, por eso no vienen dentro del instalador (~160 MB). Instálalos con: ollama pull <modelo>.'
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
        sendJson(res, 200, { ok: true, installed: false, savingsPct: '60-95%', note: 'Instala lean-ctx en Rust para activar ahorro de tokens.' })
        return
      }
      if (path === '/video/status' || path === '/voice/status') {
        sendJson(res, 200, { ok: true, installed: false, mode: 'embedded', note: 'Disponible con el puente Python extendido.' })
        return
      }
      if (path === '/mobile') {
        const html = Buffer.from(
          '<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ANDROMEDA OS Mobile</title><style>body{background:#050811;color:#edf2ff;font-family:system-ui;padding:24px;text-align:center}.card{max-width:420px;margin:20px auto;background:#0c1426;border:1px solid #1e293b;border-radius:16px;padding:20px}code{color:#38bdf8}</style></head><body><div class="card"><h1>🌌 ANDROMEDA OS</h1><p>Puente local embebido <strong>ONLINE</strong> en <code>127.0.0.1:4849</code> (v' +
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
        console.log('[andromeda-bridge] Port 4849 already in use; using existing bridge.')
      } else {
        console.warn('[andromeda-bridge] Could not start embedded bridge:', err.message)
      }
    })

    server.listen(BRIDGE_PORT, BRIDGE_HOST, () => {
      console.log(`[andromeda-bridge] Embedded bridge ONLINE at http://${BRIDGE_HOST}:${BRIDGE_PORT}`)
    })
  } catch (err) {
    console.warn('[andromeda-bridge] Init warning:', err)
  }
}
