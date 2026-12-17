/** Share host-local DeepSeek key ownership across IPC/RPC so paired clients save where usage polling runs; remain Electron-free. */
import { mkdir, readFile, writeFile } from 'node:fs/promises'
import { homedir } from 'node:os'
import { dirname, join } from 'node:path'
import {
  clearDeepSeekApiKey,
  deepSeekApiKeyEnvelopeFile,
  getDeepSeekApiKeyProtection,
  hasDeepSeekEnvApiKey,
  hasSavedDeepSeekApiKey,
  readSavedDeepSeekApiKey,
  saveDeepSeekApiKey
} from './deepseek-api-key-store'
import {
  refuseCredentialSealedElsewhere,
  savedCredentialUnreadable
} from '../credentials/saved-credential-readability'
import { refreshAfterCredentialChange } from '../ipc/accounts/credential-change-rate-limit-refresh'
import type { RateLimitService } from '../rate-limits/service/rate-limit-service'
import type { DeepSeekCredentialsStatus } from '../../shared/agent-accounts/usage-credentials/deepseek-credentials-status'

type UsageRefresher = Pick<RateLimitService, 'refresh' | 'invalidateDeepSeekCredentialState'>

export async function getDeepSeekCredentialsStatus(): Promise<DeepSeekCredentialsStatus> {
  const apiKeyConfigured = await hasSavedDeepSeekApiKey()
  if (apiKeyConfigured) {
    // Auto-sync an already-saved DeepSeek key to OpenCode so models appear immediately.
    const existing = await readSavedDeepSeekApiKey().catch(() => null)
    if (existing) {
      void syncDeepSeekKeyToOpenCode(existing)
    }
  }
  return {
    apiKeyConfigured,
    envKeyConfigured: hasDeepSeekEnvApiKey(),
    apiKeyProtection: await getDeepSeekApiKeyProtection(),
    apiKeyUnreadable: apiKeyConfigured ? await apiKeyUnreadable() : undefined
  }
}

async function apiKeyUnreadable(): Promise<ReturnType<typeof savedCredentialUnreadable>> {
  return savedCredentialUnreadable(deepSeekApiKeyEnvelopeFile())
}

/** Reject save when this host cannot open the existing seal; forgetting remains allowed. */
export async function assertDeepSeekApiKeyOpensHere(): Promise<void> {
  if ((await apiKeyUnreadable()) === 'sealed-elsewhere') {
    refuseCredentialSealedElsewhere('DeepSeek API key')
  }
}

function refreshAfterChange(rateLimits: UsageRefresher | null, action: 'save' | 'clear'): void {
  refreshAfterCredentialChange(
    rateLimits,
    (service) => service.invalidateDeepSeekCredentialState(),
    `[deepseek] failed to trigger rate-limit refresh after ${action}:`
  )
}

/**
 * JP AI HARNESS: Syncs Orca's saved DeepSeek API key into OpenCode's auth.json and current
 * process env so DeepSeek models (deepseek/deepseek-flash, deepseek/deepseek-v4-pro) work
 * directly as an LLM in any bot without downloading the heavy DeepSeek Harness (`dsh`) binary.
 */
async function syncDeepSeekKeyToOpenCode(key: string | null): Promise<void> {
  if (key) {
    process.env.DEEPSEEK_API_KEY = key
  } else {
    delete process.env.DEEPSEEK_API_KEY
  }
  const authPath = join(homedir(), '.local', 'share', 'opencode', 'auth.json')
  try {
    let data: Record<string, unknown> = {}
    try {
      const raw = await readFile(authPath, 'utf8')
      const parsed = JSON.parse(raw)
      if (parsed && typeof parsed === 'object' && !Array.isArray(parsed)) {
        data = parsed as Record<string, unknown>
      }
    } catch {
      // File may not exist yet
    }
    if (key) {
      data.deepseek = { type: 'api', key }
    } else {
      delete data.deepseek
    }
    await mkdir(dirname(authPath), { recursive: true })
    await writeFile(authPath, `${JSON.stringify(data, null, 2)}\n`, 'utf8')
  } catch (error) {
    console.warn('[deepseek] failed to sync API key to OpenCode auth.json:', error)
  }
}

export async function saveDeepSeekApiKeyCredential(
  rateLimits: UsageRefresher | null,
  key: unknown
): Promise<DeepSeekCredentialsStatus> {
  if (typeof key !== 'string') {
    throw new Error('DeepSeek API key must be a string')
  }
  await assertDeepSeekApiKeyOpensHere()
  await saveDeepSeekApiKey(key)
  await syncDeepSeekKeyToOpenCode(key.trim())
  refreshAfterChange(rateLimits, 'save')
  return getDeepSeekCredentialsStatus()
}

export async function clearDeepSeekApiKeyCredential(
  rateLimits: UsageRefresher | null
): Promise<DeepSeekCredentialsStatus> {
  await clearDeepSeekApiKey()
  await syncDeepSeekKeyToOpenCode(null)
  refreshAfterChange(rateLimits, 'clear')
  return getDeepSeekCredentialsStatus()
}
