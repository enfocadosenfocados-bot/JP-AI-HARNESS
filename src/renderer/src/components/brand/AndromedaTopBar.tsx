import React from 'react'
import { Building2, Compass, Cpu, KeyRound, Microscope, Plug, Rocket, Settings2, ShieldAlert, ShieldCheck } from 'lucide-react'
import { FreefallWindowsButton } from '../native-chat/composer/controls/FreefallWindowsButton'
import { AndromedaLogo } from './AndromedaBrand'

export function AndromedaTopBar(): React.JSX.Element {
  const openTab = (tabId: string): void => {
    window.dispatchEvent(new CustomEvent('andromeda:open-tab', { detail: tabId }))
  }

  return (
    <header
      className="andromeda-topbar flex h-9 shrink-0 select-none items-center justify-between px-3 text-xs text-slate-200"
      data-andromeda-topbar="true"
    >
      <div className="flex items-center gap-2">
        <AndromedaLogo className="size-4 shrink-0" />
        <span className="andromeda-display bg-gradient-to-r from-sky-300 via-emerald-300 to-indigo-300 bg-clip-text text-[13px] font-bold tracking-wider text-transparent">
          ANDROMEDA OS
        </span>
        <span className="hidden rounded-full border border-emerald-400/30 bg-emerald-500/10 px-2 py-0.5 text-[10px] font-semibold text-emerald-300 md:inline">
          🦀 Rust + ⚡ lean-ctx
        </span>
      </div>

      <nav className="flex items-center gap-1.5">
        <button
          type="button"
          onClick={() => openTab('guide')}
          className="flex items-center gap-1 rounded-md border border-cyan-400/50 bg-gradient-to-r from-cyan-500/20 to-emerald-500/20 px-2.5 py-1 text-[11px] font-bold text-cyan-200 transition hover:from-cyan-500/30 hover:to-emerald-500/30"
          title="Guía Maestro Autónomo — Te entrevista, arma el plan y ejecuta todas las herramientas"
        >
          <Compass className="size-3.5 text-cyan-300" />
          <span>Guía Maestro</span>
        </button>
        <button
          type="button"
          onClick={() => openTab('openmodel-ollama')}
          className="flex items-center gap-1 rounded-md border border-teal-400/45 bg-teal-500/15 px-2.5 py-1 text-[11px] font-bold text-teal-200 transition hover:bg-teal-500/25"
          title="OpenModel & Ollama — Router freellmapi/auto-free (0 MB) y descarga de modelos locales compatibles con tu PC"
        >
          <Cpu className="size-3.5 text-teal-300" />
          <span className="hidden md:inline">OpenModel</span>
        </button>
        <button
          type="button"
          onClick={() => openTab('mcp-connectors')}
          className="flex items-center gap-1 rounded-md border border-indigo-400/45 bg-indigo-500/15 px-2.5 py-1 text-[11px] font-bold text-indigo-200 transition hover:bg-indigo-500/25"
          title="Conectores MCP & APIs — Estilo Claude Desktop + Servidor MCP HTTP + API OpenAI-compatible"
        >
          <Plug className="size-3.5 text-indigo-300" />
          <span className="hidden md:inline">MCP &amp; APIs</span>
        </button>
        <button
          type="button"
          onClick={() => openTab('super-company')}
          className="flex items-center gap-1 rounded-md border border-emerald-500/30 bg-emerald-500/10 px-2 py-1 text-[11px] font-medium text-emerald-200 transition hover:bg-emerald-500/20"
        >
          <Rocket className="size-3" />
          <span className="hidden sm:inline">Super Empresa</span>
        </button>
        <button
          type="button"
          onClick={() => openTab('research-lab')}
          className="flex items-center gap-1 rounded-md border border-cyan-500/35 bg-cyan-500/15 px-2 py-1 text-[11px] font-medium text-cyan-200 transition hover:bg-cyan-500/25"
          title="Research & Investigation — Ciencia global multi-país (PubMed, ClinicalTrials, OpenAlex CN/EU/US, arXiv, Baidu, Blood Browser)"
        >
          <Microscope className="size-3 text-cyan-300" />
          <span className="hidden xl:inline">Research</span>
        </button>
        <button
          type="button"
          onClick={() => openTab('cybersecurity-lab')}
          className="flex items-center gap-1 rounded-md border border-amber-500/35 bg-amber-500/15 px-2 py-1 text-[11px] font-medium text-amber-200 transition hover:bg-amber-500/25"
          title="Cybersecurity & Hacking — Equipos defensivos, repos GitHub y Ollama local uncensored"
        >
          <ShieldAlert className="size-3 text-amber-300" />
          <span className="hidden xl:inline">Cyber Lab</span>
        </button>
        <button
          type="button"
          onClick={() => openTab('setup-auto')}
          className="flex items-center gap-1 rounded-md border border-sky-500/30 bg-sky-500/10 px-2 py-1 text-[11px] font-medium text-sky-200 transition hover:bg-sky-500/20"
        >
          <Settings2 className="size-3" />
          <span className="hidden lg:inline">Setup Auto</span>
        </button>
        <button
          type="button"
          onClick={() => openTab('enterprise')}
          className="flex items-center gap-1 rounded-md border border-violet-500/30 bg-violet-500/10 px-2 py-1 text-[11px] font-medium text-violet-200 transition hover:bg-violet-500/20"
        >
          <Building2 className="size-3" />
          <span className="hidden lg:inline">Enterprise</span>
        </button>
        <button
          type="button"
          onClick={() => openTab('security')}
          className="flex items-center gap-1 rounded-md border border-white/15 bg-white/5 px-2 py-1 text-[11px] font-medium text-slate-200 transition hover:bg-white/10"
        >
          <ShieldCheck className="size-3 text-emerald-300" />
          <span className="hidden 2xl:inline">AppSec</span>
        </button>
        <button
          type="button"
          onClick={() => openTab('enterprise')}
          className="flex items-center gap-1 rounded-md border border-amber-400/30 bg-amber-500/10 px-2 py-1 text-[11px] font-medium text-amber-200 transition hover:bg-amber-500/20"
          title="Activar licencia o ver tu plan de Andromeda"
        >
          <KeyRound className="size-3" />
          <span className="hidden lg:inline">Mi Plan</span>
        </button>
        <div className="hidden">
          <FreefallWindowsButton />
        </div>
      </nav>
    </header>
  )
}
