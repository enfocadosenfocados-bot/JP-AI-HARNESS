import React, { useCallback, useEffect, useMemo, useState } from 'react'
import {
  BookOpen,
  Bot,
  Building2,
  Check,
  CheckCircle2,
  Code2,
  Compass,
  Copy,
  CreditCard,
  Download,
  ExternalLink,
  KeyRound,
  Layers,
  Loader2,
  Lock,
  Microscope,
  Package,
  Plug,
  RefreshCw,
  Search,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Store,
  Terminal,
  Trash2,
  X
} from 'lucide-react'
import { bridgeFetch } from '@/lib/andromeda-bridge'
import { useAndromedaI18n } from '@/i18n/andromeda-i18n'

type AssetType =
  | 'all'
  | 'skill'
  | 'plugin'
  | 'super_company'
  | 'bot'
  | 'cybersecurity'
  | 'research_lab'
  | 'playbook'

type PricingTab = 'all' | 'free' | 'paid' | 'installed'

interface MarketplaceDeveloper {
  handle?: string
  displayName?: string
  display_name?: string
  badge?: string
  status?: string
}

interface MarketplaceReview {
  id?: number | string
  reviewerName?: string
  reviewer_name?: string
  rating?: number
  comment?: string
  verifiedPurchase?: boolean
  verified_purchase?: boolean
  createdAt?: string
  created_at?: string
}

interface MarketplaceSecurityReport {
  score?: number
  riskLevel?: string
  passed?: boolean
  findings?: Array<string | { rule?: string; message?: string; severity?: string }>
  scannedAt?: string
}

interface MarketplaceAsset {
  slug: string
  assetType?: string
  asset_type?: string
  category?: string
  title?: string
  titleEn?: string
  title_en?: string
  titleEs?: string
  title_es?: string
  tagline?: string
  taglineEn?: string
  tagline_en?: string
  taglineEs?: string
  tagline_es?: string
  description?: string
  descriptionEn?: string
  description_en?: string
  descriptionEs?: string
  description_es?: string
  highlightsEn?: string[]
  highlightsEs?: string[]
  setupSteps?: { en?: string[]; es?: string[] } | string[]
  stepByStep?: { en?: string[]; es?: string[] } | string[]
  setupStepsEn?: string[]
  setupStepsEs?: string[]
  examplePrompts?: string[]
  example_prompts?: string[]
  permissions?: string[]
  priceCents?: number
  price_cents?: number
  version?: string
  slashCommand?: string
  slash_command?: string
  atTrigger?: string
  at_trigger?: string
  triggers?: string[]
  certifiedSignature?: string
  certified_signature?: string
  securityScore?: number
  security_score?: number
  securityReport?: MarketplaceSecurityReport
  security_report?: MarketplaceSecurityReport
  installsCount?: number
  installs_count?: number
  ratingAvg?: number
  rating_avg?: number
  ratingCount?: number
  rating_count?: number
  badge?: string
  featured?: boolean
  developer?: MarketplaceDeveloper
  developerHandle?: string
  developer_handle?: string
  developerName?: string
  developer_name?: string
  installed?: boolean
  owned?: boolean
  localPath?: string
  a2aEndpoint?: string
  a2aCard?: Record<string, unknown>
  reviews?: MarketplaceReview[]
}

const PUBLIC_WEB_URL = 'https://andromeda-os.com'
const EMAIL_STORAGE_KEY = 'andromeda.marketplace.buyerEmail'

function getAssetType(a: MarketplaceAsset): string {
  return String(a.assetType || a.asset_type || 'skill').toLowerCase()
}

function getPriceCents(a: MarketplaceAsset): number {
  return Number(a.priceCents ?? a.price_cents ?? 0) || 0
}

function getSecurityScore(a: MarketplaceAsset): number {
  return Number(a.securityScore ?? a.security_score ?? a.securityReport?.score ?? 98) || 98
}

function getTitle(a: MarketplaceAsset, isEs: boolean): string {
  if (isEs) return a.titleEs || a.title_es || a.title || a.titleEn || a.title_en || a.slug
  return a.titleEn || a.title_en || a.title || a.titleEs || a.title_es || a.slug
}

function getTagline(a: MarketplaceAsset, isEs: boolean): string {
  if (isEs) return a.taglineEs || a.tagline_es || a.tagline || a.taglineEn || a.tagline_en || ''
  return a.taglineEn || a.tagline_en || a.tagline || a.taglineEs || a.tagline_es || ''
}

function getDescription(a: MarketplaceAsset, isEs: boolean): string {
  if (isEs) return a.descriptionEs || a.description_es || a.description || a.descriptionEn || a.description_en || ''
  return a.descriptionEn || a.description_en || a.description || a.descriptionEs || a.description_es || ''
}

function getSlash(a: MarketplaceAsset): string {
  const s = String(a.slashCommand || a.slash_command || `/${a.slug}`).trim()
  return s.startsWith('/') ? s : `/${s}`
}

function getAtTrigger(a: MarketplaceAsset): string {
  const t = String(a.atTrigger || a.at_trigger || `@${a.slug}`).trim()
  return t.startsWith('@') ? t : `@${t}`
}

function getDevHandle(a: MarketplaceAsset): string {
  return a.developer?.handle || a.developerHandle || a.developer_handle || 'andromeda-labs'
}

function getDevName(a: MarketplaceAsset): string {
  return (
    a.developer?.displayName ||
    a.developer?.display_name ||
    a.developerName ||
    a.developer_name ||
    'ANDROMEDA Labs Official'
  )
}

function getSteps(a: MarketplaceAsset, isEs: boolean): string[] {
  const raw = a.stepByStep ?? a.setupSteps
  if (Array.isArray(raw)) return raw.map(String)
  if (raw && typeof raw === 'object') {
    const pref = isEs ? raw.es : raw.en
    const alt = isEs ? raw.en : raw.es
    if (Array.isArray(pref) && pref.length > 0) return pref.map(String)
    if (Array.isArray(alt) && alt.length > 0) return alt.map(String)
  }
  const direct = isEs ? a.setupStepsEs || a.setupStepsEn : a.setupStepsEn || a.setupStepsEs
  return Array.isArray(direct) ? direct.map(String) : []
}

function getPrompts(a: MarketplaceAsset): string[] {
  const list = a.examplePrompts || a.example_prompts || []
  return Array.isArray(list) ? list.map(String) : []
}

function formatPrice(cents: number, isEs: boolean): string {
  if (!cents || cents <= 0) return isEs ? 'GRATIS' : 'FREE'
  const dollars = cents / 100
  return Number.isInteger(dollars) ? `$${dollars}` : `$${dollars.toFixed(2)}`
}

export function AndromedaMarketplaceTab({
  onOpenTab
}: {
  onOpenTab?: (tabId: string) => void
}): React.JSX.Element {
  const { lang } = useAndromedaI18n()
  const isEs = lang === 'es'

  const [items, setItems] = useState<MarketplaceAsset[]>([])
  const [loading, setLoading] = useState<boolean>(true)
  const [error, setError] = useState<string>('')
  const [notice, setNotice] = useState<{ kind: 'ok' | 'warn' | 'err'; text: string } | null>(null)

  const [assetType, setAssetType] = useState<AssetType>('all')
  const [pricingTab, setPricingTab] = useState<PricingTab>('all')
  const [query, setQuery] = useState<string>('')
  const [buyerEmail, setBuyerEmail] = useState<string>(() => {
    if (typeof window === 'undefined') return ''
    return window.localStorage.getItem(EMAIL_STORAGE_KEY) || ''
  })

  const [busySlug, setBusySlug] = useState<string>('')
  const [copiedKey, setCopiedKey] = useState<string>('')
  const [showA2aSnippet, setShowA2aSnippet] = useState<boolean>(false)

  // Step-by-Step Guide Drawer
  const [detailAsset, setDetailAsset] = useState<MarketplaceAsset | null>(null)
  const [detailLoading, setDetailLoading] = useState<boolean>(false)

  // Stripe Checkout + Token Sync Modal
  const [buyAsset, setBuyAsset] = useState<MarketplaceAsset | null>(null)
  const [buyName, setBuyName] = useState<string>('')
  const [buyEmailInput, setBuyEmailInput] = useState<string>(buyerEmail)
  const [downloadTokenInput, setDownloadTokenInput] = useState<string>('')
  const [checkoutBusy, setCheckoutBusy] = useState<boolean>(false)
  const [checkoutUrl, setCheckoutUrl] = useState<string>('')
  const [buyStatus, setBuyStatus] = useState<string>('')

  const copyText = (key: string, value: string): void => {
    navigator.clipboard?.writeText(value).catch(() => undefined)
    setCopiedKey(key)
    window.setTimeout(() => {
      setCopiedKey((prev) => (prev === key ? '' : prev))
    }, 1800)
  }

  const loadCatalog = useCallback(
    async (overrideEmail?: string): Promise<void> => {
      setLoading(true)
      setError('')
      try {
        const effEmail = (overrideEmail !== undefined ? overrideEmail : buyerEmail).trim()
        const params = new URLSearchParams()
        if (effEmail) params.set('buyer_email', effEmail)
        const qs = params.toString()
        const resp = await bridgeFetch(`/marketplace/catalog${qs ? `?${qs}` : ''}`)
        const data = (await resp.json()) as {
          ok?: boolean
          items?: MarketplaceAsset[]
          error?: string
          offline?: boolean
        }
        if (Array.isArray(data.items)) {
          setItems(data.items)
        }
        if (!data.ok && data.error) {
          setError(data.error)
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to load Marketplace catalog')
      } finally {
        setLoading(false)
      }
    },
    [buyerEmail]
  )

  useEffect(() => {
    void loadCatalog()
  }, [loadCatalog])

  const openDetailDrawer = async (asset: MarketplaceAsset): Promise<void> => {
    setDetailAsset(asset)
    setDetailLoading(true)
    try {
      const qs = buyerEmail.trim() ? `?buyer_email=${encodeURIComponent(buyerEmail.trim())}` : ''
      const resp = await bridgeFetch(`/marketplace/asset/${encodeURIComponent(asset.slug)}${qs}`)
      const data = (await resp.json()) as {
        ok?: boolean
        asset?: MarketplaceAsset
        a2aEndpoint?: string
        a2aCard?: Record<string, unknown>
        reviews?: MarketplaceReview[]
      } & Partial<MarketplaceAsset>
      if (data.ok) {
        const merged: MarketplaceAsset = {
          ...asset,
          ...(data.asset || data),
          a2aEndpoint: data.a2aEndpoint || data.asset?.a2aEndpoint || `${PUBLIC_WEB_URL}/api/marketplace/a2a/agent-card/${asset.slug}`,
          a2aCard: data.a2aCard || data.asset?.a2aCard,
          reviews: data.reviews || data.asset?.reviews || []
        }
        setDetailAsset(merged)
      }
    } catch {
      // keep card preview data
    } finally {
      setDetailLoading(false)
    }
  }

  const handleInstall = async (
    asset: MarketplaceAsset,
    opts?: { downloadToken?: string; email?: string }
  ): Promise<boolean> => {
    setBusySlug(asset.slug)
    setNotice(null)
    try {
      const effEmail = (opts?.email ?? buyerEmail).trim()
      const resp = await bridgeFetch('/marketplace/install', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          slug: asset.slug,
          downloadToken: (opts?.downloadToken || '').trim(),
          buyerEmail: effEmail
        })
      })
      const data = (await resp.json()) as {
        ok?: boolean
        paymentRequired?: boolean
        checkoutUrl?: string
        nextAction?: string
        triggers?: string[]
        error?: string
      }
      if (resp.status === 403 || data.paymentRequired) {
        setBuyAsset(asset)
        setBuyEmailInput(effEmail)
        setCheckoutUrl(data.checkoutUrl || '')
        setBuyStatus(
          isEs
            ? 'Este activo es de pago. Completa el checkout seguro de Stripe o pega tu download_token / email comprado.'
            : 'This is a paid asset. Complete Stripe Checkout or paste your purchase download_token / email.'
        )
        return false
      }
      if (!resp.ok || !data.ok) {
        setNotice({ kind: 'err', text: data.error || `Error installing ${asset.slug}` })
        return false
      }
      setNotice({
        kind: 'ok',
        text:
          data.nextAction ||
          (isEs
            ? `Instalado '${getTitle(asset, true)}'. Usa ${getSlash(asset)} o ${getAtTrigger(asset)} en Guía Maestro.`
            : `Installed '${getTitle(asset, false)}'. Use ${getSlash(asset)} or ${getAtTrigger(asset)} in Master Guide.`)
      })
      await loadCatalog(effEmail)
      if (detailAsset?.slug === asset.slug) {
        setDetailAsset((prev) => (prev ? { ...prev, installed: true, owned: true } : prev))
      }
      return true
    } catch (err) {
      setNotice({ kind: 'err', text: err instanceof Error ? err.message : 'Install failed' })
      return false
    } finally {
      setBusySlug('')
    }
  }

  const handleUninstall = async (asset: MarketplaceAsset): Promise<void> => {
    setBusySlug(asset.slug)
    setNotice(null)
    try {
      const resp = await bridgeFetch('/marketplace/uninstall', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ slug: asset.slug })
      })
      const data = (await resp.json()) as { ok?: boolean; error?: string }
      if (!resp.ok || !data.ok) {
        setNotice({ kind: 'err', text: data.error || `Error uninstalling ${asset.slug}` })
      } else {
        setNotice({
          kind: 'warn',
          text: isEs ? `Desinstalado '${getTitle(asset, true)}' limpiamente.` : `Cleanly uninstalled '${getTitle(asset, false)}'.`
        })
        await loadCatalog()
        if (detailAsset?.slug === asset.slug) {
          setDetailAsset((prev) => (prev ? { ...prev, installed: false } : prev))
        }
      }
    } catch (err) {
      setNotice({ kind: 'err', text: err instanceof Error ? err.message : 'Uninstall failed' })
    } finally {
      setBusySlug('')
    }
  }

  const handleStartCheckout = async (): Promise<void> => {
    if (!buyAsset) return
    const cleanEmail = buyEmailInput.trim()
    if (!cleanEmail || !cleanEmail.includes('@')) {
      setBuyStatus(isEs ? 'Ingresa un correo electrónico válido.' : 'Enter a valid email address.')
      return
    }
    if (typeof window !== 'undefined') {
      window.localStorage.setItem(EMAIL_STORAGE_KEY, cleanEmail)
    }
    setBuyerEmail(cleanEmail)
    setCheckoutBusy(true)
    setBuyStatus('')
    try {
      const resp = await bridgeFetch('/marketplace/checkout', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          slug: buyAsset.slug,
          buyerEmail: cleanEmail,
          buyerName: buyName.trim()
        })
      })
      const data = (await resp.json()) as { ok?: boolean; checkoutUrl?: string; url?: string; error?: string }
      const url = data.checkoutUrl || data.url || ''
      if (resp.ok && data.ok && url) {
        setCheckoutUrl(url)
        window.open(url, '_blank', 'noopener,noreferrer')
        setBuyStatus(
          isEs
            ? 'Stripe Checkout abierto en tu navegador. Al finalizar el pago, haz clic en "Sincronizar e Instalar" o pega tu download_token.'
            : 'Stripe Checkout opened in your browser. After paying, click "Sync & Install" or paste your download_token.'
        )
      } else {
        setBuyStatus(data.error || (isEs ? 'No se pudo iniciar Stripe Checkout.' : 'Could not start Stripe Checkout.'))
      }
    } catch (err) {
      setBuyStatus(err instanceof Error ? err.message : 'Checkout request failed')
    } finally {
      setCheckoutBusy(false)
    }
  }

  const handleVerifyAndInstallPaid = async (): Promise<void> => {
    if (!buyAsset) return
    const cleanEmail = buyEmailInput.trim()
    if (cleanEmail && typeof window !== 'undefined') {
      window.localStorage.setItem(EMAIL_STORAGE_KEY, cleanEmail)
      setBuyerEmail(cleanEmail)
    }
    const ok = await handleInstall(buyAsset, {
      downloadToken: downloadTokenInput.trim(),
      email: cleanEmail
    })
    if (ok) {
      setBuyAsset(null)
      setDownloadTokenInput('')
      setCheckoutUrl('')
      setBuyStatus('')
    }
  }

  const categories: Array<{ id: AssetType; label: string; icon: React.ComponentType<{ className?: string }> }> = [
    { id: 'all', label: isEs ? 'Todos' : 'All', icon: Layers },
    { id: 'skill', label: 'Skills', icon: Sparkles },
    { id: 'plugin', label: 'Plugins', icon: Plug },
    { id: 'super_company', label: isEs ? 'Super Empresas' : 'Super Companies', icon: Building2 },
    { id: 'bot', label: 'Bots', icon: Bot },
    { id: 'cybersecurity', label: isEs ? 'Ciberseguridad' : 'Cybersecurity', icon: ShieldAlert },
    { id: 'research_lab', label: 'Research Labs', icon: Microscope },
    { id: 'playbook', label: 'Playbooks', icon: Package }
  ]

  const counts = useMemo(() => {
    return {
      all: items.length,
      free: items.filter((x) => getPriceCents(x) === 0).length,
      paid: items.filter((x) => getPriceCents(x) > 0).length,
      installed: items.filter((x) => Boolean(x.installed)).length
    }
  }, [items])

  const filteredItems = useMemo(() => {
    const q = query.trim().toLowerCase()
    return items.filter((item) => {
      const t = getAssetType(item)
      if (assetType !== 'all' && t !== assetType) return false
      const cents = getPriceCents(item)
      if (pricingTab === 'free' && cents > 0) return false
      if (pricingTab === 'paid' && cents <= 0) return false
      if (pricingTab === 'installed' && !item.installed) return false
      if (!q) return true
      const hay = [
        item.slug,
        getTitle(item, true),
        getTitle(item, false),
        getTagline(item, true),
        getTagline(item, false),
        getDescription(item, true),
        getSlash(item),
        getAtTrigger(item),
        getDevHandle(item),
        getDevName(item),
        t
      ]
        .join(' ')
        .toLowerCase()
      return hay.includes(q)
    })
  }, [items, assetType, pricingTab, query])

  const a2aSnippet = `curl -sS "${PUBLIC_WEB_URL}/.well-known/andromeda-marketplace.json"\n# MCP JSON-RPC (local /mcp):\n{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"andromeda_marketplace_discover","arguments":{"pricing":"free"}}}`

  return (
    <div className="space-y-4">
      {/* Top Banner: Publish & Earn 70% + A2A API */}
      <div className="rounded-xl border border-emerald-500/30 bg-gradient-to-r from-emerald-500/15 via-cyan-500/10 to-violet-500/15 p-4">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-2">
              <Store className="size-5 text-emerald-300" />
              <h3 className="text-base font-bold text-white">
                {isEs ? 'ANDROMEDA Certified Marketplace' : 'ANDROMEDA Certified Marketplace'}
              </h3>
              <span className="rounded-full border border-emerald-400/40 bg-emerald-500/20 px-2 py-0.5 text-[10px] font-bold text-emerald-200">
                ✓ 100% SAST Audited · Human + A2A
              </span>
              <span className="rounded-full border border-amber-400/40 bg-amber-500/15 px-2 py-0.5 text-[10px] font-bold text-amber-200">
                70% Creator Share
              </span>
            </div>
            <p className="text-xs text-slate-300">
              {isEs
                ? 'Instala en 1 clic Skills, Plugins, Super Empresas, Bots, Packs de Ciberseguridad, Research Labs y Playbooks verificados con firma criptográfica.'
                : '1-click install cryptographically certified Skills, Plugins, Super Companies, Bots, Cybersecurity Packs, Research Labs & Playbooks.'}
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => setShowA2aSnippet((v) => !v)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-cyan-400/40 bg-cyan-500/15 px-2.5 py-1.5 text-[11px] font-semibold text-cyan-200 transition hover:bg-cyan-500/25"
            >
              <Code2 className="size-3.5" />
              <span>A2A Agent API</span>
            </button>
            <a
              href={`${PUBLIC_WEB_URL}/creator`}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-400/50 bg-emerald-500/25 px-3 py-1.5 text-[11px] font-bold text-emerald-100 transition hover:bg-emerald-500/35"
            >
              <Sparkles className="size-3.5 text-amber-300" />
              <span>{isEs ? 'Publica tus herramientas y gana 70%' : 'Publish your tools & earn 70%'}</span>
              <ExternalLink className="size-3" />
            </a>
          </div>
        </div>

        {showA2aSnippet ? (
          <div className="mt-3 rounded-lg border border-cyan-500/30 bg-[#070b14] p-3">
            <div className="mb-1.5 flex items-center justify-between gap-2">
              <span className="text-[11px] font-semibold text-cyan-300">
                Agent-to-Agent Discovery + MCP Tools (`andromeda_marketplace_discover`, `andromeda_marketplace_install`)
              </span>
              <button
                type="button"
                onClick={() => copyText('a2a-banner', a2aSnippet)}
                className="inline-flex items-center gap-1 rounded border border-cyan-400/40 bg-cyan-500/15 px-2 py-0.5 text-[10px] font-semibold text-cyan-200 hover:bg-cyan-500/25"
              >
                {copiedKey === 'a2a-banner' ? <Check className="size-3" /> : <Copy className="size-3" />}
                <span>{copiedKey === 'a2a-banner' ? (isEs ? 'Copiado' : 'Copied') : isEs ? 'Copiar' : 'Copy'}</span>
              </button>
            </div>
            <pre className="overflow-x-auto whitespace-pre-wrap text-[10.5px] text-emerald-200">{a2aSnippet}</pre>
          </div>
        ) : null}
      </div>

      {/* Controls: Search + Pricing Tabs + Email Sync + Refresh */}
      <div className="flex flex-wrap items-center gap-2">
        <div className="relative min-w-[210px] flex-1">
          <Search className="pointer-events-none absolute left-2.5 top-2 size-3.5 text-slate-400" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder={
              isEs
                ? 'Buscar activo, /comando, @trigger o desarrollador...'
                : 'Search asset, /command, @trigger, or developer...'
            }
            className="w-full rounded-lg border border-white/15 bg-[#090d16] py-1.5 pl-8 pr-3 text-xs text-slate-100 placeholder:text-slate-500 focus:border-emerald-400 focus:outline-none"
          />
        </div>

        <div className="flex items-center gap-1 rounded-lg border border-white/15 bg-[#090d16] p-0.5 text-[11px]">
          {(
            [
              { id: 'all', label: `${isEs ? 'Todos' : 'All'} (${counts.all})` },
              { id: 'free', label: `${isEs ? 'Gratis' : 'Free'} (${counts.free})` },
              { id: 'paid', label: `${isEs ? 'De Pago' : 'Paid'} (${counts.paid})` },
              { id: 'installed', label: `${isEs ? 'Instalados' : 'Installed'} (${counts.installed})` }
            ] as Array<{ id: PricingTab; label: string }>
          ).map((t) => (
            <button
              key={t.id}
              type="button"
              onClick={() => setPricingTab(t.id)}
              className={`rounded-md px-2.5 py-1 font-semibold transition ${
                pricingTab === t.id
                  ? 'bg-emerald-500/25 text-emerald-200 ring-1 ring-emerald-400/40'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>

        <div className="flex items-center gap-1.5">
          <input
            type="email"
            value={buyerEmail}
            onChange={(e) => {
              setBuyerEmail(e.target.value)
              if (typeof window !== 'undefined') {
                window.localStorage.setItem(EMAIL_STORAGE_KEY, e.target.value)
              }
            }}
            placeholder={isEs ? 'Email de compras (opcional)' : 'Buyer email (sync owned)'}
            className="w-44 rounded-lg border border-white/15 bg-[#090d16] px-2.5 py-1.5 text-[11px] text-slate-100 placeholder:text-slate-500 focus:border-cyan-400 focus:outline-none"
          />
          <button
            type="button"
            onClick={() => void loadCatalog()}
            disabled={loading}
            className="inline-flex items-center gap-1 rounded-lg border border-white/15 bg-white/5 px-2.5 py-1.5 text-[11px] font-semibold text-slate-200 transition hover:bg-white/10 disabled:opacity-50"
            title={isEs ? 'Actualizar catálogo' : 'Refresh catalog'}
          >
            <RefreshCw className={`size-3.5 ${loading ? 'animate-spin' : ''}`} />
            <span>{isEs ? 'Actualizar' : 'Refresh'}</span>
          </button>
        </div>
      </div>

      {/* 7 Category Filter Pills */}
      <div className="flex flex-wrap gap-1.5">
        {categories.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            type="button"
            onClick={() => setAssetType(id)}
            className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-semibold transition ${
              assetType === id
                ? 'border-cyan-400/50 bg-cyan-500/20 text-cyan-200'
                : 'border-white/10 bg-[#0b1120] text-slate-400 hover:border-white/25 hover:text-slate-200'
            }`}
          >
            <Icon className="size-3" />
            <span>{label}</span>
          </button>
        ))}
      </div>

      {/* Status Notice */}
      {notice ? (
        <div
          className={`flex items-center justify-between gap-2 rounded-lg border px-3 py-2 text-xs ${
            notice.kind === 'ok'
              ? 'border-emerald-500/40 bg-emerald-500/15 text-emerald-200'
              : notice.kind === 'warn'
                ? 'border-amber-500/40 bg-amber-500/15 text-amber-200'
                : 'border-rose-500/40 bg-rose-500/15 text-rose-200'
          }`}
        >
          <span>{notice.text}</span>
          <div className="flex items-center gap-2">
            {notice.kind === 'ok' && onOpenTab ? (
              <button
                type="button"
                onClick={() => onOpenTab('guide')}
                className="inline-flex items-center gap-1 rounded bg-emerald-500/30 px-2 py-0.5 text-[11px] font-bold text-white hover:bg-emerald-500/40"
              >
                <Compass className="size-3" />
                <span>{isEs ? 'Probar en Guía Maestro' : 'Try in Master Guide'}</span>
              </button>
            ) : null}
            <button type="button" onClick={() => setNotice(null)} className="text-slate-300 hover:text-white">
              <X className="size-3.5" />
            </button>
          </div>
        </div>
      ) : null}

      {error ? (
        <div className="rounded-lg border border-rose-500/35 bg-rose-500/10 px-3 py-2 text-xs text-rose-200">
          {error}
        </div>
      ) : null}

      {/* Product Grid */}
      {loading && items.length === 0 ? (
        <div className="flex items-center justify-center gap-2 py-12 text-slate-400">
          <Loader2 className="size-4 animate-spin text-emerald-400" />
          <span>{isEs ? 'Cargando activos certificados...' : 'Loading certified assets...'}</span>
        </div>
      ) : filteredItems.length === 0 ? (
        <div className="rounded-xl border border-white/10 bg-[#0b1120] p-8 text-center text-slate-400">
          {isEs ? 'No hay activos que coincidan con los filtros.' : 'No certified assets match your filters.'}
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-3">
          {filteredItems.map((asset) => {
            const cents = getPriceCents(asset)
            const isFree = cents <= 0
            const isInstalled = Boolean(asset.installed)
            const isOwned = Boolean(asset.owned) || isFree
            const score = getSecurityScore(asset)
            const slash = getSlash(asset)
            const atTrig = getAtTrigger(asset)
            const devHandle = getDevHandle(asset)
            const devName = getDevName(asset)
            const isBusy = busySlug === asset.slug
            const typeLabel = getAssetType(asset).replace('_', ' ')

            return (
              <div
                key={asset.slug}
                className="flex flex-col justify-between rounded-xl border border-white/10 bg-[#0b1120] p-3.5 transition hover:border-emerald-400/35"
              >
                <div className="space-y-2">
                  {/* Top Badges */}
                  <div className="flex flex-wrap items-center justify-between gap-1.5">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span className="inline-flex items-center gap-1 rounded-full border border-emerald-400/40 bg-emerald-500/15 px-2 py-0.5 text-[10px] font-bold text-emerald-300">
                        <ShieldCheck className="size-3" />
                        <span>✓ Certified</span>
                      </span>
                      <span className="rounded-full border border-cyan-400/30 bg-cyan-500/10 px-2 py-0.5 text-[10px] font-semibold text-cyan-200">
                        SAST {score}/100
                      </span>
                      <span className="rounded-full border border-white/10 bg-white/5 px-2 py-0.5 text-[10px] font-medium uppercase text-slate-300">
                        {typeLabel}
                      </span>
                    </div>
                    <span
                      className={`rounded-md px-2 py-0.5 text-[11px] font-extrabold ${
                        isFree
                          ? 'bg-emerald-500/20 text-emerald-300'
                          : isOwned
                            ? 'bg-cyan-500/20 text-cyan-200'
                            : 'bg-amber-500/20 text-amber-200'
                      }`}
                    >
                      {formatPrice(cents, isEs)}
                    </span>
                  </div>

                  {/* Title & Tagline */}
                  <div>
                    <h4 className="text-[13px] font-bold text-white">{getTitle(asset, isEs)}</h4>
                    <p className="mt-0.5 line-clamp-2 text-[11px] text-slate-300">
                      {getTagline(asset, isEs) || getDescription(asset, isEs)}
                    </p>
                  </div>

                  {/* Developer link */}
                  <div className="flex items-center justify-between text-[10.5px] text-slate-400">
                    <a
                      href={`${PUBLIC_WEB_URL}/dev/${encodeURIComponent(devHandle)}`}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1 text-cyan-300 hover:underline"
                    >
                      <span>{devName}</span>
                      <ExternalLink className="size-2.5" />
                    </a>
                    <span>v{asset.version || '1.0.0'}</span>
                  </div>

                  {/* /cmd & @trigger pills */}
                  <div className="flex flex-wrap items-center gap-1.5 pt-0.5">
                    <button
                      type="button"
                      onClick={() => copyText(`slash-${asset.slug}`, slash)}
                      className="inline-flex items-center gap-1 rounded border border-indigo-400/30 bg-indigo-500/15 px-1.5 py-0.5 font-mono text-[10.5px] text-indigo-200 hover:bg-indigo-500/25"
                      title={isEs ? 'Copiar comando' : 'Copy command'}
                    >
                      <Terminal className="size-2.5" />
                      <span>{slash}</span>
                      {copiedKey === `slash-${asset.slug}` ? <Check className="size-2.5 text-emerald-300" /> : null}
                    </button>
                    <button
                      type="button"
                      onClick={() => copyText(`at-${asset.slug}`, atTrig)}
                      className="inline-flex items-center gap-1 rounded border border-violet-400/30 bg-violet-500/15 px-1.5 py-0.5 font-mono text-[10.5px] text-violet-200 hover:bg-violet-500/25"
                      title={isEs ? 'Copiar trigger' : 'Copy trigger'}
                    >
                      <span>{atTrig}</span>
                      {copiedKey === `at-${asset.slug}` ? <Check className="size-2.5 text-emerald-300" /> : null}
                    </button>
                    {isInstalled ? (
                      <span className="inline-flex items-center gap-1 rounded border border-emerald-400/40 bg-emerald-500/20 px-1.5 py-0.5 text-[10px] font-bold text-emerald-200">
                        <CheckCircle2 className="size-2.5" />
                        <span>{isEs ? 'Instalado' : 'Installed'}</span>
                      </span>
                    ) : null}
                  </div>
                </div>

                {/* Action Footer */}
                <div className="mt-3 flex flex-wrap items-center gap-1.5 border-t border-white/10 pt-2.5">
                  <button
                    type="button"
                    onClick={() => void openDetailDrawer(asset)}
                    className="inline-flex items-center gap-1 rounded-lg border border-white/15 bg-white/5 px-2.5 py-1 text-[11px] font-semibold text-slate-200 transition hover:bg-white/10"
                  >
                    <BookOpen className="size-3 text-cyan-300" />
                    <span>{isEs ? 'Ver Paso a Paso' : 'Step-by-Step'}</span>
                  </button>

                  {isInstalled ? (
                    <>
                      {onOpenTab ? (
                        <button
                          type="button"
                          onClick={() => onOpenTab('guide')}
                          className="inline-flex flex-1 items-center justify-center gap-1 rounded-lg border border-cyan-400/40 bg-cyan-500/20 px-2.5 py-1 text-[11px] font-bold text-cyan-100 transition hover:bg-cyan-500/30"
                        >
                          <Compass className="size-3" />
                          <span>{isEs ? 'Probar en Guía Maestro' : 'Try in Guide'}</span>
                        </button>
                      ) : null}
                      <button
                        type="button"
                        disabled={isBusy}
                        onClick={() => void handleUninstall(asset)}
                        className="inline-flex items-center gap-1 rounded-lg border border-rose-500/35 bg-rose-500/15 px-2 py-1 text-[11px] font-semibold text-rose-200 transition hover:bg-rose-500/25 disabled:opacity-50"
                        title={isEs ? 'Desinstalar' : 'Uninstall'}
                      >
                        {isBusy ? <Loader2 className="size-3 animate-spin" /> : <Trash2 className="size-3" />}
                        <span>{isEs ? 'Desinstalar' : 'Uninstall'}</span>
                      </button>
                    </>
                  ) : isOwned ? (
                    <button
                      type="button"
                      disabled={isBusy}
                      onClick={() => void handleInstall(asset)}
                      className="inline-flex flex-1 items-center justify-center gap-1 rounded-lg border border-emerald-400/50 bg-emerald-500/25 px-2.5 py-1 text-[11px] font-bold text-emerald-100 transition hover:bg-emerald-500/35 disabled:opacity-50"
                    >
                      {isBusy ? <Loader2 className="size-3 animate-spin" /> : <Download className="size-3" />}
                      <span>{isEs ? 'Instalar en 1 clic' : '1-Click Install'}</span>
                    </button>
                  ) : (
                    <button
                      type="button"
                      disabled={isBusy}
                      onClick={() => {
                        setBuyAsset(asset)
                        setBuyEmailInput(buyerEmail)
                        setCheckoutUrl('')
                        setDownloadTokenInput('')
                        setBuyStatus('')
                      }}
                      className="inline-flex flex-1 items-center justify-center gap-1 rounded-lg border border-amber-400/50 bg-amber-500/20 px-2.5 py-1 text-[11px] font-bold text-amber-100 transition hover:bg-amber-500/30 disabled:opacity-50"
                    >
                      <CreditCard className="size-3" />
                      <span>
                        {isEs ? `Comprar (${formatPrice(cents, true)})` : `Buy (${formatPrice(cents, false)})`}
                      </span>
                    </button>
                  )}
                </div>
              </div>
            )
          })}
        </div>
      )}

      {/* Step-by-Step Drawer / Overlay */}
      {detailAsset ? (
        <div className="fixed inset-0 z-[10001] flex justify-end bg-black/60 backdrop-blur-xs">
          <div className="flex h-full w-full max-w-xl flex-col border-l border-white/15 bg-[#080d18] text-slate-100 shadow-2xl">
            <div className="flex items-start justify-between gap-2 border-b border-white/10 p-4">
              <div>
                <div className="flex flex-wrap items-center gap-1.5">
                  <span className="inline-flex items-center gap-1 rounded-full border border-emerald-400/40 bg-emerald-500/15 px-2 py-0.5 text-[10px] font-bold text-emerald-300">
                    <ShieldCheck className="size-3" /> ✓ Certified
                  </span>
                  <span className="rounded-full border border-cyan-400/30 bg-cyan-500/10 px-2 py-0.5 text-[10px] font-semibold text-cyan-200">
                    SAST {getSecurityScore(detailAsset)}/100
                  </span>
                  <span className="rounded-full border border-amber-400/30 bg-amber-500/15 px-2 py-0.5 text-[10px] font-bold text-amber-200">
                    {formatPrice(getPriceCents(detailAsset), isEs)}
                  </span>
                </div>
                <h3 className="mt-1.5 text-base font-bold text-white">{getTitle(detailAsset, isEs)}</h3>
                <p className="text-xs text-slate-300">{getDescription(detailAsset, isEs) || getTagline(detailAsset, isEs)}</p>
              </div>
              <button
                type="button"
                onClick={() => setDetailAsset(null)}
                className="rounded-md p-1 text-slate-400 hover:bg-white/10 hover:text-white"
              >
                <X className="size-4" />
              </button>
            </div>

            <div className="flex-1 space-y-4 overflow-y-auto p-4 text-xs">
              {detailLoading ? (
                <div className="flex items-center gap-2 text-slate-400">
                  <Loader2 className="size-3.5 animate-spin text-cyan-300" />
                  <span>{isEs ? 'Cargando guía completa y reporte SAST...' : 'Loading full guide & SAST report...'}</span>
                </div>
              ) : null}

              {/* Triggers */}
              <div className="rounded-lg border border-white/10 bg-[#0d1424] p-3">
                <div className="mb-1.5 text-[11px] font-bold text-slate-200">
                  {isEs ? 'Comandos de Invocación (/ y @)' : 'Invocation Triggers (/ & @)'}
                </div>
                <div className="flex flex-wrap gap-2">
                  {[getSlash(detailAsset), getAtTrigger(detailAsset)].map((trig) => (
                    <button
                      key={trig}
                      type="button"
                      onClick={() => copyText(`drawer-${trig}`, trig)}
                      className="inline-flex items-center gap-1.5 rounded-md border border-indigo-400/35 bg-indigo-500/15 px-2.5 py-1 font-mono text-[11px] text-indigo-200 hover:bg-indigo-500/25"
                    >
                      <span>{trig}</span>
                      {copiedKey === `drawer-${trig}` ? <Check className="size-3 text-emerald-300" /> : <Copy className="size-3" />}
                    </button>
                  ))}
                </div>
              </div>

              {/* Numbered Step-by-Step Guide */}
              <div className="rounded-lg border border-emerald-500/25 bg-[#0d1424] p-3">
                <div className="mb-2 flex items-center gap-1.5 text-[11px] font-bold text-emerald-300">
                  <BookOpen className="size-3.5" />
                  <span>{isEs ? 'Guía Paso a Paso' : 'Step-by-Step Guide'}</span>
                </div>
                <ol className="space-y-2">
                  {(getSteps(detailAsset, isEs).length > 0
                    ? getSteps(detailAsset, isEs)
                    : [
                        isEs ? 'Haz clic en Instalar en 1 clic para verificar SHA-256 y firma.' : 'Click 1-Click Install to verify SHA-256 and signature.',
                        isEs ? `Abre Guía Maestro o cualquier Bot y escribe ${getSlash(detailAsset)}.` : `Open Master Guide or any Bot and type ${getSlash(detailAsset)}.`
                      ]
                  ).map((step, idx) => (
                    <li key={idx} className="flex items-start gap-2.5">
                      <span className="flex size-5 shrink-0 items-center justify-center rounded-full bg-emerald-500/25 text-[10px] font-bold text-emerald-200">
                        {idx + 1}
                      </span>
                      <span className="text-slate-200">{step}</span>
                    </li>
                  ))}
                </ol>
              </div>

              {/* Copyable Example Prompts */}
              {getPrompts(detailAsset).length > 0 ? (
                <div className="rounded-lg border border-cyan-500/25 bg-[#0d1424] p-3">
                  <div className="mb-2 text-[11px] font-bold text-cyan-300">
                    {isEs ? 'Prompts de Ejemplo (Copiar y Pegar)' : 'Copyable Example Prompts'}
                  </div>
                  <div className="space-y-1.5">
                    {getPrompts(detailAsset).map((pr, idx) => (
                      <div
                        key={idx}
                        className="flex items-center justify-between gap-2 rounded-md border border-white/10 bg-[#070b14] px-2.5 py-2"
                      >
                        <code className="text-[11px] text-slate-200">{pr}</code>
                        <button
                          type="button"
                          onClick={() => copyText(`prompt-${idx}`, pr)}
                          className="shrink-0 rounded border border-cyan-400/35 bg-cyan-500/15 px-2 py-0.5 text-[10px] font-semibold text-cyan-200 hover:bg-cyan-500/25"
                        >
                          {copiedKey === `prompt-${idx}` ? (isEs ? 'Copiado' : 'Copied') : isEs ? 'Copiar' : 'Copy'}
                        </button>
                      </div>
                    ))}
                  </div>
                </div>
              ) : null}

              {/* Declared Permissions */}
              {Array.isArray(detailAsset.permissions) && detailAsset.permissions.length > 0 ? (
                <div className="rounded-lg border border-white/10 bg-[#0d1424] p-3">
                  <div className="mb-1.5 flex items-center gap-1.5 text-[11px] font-bold text-amber-200">
                    <Lock className="size-3.5" />
                    <span>{isEs ? 'Permisos Declarados' : 'Declared Permissions'}</span>
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {detailAsset.permissions.map((perm) => (
                      <span
                        key={perm}
                        className="rounded border border-amber-400/30 bg-amber-500/10 px-2 py-0.5 font-mono text-[10px] text-amber-200"
                      >
                        {perm}
                      </span>
                    ))}
                  </div>
                </div>
              ) : null}

              {/* A2A Endpoint */}
              <div className="rounded-lg border border-violet-500/25 bg-[#0d1424] p-3">
                <div className="mb-1.5 flex items-center justify-between">
                  <span className="text-[11px] font-bold text-violet-300">A2A Agent Card Endpoint</span>
                  <button
                    type="button"
                    onClick={() =>
                      copyText(
                        'a2a-ep',
                        detailAsset.a2aEndpoint || `${PUBLIC_WEB_URL}/api/marketplace/a2a/agent-card/${detailAsset.slug}`
                      )
                    }
                    className="inline-flex items-center gap-1 rounded border border-violet-400/40 bg-violet-500/15 px-2 py-0.5 text-[10px] text-violet-200"
                  >
                    {copiedKey === 'a2a-ep' ? <Check className="size-3" /> : <Copy className="size-3" />}
                    <span>{copiedKey === 'a2a-ep' ? 'OK' : isEs ? 'Copiar URL' : 'Copy URL'}</span>
                  </button>
                </div>
                <code className="block break-all rounded bg-[#070b14] p-2 text-[10.5px] text-violet-200">
                  {detailAsset.a2aEndpoint || `${PUBLIC_WEB_URL}/api/marketplace/a2a/agent-card/${detailAsset.slug}`}
                </code>
              </div>
            </div>

            {/* Drawer Footer */}
            <div className="flex flex-wrap items-center justify-between gap-2 border-t border-white/10 p-3.5">
              <a
                href={`${PUBLIC_WEB_URL}/marketplace/${encodeURIComponent(detailAsset.slug)}`}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1 text-[11px] font-semibold text-cyan-300 hover:underline"
              >
                <span>{isEs ? 'Abrir en Web' : 'Open on Web'}</span>
                <ExternalLink className="size-3" />
              </a>
              <div className="flex items-center gap-2">
                {onOpenTab ? (
                  <button
                    type="button"
                    onClick={() => {
                      setDetailAsset(null)
                      onOpenTab('guide')
                    }}
                    className="inline-flex items-center gap-1 rounded-lg border border-cyan-400/40 bg-cyan-500/20 px-3 py-1.5 text-[11px] font-bold text-cyan-100 hover:bg-cyan-500/30"
                  >
                    <Compass className="size-3.5" />
                    <span>{isEs ? 'Probar en Guía Maestro' : 'Try in Master Guide'}</span>
                  </button>
                ) : null}
                {detailAsset.installed ? (
                  <button
                    type="button"
                    onClick={() => void handleUninstall(detailAsset)}
                    className="inline-flex items-center gap-1 rounded-lg border border-rose-500/40 bg-rose-500/15 px-3 py-1.5 text-[11px] font-bold text-rose-200 hover:bg-rose-500/25"
                  >
                    <Trash2 className="size-3.5" />
                    <span>{isEs ? 'Desinstalar' : 'Uninstall'}</span>
                  </button>
                ) : getPriceCents(detailAsset) === 0 || detailAsset.owned ? (
                  <button
                    type="button"
                    disabled={busySlug === detailAsset.slug}
                    onClick={() => void handleInstall(detailAsset)}
                    className="inline-flex items-center gap-1 rounded-lg border border-emerald-400/50 bg-emerald-500/25 px-3 py-1.5 text-[11px] font-bold text-emerald-100 hover:bg-emerald-500/35"
                  >
                    <Download className="size-3.5" />
                    <span>{isEs ? 'Instalar en 1 clic' : '1-Click Install'}</span>
                  </button>
                ) : (
                  <button
                    type="button"
                    onClick={() => {
                      setBuyAsset(detailAsset)
                      setBuyEmailInput(buyerEmail)
                      setDetailAsset(null)
                    }}
                    className="inline-flex items-center gap-1 rounded-lg border border-amber-400/50 bg-amber-500/20 px-3 py-1.5 text-[11px] font-bold text-amber-100 hover:bg-amber-500/30"
                  >
                    <CreditCard className="size-3.5" />
                    <span>{isEs ? `Comprar (${formatPrice(getPriceCents(detailAsset), true)})` : `Buy (${formatPrice(getPriceCents(detailAsset), false)})`}</span>
                  </button>
                )}
              </div>
            </div>
          </div>
        </div>
      ) : null}

      {/* Stripe Checkout + Entitlement Sync Modal */}
      {buyAsset ? (
        <div className="fixed inset-0 z-[10002] flex items-center justify-center bg-black/70 p-4 backdrop-blur-xs">
          <div className="w-full max-w-md rounded-xl border border-amber-400/35 bg-[#090f1d] p-4 text-xs text-slate-100 shadow-2xl">
            <div className="flex items-start justify-between gap-2">
              <div>
                <h4 className="text-sm font-bold text-white">
                  {isEs ? 'Compra Segura con Stripe' : 'Secure Stripe Checkout'}
                </h4>
                <p className="mt-0.5 text-[11px] text-slate-300">
                  {getTitle(buyAsset, isEs)} ·{' '}
                  <strong className="text-amber-300">{formatPrice(getPriceCents(buyAsset), isEs)}</strong>
                </p>
              </div>
              <button
                type="button"
                onClick={() => setBuyAsset(null)}
                className="rounded p-1 text-slate-400 hover:bg-white/10 hover:text-white"
              >
                <X className="size-4" />
              </button>
            </div>

            <div className="mt-3 space-y-2.5">
              <div>
                <label className="mb-1 block text-[11px] font-semibold text-slate-300">
                  {isEs ? 'Correo electrónico del comprador *' : 'Buyer Email *'}
                </label>
                <input
                  type="email"
                  value={buyEmailInput}
                  onChange={(e) => setBuyEmailInput(e.target.value)}
                  placeholder="you@company.com"
                  className="w-full rounded-lg border border-white/15 bg-[#050811] px-2.5 py-1.5 text-xs text-white focus:border-amber-400 focus:outline-none"
                />
              </div>
              <div>
                <label className="mb-1 block text-[11px] font-semibold text-slate-300">
                  {isEs ? 'Nombre (opcional)' : 'Name (optional)'}
                </label>
                <input
                  type="text"
                  value={buyName}
                  onChange={(e) => setBuyName(e.target.value)}
                  placeholder={isEs ? 'Tu nombre o empresa' : 'Your name or company'}
                  className="w-full rounded-lg border border-white/15 bg-[#050811] px-2.5 py-1.5 text-xs text-white focus:border-amber-400 focus:outline-none"
                />
              </div>
              <button
                type="button"
                disabled={checkoutBusy}
                onClick={() => void handleStartCheckout()}
                className="inline-flex w-full items-center justify-center gap-1.5 rounded-lg border border-amber-400/50 bg-amber-500/25 px-3 py-2 text-xs font-bold text-amber-100 hover:bg-amber-500/35 disabled:opacity-50"
              >
                {checkoutBusy ? <Loader2 className="size-3.5 animate-spin" /> : <CreditCard className="size-3.5" />}
                <span>
                  {isEs
                    ? `Abrir Stripe Checkout (${formatPrice(getPriceCents(buyAsset), true)})`
                    : `Open Stripe Checkout (${formatPrice(getPriceCents(buyAsset), false)})`}
                </span>
              </button>

              {checkoutUrl ? (
                <a
                  href={checkoutUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="block truncate text-center text-[11px] text-cyan-300 hover:underline"
                >
                  {checkoutUrl}
                </a>
              ) : null}

              <div className="border-t border-white/10 pt-2.5">
                <label className="mb-1 flex items-center gap-1 text-[11px] font-semibold text-emerald-300">
                  <KeyRound className="size-3" />
                  <span>
                    {isEs
                      ? '¿Ya compraste? Pega tu download_token o sincroniza con tu email:'
                      : 'Already purchased? Paste your download_token or sync by email:'}
                  </span>
                </label>
                <div className="flex gap-1.5">
                  <input
                    type="text"
                    value={downloadTokenInput}
                    onChange={(e) => setDownloadTokenInput(e.target.value)}
                    placeholder="dl_..."
                    className="flex-1 rounded-lg border border-white/15 bg-[#050811] px-2.5 py-1.5 font-mono text-[11px] text-white focus:border-emerald-400 focus:outline-none"
                  />
                  <button
                    type="button"
                    disabled={busySlug === buyAsset.slug}
                    onClick={() => void handleVerifyAndInstallPaid()}
                    className="inline-flex items-center gap-1 rounded-lg border border-emerald-400/50 bg-emerald-500/25 px-3 py-1.5 text-[11px] font-bold text-emerald-100 hover:bg-emerald-500/35 disabled:opacity-50"
                  >
                    {busySlug === buyAsset.slug ? <Loader2 className="size-3 animate-spin" /> : <Download className="size-3" />}
                    <span>{isEs ? 'Sincronizar e Instalar' : 'Sync & Install'}</span>
                  </button>
                </div>
              </div>

              {buyStatus ? <p className="text-[11px] text-amber-200">{buyStatus}</p> : null}
            </div>
          </div>
        </div>
      ) : null}
    </div>
  )
}
