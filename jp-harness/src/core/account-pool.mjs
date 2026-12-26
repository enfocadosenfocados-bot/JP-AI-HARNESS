import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';

export const SUPPORTED_PROVIDERS = [
  'claude',
  'antigravity',
  'gemini',
  'codex',
  'openai',
  'openrouter',
  'grok',
  'opencode',
  'ollama',
];

export const DEFAULT_MODELS_BY_PROVIDER = {
  claude: ['claude-sonnet-4-5', 'claude-opus-4-1', 'claude-haiku-3-5'],
  antigravity: ['gemini-4-neon', 'gemini-4-hydrogen', 'gemini-3-pro'],
  gemini: ['gemini-2.5-pro', 'gemini-2.5-flash'],
  codex: ['codex-5.3', 'gpt-5-codex'],
  openai: ['gpt-5', 'gpt-4.1', 'o4-mini'],
  openrouter: ['anthropic/claude-sonnet-4', 'google/gemini-2.5-pro', 'deepseek/deepseek-r1'],
  grok: ['grok-4', 'grok-3-mini'],
  opencode: ['opencode-default'],
  ollama: ['qwen2.5-coder:32b', 'llama3.3:70b'],
};

/**
 * Multi-account pool per provider (inspired by Girru/account-service + Hoprig/profiles).
 * Allows connecting N accounts per provider (e.g. 2 Claude accounts, 2 Antigravity accounts)
 * with isolated profile directories, health tracking, and automatic cooldown recovery.
 */
export class AccountPoolService {
  constructor(dataDir) {
    this.dataDir = dataDir;
    this.filePath = path.join(dataDir, 'accounts.json');
    fs.mkdirSync(dataDir, { recursive: true });
    this.accounts = this.#load();
    if (this.accounts.length === 0) {
      this.#seedDefaults();
    }
  }

  #load() {
    if (!fs.existsSync(this.filePath)) return [];
    try {
      const raw = JSON.parse(fs.readFileSync(this.filePath, 'utf8'));
      return Array.isArray(raw) ? raw : [];
    } catch {
      return [];
    }
  }

  #save() {
    fs.writeFileSync(this.filePath, JSON.stringify(this.accounts, null, 2), 'utf8');
  }

  #seedDefaults() {
    const defaults = [
      {
        provider: 'claude',
        label: 'Claude Cuenta #1 (Principal)',
        model: 'claude-sonnet-4-5',
        authType: 'subscription',
        priority: 1,
        profileDir: path.join(this.dataDir, 'profiles', 'claude-1'),
      },
      {
        provider: 'claude',
        label: 'Claude Cuenta #2 (Respaldo)',
        model: 'claude-sonnet-4-5',
        authType: 'subscription',
        priority: 2,
        profileDir: path.join(this.dataDir, 'profiles', 'claude-2'),
      },
      {
        provider: 'antigravity',
        label: 'Antigravity Cuenta #1',
        model: 'gemini-4-neon',
        authType: 'oauth',
        priority: 3,
        profileDir: path.join(this.dataDir, 'profiles', 'antigravity-1'),
      },
      {
        provider: 'antigravity',
        label: 'Antigravity Cuenta #2',
        model: 'gemini-4-hydrogen',
        authType: 'oauth',
        priority: 4,
        profileDir: path.join(this.dataDir, 'profiles', 'antigravity-2'),
      },
      {
        provider: 'gemini',
        label: 'Gemini API / Vertex',
        model: 'gemini-2.5-pro',
        authType: 'api_key',
        priority: 5,
        profileDir: path.join(this.dataDir, 'profiles', 'gemini-1'),
      },
      {
        provider: 'codex',
        label: 'Codex Cuenta #1',
        model: 'codex-5.3',
        authType: 'subscription',
        priority: 6,
        profileDir: path.join(this.dataDir, 'profiles', 'codex-1'),
      },
    ];
    for (const acc of defaults) {
      this.addAccount(acc);
    }
  }

  listAccounts({ provider, includeSecrets = false } = {}) {
    this.refreshCooldowns();
    return this.accounts
      .filter((a) => (!provider ? true : a.provider === provider))
      .sort((a, b) => a.priority - b.priority)
      .map((a) => (includeSecrets ? { ...a } : this.#sanitize(a)));
  }

  #sanitize(account) {
    const { apiKey, ...safe } = account;
    return {
      ...safe,
      hasApiKey: Boolean(apiKey),
    };
  }

  getAccount(id, { includeSecrets = false } = {}) {
    this.refreshCooldowns();
    const acc = this.accounts.find((a) => a.id === id);
    if (!acc) return null;
    return includeSecrets ? { ...acc } : this.#sanitize(acc);
  }

  addAccount({
    provider,
    label,
    model,
    authType = 'subscription',
    apiKey = '',
    baseUrl = '',
    profileDir = '',
    priority,
  }) {
    const normProvider = String(provider || '').trim().toLowerCase();
    if (!SUPPORTED_PROVIDERS.includes(normProvider)) {
      throw new Error(`Proveedor no soportado: ${provider}. Soportados: ${SUPPORTED_PROVIDERS.join(', ')}`);
    }
    const id = `${normProvider}-${crypto.randomBytes(4).toString('hex')}`;
    const resolvedProfileDir = profileDir || path.join(this.dataDir, 'profiles', id);
    fs.mkdirSync(resolvedProfileDir, { recursive: true });

    const account = {
      id,
      provider: normProvider,
      label: String(label || `${normProvider} account`).trim(),
      model: String(model || DEFAULT_MODELS_BY_PROVIDER[normProvider]?.[0] || 'default').trim(),
      authType,
      apiKey: String(apiKey || ''),
      baseUrl: String(baseUrl || ''),
      profileDir: resolvedProfileDir,
      priority: Number.isFinite(Number(priority)) ? Number(priority) : this.accounts.length + 1,
      status: 'healthy', // healthy | rate_limited | exhausted | disabled
      cooldownUntil: null,
      lastError: null,
      requestCount: 0,
      limitHits: 0,
      createdAt: new Date().toISOString(),
    };
    this.accounts.push(account);
    this.#save();
    return this.#sanitize(account);
  }

  updateAccount(id, patch = {}) {
    const acc = this.accounts.find((a) => a.id === id);
    if (!acc) throw new Error(`Cuenta no encontrada: ${id}`);
    const allowed = ['label', 'model', 'authType', 'apiKey', 'baseUrl', 'priority', 'status', 'cooldownUntil', 'lastError'];
    for (const key of allowed) {
      if (key in patch && patch[key] !== undefined) {
        acc[key] = patch[key];
      }
    }
    this.#save();
    return this.#sanitize(acc);
  }

  removeAccount(id) {
    const before = this.accounts.length;
    this.accounts = this.accounts.filter((a) => a.id !== id);
    if (this.accounts.length === before) return false;
    this.#save();
    return true;
  }

  markRateLimited(id, { reason = 'Rate limit / usage cap reached', cooldownMinutes = 60 } = {}) {
    const acc = this.accounts.find((a) => a.id === id);
    if (!acc) return null;
    const ms = Math.max(1, Number(cooldownMinutes) || 60) * 60 * 1000;
    acc.status = 'rate_limited';
    acc.cooldownUntil = new Date(Date.now() + ms).toISOString();
    acc.lastError = reason;
    acc.limitHits = (acc.limitHits || 0) + 1;
    this.#save();
    return this.#sanitize(acc);
  }

  markHealthy(id) {
    const acc = this.accounts.find((a) => a.id === id);
    if (!acc) return null;
    acc.status = 'healthy';
    acc.cooldownUntil = null;
    acc.lastError = null;
    this.#save();
    return this.#sanitize(acc);
  }

  recordUsage(id) {
    const acc = this.accounts.find((a) => a.id === id);
    if (!acc) return;
    acc.requestCount = (acc.requestCount || 0) + 1;
    this.#save();
  }

  refreshCooldowns(nowMs = Date.now()) {
    let changed = false;
    for (const acc of this.accounts) {
      if (acc.status === 'rate_limited' && acc.cooldownUntil) {
        if (Date.parse(acc.cooldownUntil) <= nowMs) {
          acc.status = 'healthy';
          acc.cooldownUntil = null;
          acc.lastError = null;
          changed = true;
        }
      }
    }
    if (changed) this.#save();
  }

  /**
   * Lists all available (account + model) choices for the in-chat model switcher.
   */
  listModelChoices() {
    this.refreshCooldowns();
    return this.listAccounts().map((acc) => ({
      accountId: acc.id,
      provider: acc.provider,
      label: acc.label,
      model: acc.model,
      availableModels: DEFAULT_MODELS_BY_PROVIDER[acc.provider] || [acc.model],
      status: acc.status,
      cooldownUntil: acc.cooldownUntil,
      priority: acc.priority,
    }));
  }
}
