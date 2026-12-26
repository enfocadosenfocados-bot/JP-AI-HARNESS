import { useCallback, useEffect, useState } from 'react'
import { toast } from 'sonner'
import { AndromedaHubItemCard, type HubItem } from './AndromedaHubItemCard'
import { AndromedaHubPublishForm, type HubCategory } from './AndromedaHubPublishForm'

const BRIDGE_URL = 'http://127.0.0.1:4849'

type HubCounts = {
  all: number
  skills: number
  plugins: number
  installed: number
  available: number
}

type TypeFilter = 'all' | 'skill' | 'plugin' | 'installed' | 'available'

export function AndromedaPluginsSkillsHub(): React.JSX.Element {
  const [items, setItems] = useState<HubItem[]>([])
  const [categories, setCategories] = useState<HubCategory[]>([])
  const [counts, setCounts] = useState<HubCounts>({
    all: 0,
    skills: 0,
    plugins: 0,
    installed: 0,
    available: 0
  })
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [typeFilter, setTypeFilter] = useState<TypeFilter>('all')
  const [categoryFilter, setCategoryFilter] = useState<string>('all')
  const [search, setSearch] = useState('')
  const [busySlug, setBusySlug] = useState<string | null>(null)
  const [publishOpen, setPublishOpen] = useState(false)
  const [testInput, setTestInput] = useState('')
  const [testResult, setTestResult] = useState<string | null>(null)

  const loadCatalog = useCallback(async (): Promise<void> => {
    setLoading(true)
    setError(null)
    try {
      const params = new URLSearchParams()
      if (typeFilter === 'skill' || typeFilter === 'plugin') {
        params.set('kind', typeFilter)
      } else if (typeFilter === 'installed') {
        params.set('installed', 'true')
      } else if (typeFilter === 'available') {
        params.set('installed', 'false')
      }
      if (categoryFilter && categoryFilter !== 'all') {
        params.set('category', categoryFilter)
      }
      if (search.trim()) {
        params.set('q', search.trim())
      }
      const res = await fetch(`${BRIDGE_URL}/hub/items?${params.toString()}`)
      const data = await res.json()
      if (!data.ok) {
        throw new Error(data.error || 'Error cargando catálogo')
      }
      setItems(data.items || [])
      setCategories(data.categories || [])
      if (data.counts) {
        setCounts(data.counts)
      }
    } catch (err) {
      setError(
        err instanceof Error ? err.message : 'No se pudo conectar al puente (127.0.0.1:4849)'
      )
    } finally {
      setLoading(false)
    }
  }, [typeFilter, categoryFilter, search])

  useEffect(() => {
    void loadCatalog()
  }, [loadCatalog])

  const handleInstall = async (slug: string): Promise<void> => {
    setBusySlug(slug)
    try {
      const res = await fetch(`${BRIDGE_URL}/hub/install`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ slug })
      })
      const data = await res.json()
      if (!data.ok) {
        toast.error(data.error || 'No se pudo instalar')
      } else {
        toast.success(data.message || `Instalado: /${slug} y @${slug}`)
        await loadCatalog()
      }
    } catch {
      toast.error('Error conectando con el puente local')
    } finally {
      setBusySlug(null)
    }
  }

  const handleUninstall = async (slug: string): Promise<void> => {
    setBusySlug(slug)
    try {
      const res = await fetch(`${BRIDGE_URL}/hub/uninstall`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ slug })
      })
      const data = await res.json()
      if (data.ok) {
        toast.success(`Desinstalado: ${slug}`)
        await loadCatalog()
      } else {
        toast.error(data.error || 'No se pudo desinstalar')
      }
    } catch {
      toast.error('Error conectando con el puente local')
    } finally {
      setBusySlug(null)
    }
  }

  const handleTestResolve = async (): Promise<void> => {
    if (!testInput.trim()) {
      return
    }
    try {
      const res = await fetch(`${BRIDGE_URL}/hub/resolve-command`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: testInput })
      })
      const data = await res.json()
      if (data.matched && data.matched.length > 0) {
        const names = data.matched
          .map(
            (m: { name: string; slashCommand: string; matchedVia: string }) =>
              `${m.name} (${m.slashCommand} · ${m.matchedVia})`
          )
          .join(', ')
        setTestResult(`✅ Activadas automáticamente: ${names}`)
      } else {
        setTestResult('ℹ️ Ninguna skill o plugin instalado coincidió con ese texto.')
      }
    } catch {
      setTestResult('❌ Error probando el resolver.')
    }
  }

  const copyCommand = (cmd: string): void => {
    void navigator.clipboard?.writeText(cmd)
    toast.success(`Copiado ${cmd} — pégalo en cualquier bot o Super Empresa`)
  }

  return (
    <div className="flex flex-col gap-4 rounded-xl border border-border bg-card/60 p-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-base font-semibold text-foreground">
            Andromeda Hub · Plugins &amp; Skills por Categoría
          </h3>
          <p className="text-xs text-muted-foreground">
            Publica y descarga Skills o Plugins. Todo lo instalado queda activo automáticamente en
            tus Bots y Super Empresas con{' '}
            <code className="rounded bg-muted px-1 py-0.5 text-[11px]">/comando</code> o{' '}
            <code className="rounded bg-muted px-1 py-0.5 text-[11px]">@mención</code>.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => void loadCatalog()}
            className="rounded-lg border border-border bg-background px-3 py-1.5 text-xs font-medium hover:bg-muted"
          >
            Actualizar
          </button>
          <button
            type="button"
            onClick={() => setPublishOpen((v) => !v)}
            className="rounded-lg bg-primary px-3 py-1.5 text-xs font-semibold text-primary-foreground hover:opacity-90"
          >
            {publishOpen ? 'Cerrar formulario' : '+ Publicar Skill / Plugin'}
          </button>
        </div>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-1 rounded-lg bg-muted/60 p-1 text-xs">
          {(
            [
              ['all', `Todos (${counts.all})`],
              ['skill', `Skills (${counts.skills})`],
              ['plugin', `Plugins (${counts.plugins})`],
              ['installed', `Instalados (${counts.installed})`],
              ['available', `Disponibles (${counts.available})`]
            ] as const
          ).map(([key, label]) => (
            <button
              key={key}
              type="button"
              onClick={() => setTypeFilter(key)}
              className={`rounded-md px-2.5 py-1 font-medium transition ${
                typeFilter === key
                  ? 'bg-background text-foreground shadow-sm'
                  : 'text-muted-foreground hover:text-foreground'
              }`}
            >
              {label}
            </button>
          ))}
        </div>

        <input
          type="text"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Buscar por nombre, categoría, /comando o @tag..."
          className="w-full max-w-xs rounded-lg border border-border bg-background px-3 py-1.5 text-xs text-foreground outline-none focus:border-primary"
        />
      </div>

      <div className="flex flex-wrap items-center gap-1.5">
        <button
          type="button"
          onClick={() => setCategoryFilter('all')}
          className={`rounded-full border px-2.5 py-1 text-[11px] font-medium transition ${
            categoryFilter === 'all'
              ? 'border-primary bg-primary/15 text-primary'
              : 'border-border bg-background text-muted-foreground hover:text-foreground'
          }`}
        >
          Todas las categorías
        </button>
        {categories.map((cat) => (
          <button
            key={cat.id}
            type="button"
            onClick={() => setCategoryFilter(cat.id)}
            className={`rounded-full border px-2.5 py-1 text-[11px] font-medium transition ${
              categoryFilter === cat.id
                ? 'border-primary bg-primary/15 text-primary'
                : 'border-border bg-background text-muted-foreground hover:text-foreground'
            }`}
          >
            {cat.label}
          </button>
        ))}
      </div>

      {publishOpen && (
        <AndromedaHubPublishForm
          categories={categories}
          onPublished={async () => {
            setPublishOpen(false)
            await loadCatalog()
          }}
        />
      )}

      <div className="flex flex-wrap items-center gap-2 rounded-lg border border-border/70 bg-background/50 p-2.5 text-xs">
        <span className="font-medium text-muted-foreground">Probar invocación en Bots:</span>
        <input
          type="text"
          value={testInput}
          onChange={(e) => setTestInput(e.target.value)}
          placeholder="Ej: Usa /web-builder y @hormozi para mejorar mi landing"
          className="min-w-[240px] flex-1 rounded-md border border-border bg-background px-2.5 py-1 text-xs"
        />
        <button
          type="button"
          onClick={() => void handleTestResolve()}
          className="rounded-md border border-border bg-muted px-2.5 py-1 text-xs font-medium hover:bg-muted/80"
        >
          Probar / y @
        </button>
        {testResult && <span className="w-full text-[11px] text-foreground">{testResult}</span>}
      </div>

      {error && (
        <div className="rounded-lg border border-destructive/40 bg-destructive/10 p-3 text-xs text-destructive">
          {error}
        </div>
      )}

      {loading ? (
        <div className="py-6 text-center text-xs text-muted-foreground">
          Cargando catálogo de Plugins &amp; Skills...
        </div>
      ) : items.length === 0 ? (
        <div className="py-6 text-center text-xs text-muted-foreground">
          No hay resultados para ese filtro.
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
          {items.map((item) => (
            <AndromedaHubItemCard
              key={`${item.kind}-${item.slug}`}
              item={item}
              busy={busySlug === item.slug}
              onCopy={copyCommand}
              onInstall={(slug) => void handleInstall(slug)}
              onUninstall={(slug) => void handleUninstall(slug)}
            />
          ))}
        </div>
      )}
    </div>
  )
}
