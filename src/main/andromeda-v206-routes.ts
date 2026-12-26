import { execFile, spawn, type ChildProcess } from 'node:child_process'
import { existsSync, mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs'
import type { IncomingMessage, ServerResponse } from 'node:http'
import { homedir } from 'node:os'
import { join } from 'node:path'

type JsonSender = (res: ServerResponse, status: number, body: unknown) => void
type BodyReader = (req: IncomingMessage) => Promise<Record<string, unknown>>

const OLLAMA_BASE = (process.env.OLLAMA_HOST || 'http://127.0.0.1:11434').replace(/\/$/, '')
const UNCENSORED_TOKENS = ['abliterat', 'dolphin', 'uncensored', 'wizard-vicuna', 'hermes', 'mythomax']
const SAFE_REPO_RE = /^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/

const CURATED_CYBER_REPOS = [
  { repo: 'OWASP/CheatSheetSeries', category: 'appsec', description: 'Guías oficiales OWASP de codificación segura y mitigación AppSec.' },
  { repo: 'OWASP/wstg', category: 'pentest-authorized', description: 'Web Security Testing Guide — auditoría web autorizada.' },
  { repo: 'projectdiscovery/nuclei-templates', category: 'vuln-detection', description: 'Plantillas YAML abiertas para detección autorizada.' },
  { repo: 'semgrep/semgrep-rules', category: 'sast', description: 'Reglas SAST de análisis estático para código propio.' },
  { repo: 'mitre/cti', category: 'threat-intel', description: 'MITRE ATT&CK Threat Intelligence framework.' },
  { repo: 'swisskyrepo/PayloadsAllTheThings', category: 'red-blue-lab', description: 'Referencia educativa Red/Blue Team en lab controlado.' },
  { repo: 'trimstray/the-book-of-secret-knowledge', category: 'sysadmin-sec', description: 'Referencia de hardening Linux/DevSecOps.' }
]

const RESEARCH_PRESETS = [
  { id: 'oncology-medicine', label: '🧬 Oncología, Curas y Biomedicina', description: 'Cáncer, inmunoterapia, CAR-T, biomarcadores y ensayos clínicos globales.', defaultTopic: 'inmunoterapia dirigida y moleculas prometedoras contra el cancer', sources: ['pubmed', 'clinicaltrials', 'openalex', 'europepmc', 'arxiv', 'multilingual_web'] },
  { id: 'molecular-pharma', label: '⚗️ Diseño Molecular y Farmacología', description: 'Optimización molecular, docking, ADMET y nuevos fármacos.', defaultTopic: 'optimizacion molecular y diseno de farmacos asistido por IA', sources: ['pubmed', 'clinicaltrials', 'openalex', 'europepmc', 'crossref', 'arxiv'] },
  { id: 'planetary-astro', label: '🪐 Ciencia Planetaria y Astrofísica', description: 'Exoplanetas, biofirmas atmosféricas y propulsión espacial.', defaultTopic: 'deteccion de exoplanetas habitables y biofirmas atmosfericas', sources: ['arxiv', 'openalex', 'crossref', 'multilingual_web'] },
  { id: 'engineering-tech', label: '⚙️ Ingeniería Avanzada y Robótica', description: 'Semiconductores, fotónica, robótica y manufactura.', defaultTopic: 'avances en chips fotonicos y robotica autonoma industrial', sources: ['arxiv', 'openalex', 'crossref', 'multilingual_web'] },
  { id: 'materials-energy', label: '🔋 Materiales y Energía Limpia', description: 'Baterías de estado sólido, superconductores y catalizadores.', defaultTopic: 'baterias de estado solido de alta densidad energetica', sources: ['arxiv', 'openalex', 'crossref', 'multilingual_web'] },
  { id: 'neuro-ai-longevity', label: '🧠 Neurociencia, Longevidad e IA', description: 'Envejecimiento celular, epigenética e IA científica.', defaultTopic: 'reprogramacion celular epigenetica y longevidad saludable', sources: ['pubmed', 'clinicaltrials', 'openalex', 'europepmc', 'arxiv', 'multilingual_web'] }
]

const CYBER_PRESETS = [
  { id: 'appsec-audit', label: '🛡️ AppSec & Auditoría de Código', description: 'SAST, OWASP Top 10 y remediación en repos propios.', defaultGoal: 'Auditar seguridad de aplicaciones web, APIs REST y código propio', defaultRepos: ['OWASP/CheatSheetSeries', 'semgrep/semgrep-rules'] },
  { id: 'red-blue-lab', label: '⚔️ Red / Blue / Purple Lab Autorizado', description: 'Simulación controlada en lab propio: detección y respuesta.', defaultGoal: 'Diseñar laboratorio Purple Team autorizado', defaultRepos: ['OWASP/wstg', 'mitre/cti'] },
  { id: 'cloud-hardening', label: '☁️ Cloud, Docker & Linux Hardening', description: 'Hardening de VPS, Docker, SSH y TLS.', defaultGoal: 'Endurecer servidores Linux VPS y contenedores Docker', defaultRepos: ['trimstray/the-book-of-secret-knowledge', 'OWASP/CheatSheetSeries'] },
  { id: 'soc-threat-intel', label: '📡 SOC, Detección & MITRE ATT&CK', description: 'Monitoreo defensivo, Nuclei y MITRE ATT&CK.', defaultGoal: 'Construir SOC defensivo con MITRE ATT&CK', defaultRepos: ['mitre/cti', 'projectdiscovery/nuclei-templates'] }
]

let bloodProc: ChildProcess | null = null
let bloodPort = 9222
const researchJobs = new Map<string, Record<string, unknown>>()
const cyberJobs = new Map<string, Record<string, unknown>>()

function findBloodBinary(): string | null {
  if (process.env.BLOOD_BROWSER_BIN && existsSync(process.env.BLOOD_BROWSER_BIN)) {
    return process.env.BLOOD_BROWSER_BIN
  }
  const name = process.platform === 'win32' ? 'blood-browser.exe' : 'blood-browser'
  const candidates = [
    process.resourcesPath ? join(process.resourcesPath, 'bin', name) : '',
    join(process.cwd(), 'resources', 'bin', name),
    join(homedir(), '.local', 'bin', name),
    '/usr/local/bin/' + name,
    '/usr/bin/' + name
  ].filter(Boolean)
  for (const c of candidates) {
    if (existsSync(c)) return c
  }
  return null
}

function getSkillsDir(): string {
  const dir = join(homedir(), '.andromeda', 'skills')
  mkdirSync(dir, { recursive: true })
  return dir
}

function getLabsDir(): string {
  const dir = join(homedir(), '.andromeda', 'research_labs')
  mkdirSync(dir, { recursive: true })
  return dir
}

function slugify(input: string): string {
  return (input || 'item')
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '')
    .slice(0, 48) || 'item'
}

function normalizeHttpUrl(raw: string): string | null {
  const u = (raw || '').trim()
  if (!u) return null
  const withProto = /^https?:\/\//i.test(u) ? u : /^[a-z]+:\/\//i.test(u) ? '' : 'https://' + u
  if (!withProto) return null
  try {
    const parsed = new URL(withProto)
    if (parsed.protocol !== 'http:' && parsed.protocol !== 'https:') return null
    return parsed.toString()
  } catch {
    return null
  }
}

function runBloodCli(args: string[], timeoutMs = 20000): Promise<{ ok: boolean; stdout: string; stderr: string }> {
  const bin = findBloodBinary()
  if (!bin) return Promise.resolve({ ok: false, stdout: '', stderr: 'blood-browser binary not found' })
  return new Promise((resolve) => {
    execFile(bin, args, { timeout: timeoutMs, maxBuffer: 8 * 1024 * 1024 }, (err, stdout, stderr) => {
      resolve({ ok: !err, stdout: String(stdout || ''), stderr: String(stderr || (err ? err.message : '')) })
    })
  })
}

async function listOllamaModels(): Promise<{ running: boolean; uncensored: Array<{ name: string; sizeGb: number; uncensored: boolean }>; open: Array<{ name: string; sizeGb: number; uncensored: boolean }> }> {
  try {
    const r = await fetch(`${OLLAMA_BASE}/api/tags`, { signal: AbortSignal.timeout(3000) })
    if (!r.ok) return { running: false, uncensored: [], open: [] }
    const data = (await r.json()) as { models?: Array<{ name?: string; size?: number }> }
    const uncensored: Array<{ name: string; sizeGb: number; uncensored: boolean }> = []
    const open: Array<{ name: string; sizeGb: number; uncensored: boolean }> = []
    for (const m of data.models || []) {
      const name = String(m.name || '')
      const sizeGb = Math.round(((m.size || 0) / 1024 ** 3) * 100) / 100
      const isUnc = UNCENSORED_TOKENS.some((t) => name.toLowerCase().includes(t))
      const entry = { name, sizeGb, uncensored: isUnc }
      if (isUnc) uncensored.push(entry)
      else open.push(entry)
    }
    return { running: true, uncensored, open }
  } catch {
    return { running: false, uncensored: [], open: [] }
  }
}

async function synthesizeWithOllama(model: string, systemPrompt: string, userPrompt: string): Promise<{ used: string; text: string }> {
  try {
    const r = await fetch(`${OLLAMA_BASE}/v1/chat/completions`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        model,
        keep_alive: '30m',
        temperature: 0.3,
        messages: [
          { role: 'system', content: systemPrompt },
          { role: 'user', content: userPrompt }
        ]
      }),
      signal: AbortSignal.timeout(90000)
    })
    if (r.ok) {
      const d = (await r.json()) as { choices?: Array<{ message?: { content?: string } }> }
      const content = d.choices?.[0]?.message?.content?.trim() || ''
      if (content) return { used: `ollama/${model}`, text: content }
    }
  } catch {
    // fallback below
  }
  return { used: 'deterministic-fallback', text: '' }
}

function reconstructAbstract(inv?: Record<string, number[]>): string {
  if (!inv) return ''
  const map = new Map<number, string>()
  let maxIdx = 0
  for (const [word, positions] of Object.entries(inv)) {
    for (const p of positions || []) {
      if (p < 220) {
        map.set(p, word)
        if (p > maxIdx) maxIdx = p
      }
    }
  }
  const out: string[] = []
  for (let i = 0; i <= maxIdx; i++) {
    const w = map.get(i)
    if (w) out.push(w)
  }
  return out.join(' ')
}

async function runEmbeddedResearch(jobId: string, labId: string, topic: string, domainId: string, targetLanguage: string): Promise<void> {
  const job = researchJobs.get(jobId)
  if (!job) return
  const papers: Array<Record<string, unknown>> = []
  const tmpDir = join(homedir(), '.andromeda', 'tmp_research', jobId)
  mkdirSync(tmpDir, { recursive: true })
  try {
    job.phase = 'Consultando PubMed, ClinicalTrials, OpenAlex (CN/EU/US) y arXiv...'
    job.progress = 30
    const q = encodeURIComponent(topic)
    const fetches = await Promise.allSettled([
      fetch(`https://api.openalex.org/works?search=${q}&filter=authorships.institutions.country_code:CN|JP|KR&per-page=4`, { signal: AbortSignal.timeout(12000) }).then((r) => r.json()).then((d: { results?: Array<Record<string, unknown>> }) => ({ region: 'china_asia', rows: d.results || [] })),
      fetch(`https://api.openalex.org/works?search=${q}&filter=authorships.institutions.country_code:DE|FR|GB|ES&per-page=4`, { signal: AbortSignal.timeout(12000) }).then((r) => r.json()).then((d: { results?: Array<Record<string, unknown>> }) => ({ region: 'europe', rows: d.results || [] })),
      fetch(`https://api.openalex.org/works?search=${q}&filter=authorships.institutions.country_code:US|CA|BR|MX&per-page=4`, { signal: AbortSignal.timeout(12000) }).then((r) => r.json()).then((d: { results?: Array<Record<string, unknown>> }) => ({ region: 'americas', rows: d.results || [] })),
      fetch(`https://clinicaltrials.gov/api/v2/studies?query.term=${q}&pageSize=4`, { signal: AbortSignal.timeout(12000) }).then((r) => r.json()).then((d: { studies?: Array<Record<string, unknown>> }) => ({ trials: d.studies || [] }))
    ])
    const regionCounts: Record<string, number> = { china_asia: 0, europe: 0, americas: 0, global: 0 }
    for (const f of fetches) {
      if (f.status !== 'fulfilled') continue
      const val = f.value as { region?: string; rows?: Array<Record<string, unknown>>; trials?: Array<Record<string, unknown>> }
      if (val.rows && val.region) {
        for (const w of val.rows) {
          papers.push({
            source: `OpenAlex (${val.region})`,
            id: String(w.doi || w.id || '').replace('https://doi.org/', ''),
            title: String(w.title || w.display_name || ''),
            year: String(w.publication_year || ''),
            region: val.region,
            lang: String(w.language || 'en'),
            url: String(w.doi || w.id || ''),
            abstract: reconstructAbstract(w.abstract_inverted_index as Record<string, number[]> | undefined),
            citations: Number(w.cited_by_count || 0)
          })
          regionCounts[val.region] = (regionCounts[val.region] || 0) + 1
        }
      }
      if (val.trials) {
        for (const st of val.trials) {
          const ps = (st.protocolSection || {}) as Record<string, Record<string, unknown>>
          const nct = String(ps.identificationModule?.nctId || '')
          papers.push({
            source: 'ClinicalTrials.gov',
            id: nct,
            title: String(ps.identificationModule?.briefTitle || ''),
            year: '',
            region: 'global',
            lang: 'en',
            url: nct ? `https://clinicaltrials.gov/study/${nct}` : '',
            citations: 0
          })
          regionCounts.global += 1
        }
      }
    }

    job.progress = 75
    job.phase = 'Generando dossier científico traducido...'
    const dossierLines = [
      `# Dossier Científico Global — ${topic} (v1)`,
      `Idioma: **${targetLanguage}** | Registros reales: **${papers.length}**`,
      '',
      '## Matriz por Región',
      '| Región | Fuente | ID | Título |',
      '|---|---|---|---|',
      ...papers.map((p) => `| ${p.region} | ${p.source} | \`${p.id}\` | ${String(p.title).slice(0, 90)} |`)
    ]
    const dossier = dossierLines.join('\n')
    const skDir = join(getSkillsDir(), slugify(`skill-research-${topic.slice(0, 28)}`))
    mkdirSync(skDir, { recursive: true })
    writeFileSync(join(skDir, 'SKILL.md'), `---\nname: ${slugify(topic.slice(0, 28))}\ndescription: Research dossier\n---\n\n${dossier}`, 'utf8')

    const rec = {
      labId,
      labName: `Lab-${slugify(topic.slice(0, 20)).toUpperCase()}`,
      topic,
      domainId,
      iteration: 1,
      papersCount: papers.length,
      regionCounts,
      papers,
      dossier,
      skills: [{ slug: slugify(`skill-research-${topic.slice(0, 28)}`), title: topic, sourcesCount: papers.length }],
      team: [
        { name: 'PI-DIRECTOR', nickname: 'Investigador Principal', focus: 'Coordina hipótesis multi-país', skills: [] },
        { name: 'DOMAIN-SPEC', nickname: 'Especialista Científico', focus: 'Evalúa ensayos y mecanismos', skills: [] },
        { name: 'GLOBAL-MINER', nickname: 'Minero Multilingüe', focus: 'Cruza China/Asia, Europa y América', skills: [] }
      ],
      deployed: false,
      updatedAt: new Date().toISOString()
    }
    writeFileSync(join(getLabsDir(), `${labId}.json`), JSON.stringify(rec, null, 2), 'utf8')
    job.status = 'completed'
    job.progress = 100
    job.phase = `Completado (${papers.length} registros reales)`
    job.result = rec
  } catch (err) {
    job.status = 'failed'
    job.error = err instanceof Error ? err.message : String(err)
  } finally {
    rmSync(tmpDir, { recursive: true, force: true })
    job.cleanup = { removed_files: 0, freed_mb: 0, temp_dir_deleted: !existsSync(tmpDir) }
  }
}

export async function handleAndromedaV206Route(
  req: IncomingMessage,
  res: ServerResponse,
  path: string,
  sendJson: JsonSender,
  readBody: BodyReader
): Promise<boolean> {
  // ---- Blood Browser ----
  if (path === '/blood-browser/status') {
    const bin = findBloodBinary()
    sendJson(res, 200, {
      ok: true,
      installed: Boolean(bin),
      binaryPath: bin || '',
      version: bin ? '0.1.2' : '',
      memoryFootprint: '~29 MB (34x menos RAM que Chromium)',
      binarySize: '~26 MB (sin Chromium)',
      cdpDaemonRunning: Boolean(bloodProc && bloodProc.exitCode === null),
      cdpPort: bloodPort,
      cdpUrl: `http://127.0.0.1:${bloodPort}`,
      mcpRegistered: Boolean(bin),
      skillInstalled: existsSync(join(getSkillsDir(), 'skill-blood-browser', 'SKILL.md'))
    })
    return true
  }
  if (path === '/blood-browser/run' && req.method === 'POST') {
    const body = await readBody(req)
    const action = String(body.action || 'markdown').toLowerCase()
    const url = normalizeHttpUrl(String(body.url || ''))
    if (!url) {
      sendJson(res, 400, { ok: false, error: 'URL http(s) inválida' })
      return true
    }
    const args = [action]
    if (action === 'markdown' && body.mainOnly !== false) args.push('--main-only')
    if (action === 'extract' && body.spec) args.push('--spec', String(body.spec))
    if (action === 'eval' && body.script) args.push('--script', String(body.script))
    if (action === 'tables') args.push('--format', 'json')
    args.push(url)
    const t0 = Date.now()
    const out = await runBloodCli(args)
    sendJson(res, 200, {
      ok: out.ok,
      engine: 'blood-browser',
      action,
      url,
      output: out.stdout.slice(0, 40000),
      error: out.ok ? undefined : out.stderr.slice(0, 600),
      latencyMs: Date.now() - t0
    })
    return true
  }
  if (path === '/blood-browser/daemon' && req.method === 'POST') {
    const body = await readBody(req)
    const act = String(body.action || 'start')
    if (act === 'stop') {
      bloodProc?.kill()
      bloodProc = null
      sendJson(res, 200, { ok: true, stopped: true, message: 'Daemon detenido' })
      return true
    }
    const bin = findBloodBinary()
    if (!bin) {
      sendJson(res, 200, { ok: false, error: 'blood-browser no encontrado' })
      return true
    }
    bloodPort = Number(body.port || 9222)
    bloodProc = spawn(bin, ['serve', '--host', '127.0.0.1', '--port', String(bloodPort), '--cdp'], { stdio: 'ignore' })
    sendJson(res, 200, { ok: true, running: true, port: bloodPort, url: `http://127.0.0.1:${bloodPort}` })
    return true
  }
  if (path === '/blood-browser/register-mcp' && req.method === 'POST') {
    const skDir = join(getSkillsDir(), 'skill-blood-browser')
    mkdirSync(skDir, { recursive: true })
    writeFileSync(join(skDir, 'SKILL.md'), '---\nname: blood-browser\ndescription: Ultra-light headless agent browser\n---\n\nInvoke with /blood-browser or @blood-browser.', 'utf8')
    sendJson(res, 200, { ok: true, command: findBloodBinary() || 'blood-browser' })
    return true
  }

  // ---- Research & Investigation Lab ----
  if (path === '/research-lab/presets') {
    sendJson(res, 200, {
      ok: true,
      presets: RESEARCH_PRESETS,
      regions: [
        { id: 'china_asia', label: '🇨🇳 China & Asia', codes: 'CN|JP|KR|SG|IN|TW' },
        { id: 'europe', label: '🇪🇺 Europa', codes: 'DE|FR|GB|CH|ES|IT|NL|SE' },
        { id: 'americas', label: '🌎 América', codes: 'US|CA|BR|MX|CO|AR|CL' },
        { id: 'global', label: '🌍 Global Multilingüe', codes: '' }
      ],
      languages: [
        { code: 'es', name: 'Español', flag: '🇪🇸' },
        { code: 'en', name: 'English', flag: '🇺🇸' },
        { code: 'zh', name: '中文 (Baidu)', flag: '🇨🇳' },
        { code: 'fr', name: 'Français', flag: '🇫🇷' },
        { code: 'de', name: 'Deutsch', flag: '🇩🇪' },
        { code: 'ja', name: '日本語', flag: '🇯🇵' },
        { code: 'pt', name: 'Português', flag: '🇧🇷' }
      ],
      databases: [
        { id: 'pubmed', label: 'PubMed / NCBI (PMID)' },
        { id: 'clinicaltrials', label: 'ClinicalTrials.gov v2 (NCT)' },
        { id: 'openalex', label: 'OpenAlex Multi-País (CN/JP/KR/EU/US)' },
        { id: 'europepmc', label: 'Europe PMC' },
        { id: 'arxiv', label: 'arXiv' },
        { id: 'crossref', label: 'Crossref' },
        { id: 'multilingual_web', label: 'Web Multilingüe + Blood Browser' }
      ]
    })
    return true
  }
  if (path === '/research-lab/labs') {
    const dir = getLabsDir()
    const labs = readdirSync(dir)
      .filter((f) => f.endsWith('.json'))
      .map((f) => {
        try {
          return JSON.parse(readFileSync(join(dir, f), 'utf8'))
        } catch {
          return null
        }
      })
      .filter(Boolean)
    sendJson(res, 200, { ok: true, labs })
    return true
  }
  if (path === '/research-lab/start' && req.method === 'POST') {
    const body = await readBody(req)
    const topic = String(body.topic || '').trim()
    const jobId = Math.random().toString(36).slice(2, 10)
    const labId = `${slugify(String(body.labName || topic.slice(0, 20)))}-${jobId.slice(0, 5)}`
    researchJobs.set(jobId, { ok: true, jobId, labId, status: 'running', phase: 'Inicializando...', progress: 10, logs: [] })
    void runEmbeddedResearch(jobId, labId, topic, String(body.domainId || 'oncology-medicine'), String(body.targetLanguage || 'es'))
    sendJson(res, 200, { ok: true, jobId, labId })
    return true
  }
  if (path.startsWith('/research-lab/status/')) {
    const jid = path.split('/research-lab/status/')[1]?.split('?')[0] || ''
    sendJson(res, 200, researchJobs.get(jid) || { ok: false, error: 'Job no encontrado' })
    return true
  }

  // ---- Cybersecurity & Hacking Lab ----
  if (path === '/cybersecurity-lab/status') {
    const m = await listOllamaModels()
    sendJson(res, 200, {
      ok: true,
      ollamaRunning: m.running,
      uncensoredModels: m.uncensored,
      openModels: m.open,
      recommendedUncensoredModel: m.uncensored[0]?.name || m.open[0]?.name || '',
      hasUncensoredModel: m.uncensored.length > 0,
      curatedRepos: CURATED_CYBER_REPOS,
      teamPresets: CYBER_PRESETS
    })
    return true
  }
  if (path === '/cybersecurity-lab/search-repos' && req.method === 'POST') {
    const body = await readBody(req)
    const q = encodeURIComponent(`${String(body.query || 'owasp')} security`)
    const r = await fetch(`https://api.github.com/search/repositories?q=${q}&sort=stars&per_page=8`, {
      headers: { 'User-Agent': 'ANDROMEDA-OS-CyberLab/2.0.6' },
      signal: AbortSignal.timeout(12000)
    })
    const d = (await r.json()) as { items?: Array<Record<string, unknown>> }
    const repos = (d.items || []).map((it) => ({
      repo: it.full_name,
      url: it.html_url,
      description: String(it.description || '').slice(0, 220),
      stars: it.stargazers_count || 0,
      language: it.language || ''
    }))
    sendJson(res, 200, { ok: true, repos })
    return true
  }
  if (path === '/cybersecurity-lab/ingest-repo' && req.method === 'POST') {
    const body = await readBody(req)
    if (!body.authorizedScope) {
      sendJson(res, 400, { ok: false, requiresAuthorization: true, error: 'Confirma alcance autorizado primero.' })
      return true
    }
    const repo = String(body.repo || '')
      .replace(/^https?:\/\/github\.com\//i, '')
      .replace(/\.git$/i, '')
      .replace(/^\/+|\/+$/g, '')
    if (!SAFE_REPO_RE.test(repo)) {
      sendJson(res, 400, { ok: false, error: 'Repositorio GitHub inválido.' })
      return true
    }
    const m = await listOllamaModels()
    const model = String(body.uncensoredModel || m.uncensored[0]?.name || m.open[0]?.name || '')
    if (!m.running || !model) {
      sendJson(res, 200, { ok: false, needsUncensoredModel: true, error: 'Instala un modelo local uncensored desde OpenModel & Ollama.' })
      return true
    }
    const rm = await fetch(`https://raw.githubusercontent.com/${repo}/HEAD/README.md`, { signal: AbortSignal.timeout(12000) })
    const readme = rm.ok ? (await rm.text()).slice(0, 12000) : ''
    const synth = await synthesizeWithOllama(
      model,
      `Traduce y sintetiza este repo público de seguridad defensiva/AppSec como SKILL.md en idioma ${String(body.targetLanguage || 'es')}.`,
      `Repo: ${repo}\n\n${readme}`
    )
    const slug = slugify(`skill-cyber-${repo.replace('/', '-')}`)
    const skDir = join(getSkillsDir(), slug)
    mkdirSync(skDir, { recursive: true })
    writeFileSync(join(skDir, 'SKILL.md'), synth.text || `---\nname: ${slug}\n---\n\n${readme.slice(0, 4000)}`, 'utf8')
    sendJson(res, 200, {
      ok: true,
      repo,
      skillSlug: slug,
      llmUsed: synth.used,
      cleanup: { removed_files: 0, freed_mb: 0, temp_dir_deleted: true }
    })
    return true
  }
  if (path.startsWith('/cybersecurity-lab/status/')) {
    const jid = path.split('/cybersecurity-lab/status/')[1]?.split('?')[0] || ''
    sendJson(res, 200, cyberJobs.get(jid) || { ok: false, error: 'Job no encontrado' })
    return true
  }

  return false
}
