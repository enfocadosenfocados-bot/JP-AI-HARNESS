import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import type { IncomingMessage, ServerResponse } from 'node:http'
import { homedir } from 'node:os'
import { join } from 'node:path'

type JsonSender = (res: ServerResponse, status: number, body: unknown) => void
type BodyReader = (req: IncomingMessage) => Promise<Record<string, unknown>>

const PREFS_PATH = join(homedir(), '.andromeda', 'preferences.json')

const SUPPORTED = [
  { code: 'es', name: 'Español', native: 'Español', flag: 'ES' },
  { code: 'en', name: 'English', native: 'English', flag: 'EN' },
  { code: 'pt', name: 'Portuguese', native: 'Português', flag: 'PT' },
  { code: 'fr', name: 'French', native: 'Français', flag: 'FR' },
  { code: 'de', name: 'German', native: 'Deutsch', flag: 'DE' },
  { code: 'zh', name: 'Chinese', native: '中文', flag: 'ZH' },
  { code: 'ja', name: 'Japanese', native: '日本語', flag: 'JA' }
]

const TOOLS_LIST = [
  { tool: 'blood_browser', category: 'Navigation & Science', desc: 'Ultra-light headless browser (markdown/html/links/extract/screenshot/pdf).' },
  { tool: 'web_research', category: 'Navigation & Science', desc: 'Exhaustive multilingual research & SKILL.md synthesis.' },
  { tool: 'research_lab_start', category: 'Navigation & Science', desc: 'Multi-country scientific research lab (OpenAlex CN/EU/US, ClinicalTrials, PubMed, arXiv).' },
  { tool: 'cyber_search_repos', category: 'Cybersecurity', desc: 'Search public cybersecurity GitHub repositories.' },
  { tool: 'cyber_ingest_repo', category: 'Cybersecurity', desc: 'Ingest GitHub repo via local Ollama uncensored model.' },
  { tool: 'openmodel_manage', category: 'Models & MCP', desc: 'Manage FreeLLMAPI Auto-Free & Ollama local models.' },
  { tool: 'mcp_connectors', category: 'Models & MCP', desc: 'Manage MCP servers, REST APIs, and API keys.' },
  { tool: 'super_company', category: 'Companies & Bots', desc: 'Build autonomous multi-agent companies.' },
  { tool: 'cron_schedule', category: 'Automation', desc: 'Create and run 24/7 scheduled tasks.' },
  { tool: 'set_language', category: 'System', desc: 'Change global platform language.' }
]

function getSavedLang(): string {
  try {
    if (existsSync(PREFS_PATH)) {
      const d = JSON.parse(readFileSync(PREFS_PATH, 'utf8')) as { language?: string }
      const code = String(d.language || 'es').split('-')[0].toLowerCase()
      if (SUPPORTED.some((s) => s.code === code)) return code
    }
  } catch {
    // ignore
  }
  return 'es'
}

function saveLang(raw: string): string {
  const code = (raw || 'es').split('-')[0].toLowerCase()
  const safe = SUPPORTED.some((s) => s.code === code) ? code : 'es'
  const dir = join(homedir(), '.andromeda')
  mkdirSync(dir, { recursive: true })
  writeFileSync(PREFS_PATH, JSON.stringify({ language: safe, updatedAt: new Date().toISOString() }, null, 2), 'utf8')
  return safe
}

export async function handleAndromedaV207Route(
  req: IncomingMessage,
  res: ServerResponse,
  path: string,
  sendJson: JsonSender,
  readBody: BodyReader
): Promise<boolean> {
  if (path === '/settings/language' && req.method === 'GET') {
    const code = getSavedLang()
    const meta = SUPPORTED.find((s) => s.code === code) || SUPPORTED[0]
    sendJson(res, 200, { ok: true, language: code, languageName: meta.native, supported: SUPPORTED })
    return true
  }
  if (path === '/settings/language' && req.method === 'POST') {
    const body = await readBody(req)
    const code = saveLang(String(body.language || 'es'))
    const meta = SUPPORTED.find((s) => s.code === code) || SUPPORTED[0]
    sendJson(res, 200, { ok: true, language: code, languageName: meta.native, supported: SUPPORTED })
    return true
  }
  if (path === '/guide/tools') {
    sendJson(res, 200, { ok: true, total: TOOLS_LIST.length, language: getSavedLang(), tools: TOOLS_LIST })
    return true
  }
  if (path === '/guide/reset' && req.method === 'POST') {
    const body = await readBody(req)
    const lang = body.language ? saveLang(String(body.language)) : getSavedLang()
    sendJson(res, 200, {
      ok: true,
      state: {
        stage: 'discovery',
        language: lang,
        messages: [{ id: 'welcome', role: 'assistant', text: 'Andromeda ready (' + lang.toUpperCase() + ').' }],
        actionPlan: []
      }
    })
    return true
  }
  return false
}
