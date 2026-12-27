export const DEFAULT_BRIDGE_URL = 'http://127.0.0.1:4849'
export const DEFAULT_WEB_URL = 'http://77.216.162.95:4880'

const KEY_MODE = 'andromeda.bridge.mode'
const KEY_URL = 'andromeda.bridge.url'
const KEY_TOKEN = 'andromeda.bridge.token'
const KEY_SLUG = 'andromeda.bridge.slug'
const KEY_MOBILE = 'andromeda.bridge.mobileUrl'

export type BridgeConnectionConfig = {
  mode: 'local' | 'cloud'
  url: string
  token: string
  slug: string
  mobileUrl: string
}

export function getBridgeConfig(): BridgeConnectionConfig {
  if (typeof window === 'undefined') {
    return { mode: 'local', url: DEFAULT_BRIDGE_URL, token: '', slug: '', mobileUrl: '' }
  }
  const mode = window.localStorage.getItem(KEY_MODE) === 'cloud' ? 'cloud' : 'local'
  const savedUrl = (window.localStorage.getItem(KEY_URL) || '').trim().replace(/\/+$/, '')
  const url = mode === 'cloud' && savedUrl ? savedUrl : DEFAULT_BRIDGE_URL
  return {
    mode,
    url,
    token: mode === 'cloud' ? (window.localStorage.getItem(KEY_TOKEN) || '').trim() : '',
    slug: mode === 'cloud' ? (window.localStorage.getItem(KEY_SLUG) || '').trim() : '',
    mobileUrl: (window.localStorage.getItem(KEY_MOBILE) || '').trim()
  }
}

export function getBridgeUrl(): string {
  return getBridgeConfig().url
}

export function getBridgeHeaders(extra?: Record<string, string>): Record<string, string> {
  const headers: Record<string, string> = { ...(extra || {}) }
  const { token } = getBridgeConfig()
  if (token) {
    headers['X-Andromeda-Token'] = token
  }
  return headers
}

export function bridgeFetch(path: string, init?: RequestInit): Promise<Response> {
  const base = getBridgeUrl()
  const url = path.startsWith('http://') || path.startsWith('https://') ? path : `${base}${path}`
  const mergedHeaders = new Headers(init?.headers)
  const { token } = getBridgeConfig()
  if (token && !mergedHeaders.has('X-Andromeda-Token')) {
    mergedHeaders.set('X-Andromeda-Token', token)
  }
  return fetch(url, { ...init, headers: mergedHeaders })
}

export function setBridgeConnection(cfg: Partial<BridgeConnectionConfig> & { mode: 'local' | 'cloud' }): void {
  if (typeof window === 'undefined') return
  window.localStorage.setItem(KEY_MODE, cfg.mode)
  if (cfg.mode === 'local') {
    window.localStorage.removeItem(KEY_URL)
    window.localStorage.removeItem(KEY_TOKEN)
    window.localStorage.removeItem(KEY_SLUG)
    window.localStorage.removeItem(KEY_MOBILE)
  } else {
    if (cfg.url) window.localStorage.setItem(KEY_URL, cfg.url.trim().replace(/\/+$/, ''))
    if (cfg.token !== undefined) window.localStorage.setItem(KEY_TOKEN, cfg.token.trim())
    if (cfg.slug !== undefined) window.localStorage.setItem(KEY_SLUG, cfg.slug.trim())
    if (cfg.mobileUrl !== undefined) window.localStorage.setItem(KEY_MOBILE, cfg.mobileUrl.trim())
  }
  window.dispatchEvent(new CustomEvent('andromeda:bridge-changed', { detail: getBridgeConfig() }))
}

export async function connectCloudByLicense(
  licenseKey: string,
  webBaseUrl = DEFAULT_WEB_URL
): Promise<{
  ok: boolean
  error?: string
  url?: string
  mobileUrl?: string
  slug?: string
  plan?: string
  status?: string
}> {
  const resp = await fetch(`${webBaseUrl.replace(/\/+$/, '')}/api/cloud/connect`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ licenseKey: licenseKey.trim() })
  })
  const data = (await resp.json()) as {
    ok?: boolean
    error?: string
    url?: string
    mobileUrl?: string
    accessToken?: string
    slug?: string
    plan?: string
    status?: string
  }
  if (!data.ok || !data.url) {
    return { ok: false, error: data.error || `HTTP ${resp.status}` }
  }
  setBridgeConnection({
    mode: 'cloud',
    url: data.url,
    token: data.accessToken || '',
    slug: data.slug || '',
    mobileUrl: data.mobileUrl || ''
  })
  return {
    ok: true,
    url: data.url,
    mobileUrl: data.mobileUrl,
    slug: data.slug,
    plan: data.plan,
    status: data.status
  }
}
