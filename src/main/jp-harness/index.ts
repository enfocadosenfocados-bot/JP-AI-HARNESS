/**
 * JP AI HARNESS — Native Orca Bridge (src/main/jp-harness/index.ts)
 *
 * Bridges Orca's bot runtime (`src/main/bots/*`) with JP AI HARNESS Control Plane:
 * 1. Prevents conversation loss when switching agents/models (replaces destructive chat reset).
 * 2. Enables automatic multi-account & multi-provider fallback on rate/usage limits.
 * 3. Exposes in-chat model switching, Multi-LLM Council, Autonomous Org Charts & Freefall Windows.
 */

export interface JpHarnessAccountRef {
  id: string
  provider: string
  label: string
  model: string
  status: 'healthy' | 'rate_limited' | 'exhausted' | 'disabled'
}

export interface JpHarnessHandoffPacket {
  threadId: string
  botId: string
  reason: string
  totalPreservedTurns: number
  systemInstruction: string
  recentMessages: Array<{ role: 'user' | 'assistant'; content: string }>
}

const DEFAULT_CONTROL_PLANE_URL = process.env.JP_HARNESS_URL || 'http://127.0.0.1:4848'

export async function requestJpHarnessSwitchModel(params: {
  threadId: string
  accountId: string
  provider: string
  model: string
  reason?: string
}): Promise<{ ok: boolean; handoffPacket?: JpHarnessHandoffPacket }> {
  const res = await fetch(`${DEFAULT_CONTROL_PLANE_URL}/api/threads/${encodeURIComponent(params.threadId)}/switch`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      accountId: params.accountId,
      provider: params.provider,
      model: params.model,
      reason: params.reason ?? 'orca_agent_switch_preserve_context'
    })
  })
  if (!res.ok) {
    return { ok: false }
  }
  return (await res.json()) as { ok: boolean; handoffPacket?: JpHarnessHandoffPacket }
}

export async function requestJpHarnessAutoFallback(params: {
  botId: string
  failedAccountId: string
  reason: string
}): Promise<{ switched: boolean; nextAccount: JpHarnessAccountRef | null }> {
  const res = await fetch(`${DEFAULT_CONTROL_PLANE_URL}/api/fallback/trigger`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(params)
  })
  if (!res.ok) {
    return { switched: false, nextAccount: null }
  }
  return (await res.json()) as { switched: boolean; nextAccount: JpHarnessAccountRef | null }
}
