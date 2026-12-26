import fs from 'node:fs';
import path from 'node:path';

const LIMIT_PATTERNS = [
  /429\b/i,
  /rate[\s_-]?limit/i,
  /too many requests/i,
  /quota[\s_-]?exceeded/i,
  /usage[\s_-]?limit/i,
  /limit[\s_-]?reached/i,
  /credit balance/i,
  /insufficient_quota/i,
  /overloaded/i,
  /capacity/i,
  /try again (?:in|after)/i,
];

/**
 * Detects whether an error/output string indicates a provider rate/usage limit.
 */
export function isLimitError(errOrText) {
  if (!errOrText) return false;
  if (typeof errOrText === 'object') {
    if (errOrText.status === 429 || errOrText.code === 'RATE_LIMIT' || errOrText.isRateLimit === true) {
      return true;
    }
    const text = `${errOrText.message || ''} ${errOrText.stderr || ''} ${errOrText.body || ''}`;
    return LIMIT_PATTERNS.some((re) => re.test(text));
  }
  return LIMIT_PATTERNS.some((re) => re.test(String(errOrText)));
}

/**
 * Automatic Fallback Router (inspired by Hoprig/autoswitch.mjs + router.mjs).
 * 1. First rotates to another healthy account of the SAME provider (e.g. Claude #1 -> Claude #2).
 * 2. If all accounts of that provider are on cooldown, jumps to the next provider/account in the chain.
 * 3. Supports automatic return-to-preferred when the primary account recovers.
 */
export class FallbackRouter {
  constructor(accountPool, dataDir) {
    this.accountPool = accountPool;
    this.filePath = path.join(dataDir, 'fallback-config.json');
    fs.mkdirSync(dataDir, { recursive: true });
    this.config = this.#load();
  }

  #load() {
    if (fs.existsSync(this.filePath)) {
      try {
        return JSON.parse(fs.readFileSync(this.filePath, 'utf8'));
      } catch {
        // fallback to default
      }
    }
    const initial = {
      enabled: true,
      sameProviderFirst: true,
      returnToPreferred: true,
      cooldownMinutes: 60,
      continuePrompt: 'Continúa exactamente desde el punto donde se interrumpió el turno anterior sin repetir trabajo.',
      botChains: {}, // botId -> [accountId1, accountId2, ...]
      events: [],
    };
    this.#save(initial);
    return initial;
  }

  #save(cfg = this.config) {
    fs.writeFileSync(this.filePath, JSON.stringify(cfg, null, 2), 'utf8');
  }

  getConfig() {
    return { ...this.config };
  }

  updateConfig(patch = {}) {
    if ('enabled' in patch) this.config.enabled = Boolean(patch.enabled);
    if ('sameProviderFirst' in patch) this.config.sameProviderFirst = Boolean(patch.sameProviderFirst);
    if ('returnToPreferred' in patch) this.config.returnToPreferred = Boolean(patch.returnToPreferred);
    if ('cooldownMinutes' in patch && Number.isFinite(Number(patch.cooldownMinutes))) {
      this.config.cooldownMinutes = Math.max(1, Number(patch.cooldownMinutes));
    }
    if (typeof patch.continuePrompt === 'string' && patch.continuePrompt.trim()) {
      this.config.continuePrompt = patch.continuePrompt.trim();
    }
    if (patch.botChains && typeof patch.botChains === 'object') {
      this.config.botChains = { ...this.config.botChains, ...patch.botChains };
    }
    this.#save();
    return this.getConfig();
  }

  setBotFallbackChain(botId, accountIds) {
    if (!Array.isArray(accountIds)) throw new Error('accountIds debe ser un arreglo');
    this.config.botChains[botId] = [...new Set(accountIds)];
    this.#save();
    return this.config.botChains[botId];
  }

  /**
   * Builds the ordered candidate list for a bot starting from the current account.
   */
  resolveCandidates({ botId, currentAccountId, excludeAccountIds = [] }) {
    this.accountPool.refreshCooldowns();
    const excluded = new Set(excludeAccountIds);
    const all = this.accountPool.listAccounts({ includeSecrets: true });
    const byId = new Map(all.map((a) => [a.id, a]));
    const current = currentAccountId ? byId.get(currentAccountId) : null;

    const customChain = Array.isArray(this.config.botChains[botId])
      ? this.config.botChains[botId].map((id) => byId.get(id)).filter(Boolean)
      : [];

    const ordered = [];
    const seen = new Set();
    const pushUnique = (acc) => {
      if (!acc || seen.has(acc.id) || excluded.has(acc.id)) return;
      if (acc.status !== 'healthy') return;
      seen.add(acc.id);
      ordered.push(acc);
    };

    // 1. Current account if healthy
    if (current) pushUnique(current);

    // 2. Same-provider healthy accounts first (e.g. Claude #1 -> Claude #2, Antigravity #1 -> Antigravity #2)
    if (this.config.sameProviderFirst && current) {
      for (const acc of all) {
        if (acc.provider === current.provider) pushUnique(acc);
      }
    }

    // 3. Explicit bot fallback chain
    for (const acc of customChain) {
      pushUnique(acc);
    }

    // 4. All remaining healthy accounts by priority
    for (const acc of all) {
      pushUnique(acc);
    }

    return ordered;
  }

  /**
   * Picks the next healthy fallback account after `failedAccountId` hits a limit.
   */
  selectFallback({ botId, failedAccountId, reason = 'Usage limit reached', triedIds = [] }) {
    this.accountPool.markRateLimited(failedAccountId, {
      reason,
      cooldownMinutes: this.config.cooldownMinutes,
    });

    if (!this.config.enabled) {
      return { switched: false, nextAccount: null, reason: 'Auto-fallback desactivado' };
    }

    const failed = this.accountPool.getAccount(failedAccountId);
    const exclude = [...new Set([failedAccountId, ...triedIds])];
    const candidates = this.resolveCandidates({
      botId,
      currentAccountId: failedAccountId,
      excludeAccountIds: exclude,
    });

    const nextAccount = candidates[0] || null;
    const event = {
      timestamp: new Date().toISOString(),
      botId,
      fromAccountId: failedAccountId,
      fromProvider: failed?.provider || 'unknown',
      fromModel: failed?.model || 'unknown',
      toAccountId: nextAccount?.id || null,
      toProvider: nextAccount?.provider || null,
      toModel: nextAccount?.model || null,
      sameProviderRotation: Boolean(nextAccount && failed && nextAccount.provider === failed.provider),
      reason,
    };

    this.config.events.unshift(event);
    this.config.events = this.config.events.slice(0, 100);
    this.#save();

    return {
      switched: Boolean(nextAccount),
      nextAccount,
      event,
    };
  }
}
