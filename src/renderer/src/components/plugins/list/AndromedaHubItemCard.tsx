const BRIDGE_URL = 'http://127.0.0.1:4849'

export type HubItem = {
  slug: string
  kind: 'skill' | 'plugin'
  name: string
  category: string
  categoryLabel: string
  description: string
  aliases: string[]
  slashCommand: string
  mentionTag: string
  triggers: string[]
  author: string
  sourceRepo: string
  version: string
  priceUsd: number
  installed: boolean
  published: boolean
  downloads: number
  downloadUrl: string
}

type CardProps = {
  item: HubItem
  busy: boolean
  onCopy: (cmd: string) => void
  onInstall: (slug: string) => void
  onUninstall: (slug: string) => void
}

export function AndromedaHubItemCard({
  item,
  busy,
  onCopy,
  onInstall,
  onUninstall
}: CardProps): React.JSX.Element {
  return (
    <div className="flex flex-col justify-between gap-2.5 rounded-xl border border-border bg-background/80 p-3.5 transition hover:border-primary/40">
      <div className="flex flex-col gap-1.5">
        <div className="flex items-start justify-between gap-2">
          <div className="flex flex-wrap items-center gap-1.5">
            <span
              className={`rounded-md px-1.5 py-0.5 text-[10px] font-bold uppercase ${
                item.kind === 'skill'
                  ? 'bg-emerald-500/15 text-emerald-500'
                  : 'bg-sky-500/15 text-sky-500'
              }`}
            >
              {item.kind}
            </span>
            <span className="rounded-md bg-muted px-1.5 py-0.5 text-[10px] font-medium text-muted-foreground">
              {item.categoryLabel}
            </span>
          </div>
          <span
            className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
              item.installed
                ? 'bg-emerald-500/15 text-emerald-500'
                : 'bg-amber-500/15 text-amber-500'
            }`}
          >
            {item.installed ? 'Instalado' : 'Disponible'}
          </span>
        </div>

        <div className="text-sm font-semibold text-foreground">{item.name}</div>
        <p className="text-xs leading-relaxed text-muted-foreground">{item.description}</p>

        <div className="mt-1 flex flex-wrap items-center gap-1.5">
          <button
            type="button"
            onClick={() => onCopy(item.slashCommand)}
            className="rounded bg-muted px-1.5 py-0.5 font-mono text-[11px] text-foreground hover:bg-primary/20"
            title="Clic para copiar comando slash"
          >
            {item.slashCommand}
          </button>
          <button
            type="button"
            onClick={() => onCopy(item.mentionTag)}
            className="rounded bg-muted px-1.5 py-0.5 font-mono text-[11px] text-foreground hover:bg-primary/20"
            title="Clic para copiar mención @"
          >
            {item.mentionTag}
          </button>
          {item.aliases.slice(0, 2).map((al) => (
            <button
              key={al}
              type="button"
              onClick={() => onCopy(`/${al}`)}
              className="rounded bg-muted/60 px-1.5 py-0.5 font-mono text-[10px] text-muted-foreground hover:text-foreground"
            >
              /{al}
            </button>
          ))}
        </div>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-2 border-t border-border/60 pt-2.5 text-[11px]">
        <span className="text-muted-foreground">
          {item.author}
          {item.sourceRepo ? (
            <>
              {' · '}
              <a
                href={item.sourceRepo}
                target="_blank"
                rel="noreferrer"
                className="underline hover:text-foreground"
              >
                GitHub
              </a>
            </>
          ) : null}
        </span>

        <div className="flex items-center gap-1.5">
          <a
            href={`${BRIDGE_URL}${item.downloadUrl}`}
            target="_blank"
            rel="noreferrer"
            className="rounded-md border border-border px-2 py-1 text-[11px] font-medium hover:bg-muted"
          >
            Descargar
          </a>
          {item.installed ? (
            <button
              type="button"
              disabled={busy}
              onClick={() => onUninstall(item.slug)}
              className="rounded-md border border-destructive/40 px-2 py-1 text-[11px] font-medium text-destructive hover:bg-destructive/10 disabled:opacity-50"
            >
              {busy ? '...' : 'Quitar'}
            </button>
          ) : (
            <button
              type="button"
              disabled={busy}
              onClick={() => onInstall(item.slug)}
              className="rounded-md bg-primary px-2.5 py-1 text-[11px] font-semibold text-primary-foreground hover:opacity-90 disabled:opacity-50"
            >
              {busy ? 'Instalando...' : 'Instalar'}
            </button>
          )}
        </div>
      </div>
    </div>
  )
}
