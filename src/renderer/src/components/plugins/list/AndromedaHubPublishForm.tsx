import { useState } from 'react'
import { toast } from 'sonner'

const BRIDGE_URL = 'http://127.0.0.1:4849'

export type HubCategory = {
  id: string
  label: string
  icon: string
}

type PublishFormProps = {
  categories: HubCategory[]
  onPublished: () => Promise<void>
}

export function AndromedaHubPublishForm({
  categories,
  onPublished
}: PublishFormProps): React.JSX.Element {
  const [pubKind, setPubKind] = useState<'skill' | 'plugin'>('skill')
  const [pubName, setPubName] = useState('')
  const [pubCategory, setPubCategory] = useState('web-design')
  const [pubAliases, setPubAliases] = useState('')
  const [pubRepo, setPubRepo] = useState('')
  const [pubDescription, setPubDescription] = useState('')
  const [pubContent, setPubContent] = useState('')
  const [pubInstallNow, setPubInstallNow] = useState(true)
  const [publishing, setPublishing] = useState(false)

  const handlePublish = async (e: React.FormEvent): Promise<void> => {
    e.preventDefault()
    if (!pubName.trim()) {
      toast.error('Escribe un nombre para publicar')
      return
    }
    setPublishing(true)
    try {
      const aliases = pubAliases
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean)
      const res = await fetch(`${BRIDGE_URL}/hub/publish`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: pubName.trim(),
          kind: pubKind,
          category: pubCategory,
          description: pubDescription.trim(),
          content: pubContent.trim(),
          sourceRepo: pubRepo.trim(),
          aliases,
          installNow: pubInstallNow
        })
      })
      const data = await res.json()
      if (!data.ok) {
        toast.error(data.error || 'Error publicando')
      } else {
        toast.success(
          `Publicado ${data.item?.slashCommand || ''} · Disponible para bots y empresas${data.webSynced ? ' (+ sincronizado en Marketplace Web)' : ''}`
        )
        setPubName('')
        setPubAliases('')
        setPubRepo('')
        setPubDescription('')
        setPubContent('')
        await onPublished()
      }
    } catch {
      toast.error('Error al publicar en el puente local')
    } finally {
      setPublishing(false)
    }
  }

  return (
    <form
      onSubmit={(e) => void handlePublish(e)}
      className="grid grid-cols-1 gap-3 rounded-xl border border-primary/30 bg-background/80 p-4 md:grid-cols-2"
    >
      <div className="md:col-span-2 flex items-center justify-between">
        <h4 className="text-sm font-semibold">Publicar nueva Skill o Plugin en Andromeda Hub</h4>
        <span className="text-[11px] text-muted-foreground">
          Se registra localmente y se sincroniza con andromeda-web (:4880)
        </span>
      </div>
      <label className="flex flex-col gap-1 text-xs">
        <span className="font-medium">Tipo</span>
        <select
          value={pubKind}
          onChange={(e) => setPubKind(e.target.value as 'skill' | 'plugin')}
          className="rounded-lg border border-border bg-background px-2.5 py-1.5 text-xs"
        >
          <option value="skill">Skill (SKILL.md para Bots y Empresas)</option>
          <option value="plugin">Plugin (Micro-App / Herramienta HTML/API)</option>
        </select>
      </label>
      <label className="flex flex-col gap-1 text-xs">
        <span className="font-medium">Categoría</span>
        <select
          value={pubCategory}
          onChange={(e) => setPubCategory(e.target.value)}
          className="rounded-lg border border-border bg-background px-2.5 py-1.5 text-xs"
        >
          {categories.map((c) => (
            <option key={c.id} value={c.id}>
              {c.label}
            </option>
          ))}
        </select>
      </label>
      <label className="flex flex-col gap-1 text-xs">
        <span className="font-medium">Nombre</span>
        <input
          type="text"
          required
          value={pubName}
          onChange={(e) => setPubName(e.target.value)}
          placeholder="Ej: SEO Technical Auditor"
          className="rounded-lg border border-border bg-background px-2.5 py-1.5 text-xs"
        />
      </label>
      <label className="flex flex-col gap-1 text-xs">
        <span className="font-medium">Alias de comando (separados por coma)</span>
        <input
          type="text"
          value={pubAliases}
          onChange={(e) => setPubAliases(e.target.value)}
          placeholder="Ej: seo, audit-seo"
          className="rounded-lg border border-border bg-background px-2.5 py-1.5 text-xs"
        />
      </label>
      <label className="md:col-span-2 flex flex-col gap-1 text-xs">
        <span className="font-medium">Descripción corta</span>
        <input
          type="text"
          value={pubDescription}
          onChange={(e) => setPubDescription(e.target.value)}
          placeholder="Qué hace esta skill o plugin cuando un bot la invoca..."
          className="rounded-lg border border-border bg-background px-2.5 py-1.5 text-xs"
        />
      </label>
      <label className="md:col-span-2 flex flex-col gap-1 text-xs">
        <span className="font-medium">Repositorio GitHub (opcional)</span>
        <input
          type="text"
          value={pubRepo}
          onChange={(e) => setPubRepo(e.target.value)}
          placeholder="https://github.com/usuario/repo"
          className="rounded-lg border border-border bg-background px-2.5 py-1.5 text-xs"
        />
      </label>
      <label className="md:col-span-2 flex flex-col gap-1 text-xs">
        <span className="font-medium">
          {pubKind === 'skill'
            ? 'Contenido SKILL.md (instrucciones para el agente)'
            : 'HTML/JS del Plugin'}
        </span>
        <textarea
          rows={4}
          value={pubContent}
          onChange={(e) => setPubContent(e.target.value)}
          placeholder={
            pubKind === 'skill'
              ? '# Instrucciones\n1. Analiza el objetivo...\n2. Entrega resultados accionables...'
              : '<!doctype html><html><body>...</body></html>'
          }
          className="rounded-lg border border-border bg-background p-2.5 font-mono text-xs"
        />
      </label>
      <div className="md:col-span-2 flex items-center justify-between">
        <label className="flex items-center gap-2 text-xs">
          <input
            type="checkbox"
            checked={pubInstallNow}
            onChange={(e) => setPubInstallNow(e.target.checked)}
          />
          <span>Instalar inmediatamente y activar en Bots / Super Empresas</span>
        </label>
        <button
          type="submit"
          disabled={publishing}
          className="rounded-lg bg-primary px-4 py-1.5 text-xs font-semibold text-primary-foreground hover:opacity-90 disabled:opacity-50"
        >
          {publishing ? 'Publicando...' : 'Publicar ahora'}
        </button>
      </div>
    </form>
  )
}
