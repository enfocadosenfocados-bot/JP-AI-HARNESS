/**
 * JP AI HARNESS — Cross-Provider Automatic Fallback
 *
 * When all saved accounts of a bot's current provider (e.g. Claude #1, Claude #2) hit their
 * usage limit, this module selects the next healthy provider in the configured fallback order
 * (e.g. claude -> antigravity -> codex -> opencode -> gemini) and dispatches a continuation
 * turn with `targetSelection: { agent: nextProvider }`, preserving the full conversation
 * through Orca's native SQLite `readHandoffContinuation`.
 */

import type { UsageLimitSweepDeps } from './structured-agent-session-host-background'
import type { HostUsageLimitCut } from './structured-agent-session-usage-limit-chain'
import { usageLimitContinueMutation } from './structured-agent-session-usage-limit-continue-message'

export const DEFAULT_CROSS_PROVIDER_FALLBACK_ORDER = [
  'claude',
  'antigravity',
  'codex',
  'opencode',
  'gemini'
] as const

export function getCrossProviderFallbackOrder(): string[] {
  const raw = process.env.JP_HARNESS_FALLBACK_ORDER
  if (raw && raw.trim()) {
    return raw
      .split(',')
      .map((s) => s.trim().toLowerCase())
      .filter(Boolean)
  }
  return [...DEFAULT_CROSS_PROVIDER_FALLBACK_ORDER]
}

// Tracks sessions we already cross-provider fell back for a specific cut so we never loop.
const handledCrossProviderCuts = new Map<string, string>()

export function resolveNextFallbackProvider(
  currentProvider: string,
  limitedProviders: ReadonlySet<string>,
  order: readonly string[] = getCrossProviderFallbackOrder()
): string | null {
  const norm = currentProvider.toLowerCase()
  const idx = order.indexOf(norm)
  const rotated = idx >= 0 ? [...order.slice(idx + 1), ...order.slice(0, idx)] : [...order]
  for (const candidate of rotated) {
    if (candidate !== norm && !limitedProviders.has(candidate)) {
      return candidate
    }
  }
  return null
}

export async function attemptCrossProviderFallbackForCut(args: {
  deps: UsageLimitSweepDeps
  sessionId: string
  cut: HostUsageLimitCut
  limitedProviders: ReadonlySet<string>
}): Promise<boolean> {
  const { deps, sessionId, cut, limitedProviders } = args
  const record = deps.host.store.getRecord(sessionId)
  if (!record?.provider) {
    return false
  }
  const cutKey = `${cut.turnItemId}:${cut.resetsAt ?? 0}`
  if (handledCrossProviderCuts.get(sessionId) === cutKey) {
    return false
  }
  const nextProvider = resolveNextFallbackProvider(record.provider, limitedProviders)
  if (!nextProvider) {
    return false
  }
  handledCrossProviderCuts.set(sessionId, cutKey)
  try {
    const at = deps.now()
    const runtimeFence = record.lease?.runtimeFence ?? 0
    const mutation = await usageLimitContinueMutation({
      sessionId,
      cut: {
        ...cut,
        resetsAt: cut.resetsAt ?? at,
        turnEndedAt: cut.turnEndedAt ?? at,
        resetFromSwitch: true
      },
      at,
      expectedRuntimeFence: runtimeFence
    })
    const result = await deps.send({
      ...mutation,
      targetSelection: { agent: nextProvider }
    } as Parameters<UsageLimitSweepDeps['send']>[0])
    if (result.ok) {
      deps.host.logger.info('JP AI HARNESS cross-provider fallback succeeded', {
        scope: 'jp-cross-provider-fallback',
        sessionId,
        fromProvider: record.provider,
        toProvider: nextProvider
      })
      return true
    }
  } catch (error) {
    deps.host.logger.warn('JP AI HARNESS cross-provider fallback failed', {
      scope: 'jp-cross-provider-fallback',
      sessionId,
      fromProvider: record.provider,
      nextProvider,
      error
    })
  }
  return false
}
