import React from 'react'
import { BookOpen, Building2, Compass, Cpu, Globe, KeyRound, Microscope, Plug, Rocket, Settings2, ShieldAlert, ShieldCheck, Smartphone, Store } from 'lucide-react'
import { ANDROMEDA_LANGUAGES, type AndromedaLang, useAndromedaI18n } from '@/i18n/andromeda-i18n'
import { FreefallWindowsButton } from '../native-chat/composer/controls/FreefallWindowsButton'
import { AndromedaLogo } from './AndromedaBrand'

export function AndromedaTopBar(): React.JSX.Element {
  const { lang, tA, setGlobalLanguage } = useAndromedaI18n()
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
        <span className="hidden rounded-full border border-emerald-400/30 bg-emerald-500/10 px-2 py-0.5 text-[10px] font-semibold text-emerald-300 2xl:inline">
          Rust + lean-ctx + Blood Browser
        </span>
      </div>

      <nav className="flex items-center gap-1.5">
        <button
          type="button"
          onClick={() => openTab('guide')}
          className="flex items-center gap-1 rounded-md border border-cyan-400/50 bg-gradient-to-r from-cyan-500/20 to-emerald-500/20 px-2 py-1 text-[11px] font-bold text-cyan-200 transition hover:from-cyan-500/30 hover:to-emerald-500/30"
          title={tA('nav.guide')}
        >
          <Compass className="size-3.5 text-cyan-300" />
          <span>{tA('nav.guide')}</span>
        </button>
        <button
          type="button"
          onClick={() => openTab('practical-guide')}
          className="inline-flex items-center gap-1 rounded-md border border-emerald-400/35 bg-emerald-500/10 px-2 py-1 text-[11px] font-semibold text-emerald-300 transition hover:bg-emerald-500/20"
          title={tA('nav.practicalGuide')}
        >
          <BookOpen className="size-3" />
          <span>{tA('nav.practicalGuide')}</span>
        </button>
        <button
          type="button"
          onClick={() => openTab('marketplace')}
          className="inline-flex items-center gap-1 rounded-md border border-amber-400/45 bg-gradient-to-r from-emerald-500/20 to-amber-500/20 px-2 py-1 text-[11px] font-bold text-amber-200 transition hover:from-emerald-500/30 hover:to-amber-500/30"
          title={tA('nav.marketplace')}
        >
          <Store className="size-3.5 text-emerald-300" />
          <span>{tA('nav.marketplace')}</span>
        </button>
        <button
          type="button"
          onClick={() => openTab('app-factory')}
          className="inline-flex items-center gap-1 rounded-md border border-violet-400/35 bg-violet-500/10 px-2 py-1 text-[11px] font-semibold text-violet-200 transition hover:bg-violet-500/20"
          title={tA('nav.appFactory')}
        >
          <Smartphone className="size-3.5 text-violet-300" />
          <span>{tA('nav.appFactory')}</span>
        </button>
        <button
          type="button"
          onClick={() => openTab('openmodel-ollama')}
          className="flex items-center gap-1 rounded-md border border-teal-400/45 bg-teal-500/15 px-2 py-1 text-[11px] font-bold text-teal-200 transition hover:bg-teal-500/25"
          title={tA('nav.openmodel')}
        >
          <Cpu className="size-3.5 text-teal-300" />
          <span className="hidden md:inline">{tA('nav.openmodel')}</span>
        </button>
        <button
          type="button"
          onClick={() => openTab('mcp-connectors')}
          className="flex items-center gap-1 rounded-md border border-indigo-400/45 bg-indigo-500/15 px-2 py-1 text-[11px] font-bold text-indigo-200 transition hover:bg-indigo-500/25"
          title={tA('nav.mcp')}
        >
          <Plug className="size-3.5 text-indigo-300" />
          <span className="hidden md:inline">{tA('nav.mcp')}</span>
        </button>
        <button
          type="button"
          onClick={() => openTab('super-company')}
          className="flex items-center gap-1 rounded-md border border-emerald-500/30 bg-emerald-500/10 px-2 py-1 text-[11px] font-medium text-emerald-200 transition hover:bg-emerald-500/20"
          title={tA('nav.superCompany')}
        >
          <Rocket className="size-3" />
          <span className="hidden lg:inline">{tA('nav.superCompany')}</span>
        </button>
        <button
          type="button"
          onClick={() => openTab('research-lab')}
          className="flex items-center gap-1 rounded-md border border-cyan-500/35 bg-cyan-500/15 px-2 py-1 text-[11px] font-medium text-cyan-200 transition hover:bg-cyan-500/25"
          title={tA('nav.research')}
        >
          <Microscope className="size-3 text-cyan-300" />
          <span className="hidden xl:inline">{tA('nav.research')}</span>
        </button>
        <button
          type="button"
          onClick={() => openTab('cybersecurity-lab')}
          className="flex items-center gap-1 rounded-md border border-amber-500/35 bg-amber-500/15 px-2 py-1 text-[11px] font-medium text-amber-200 transition hover:bg-amber-500/25"
          title={tA('nav.cyber')}
        >
          <ShieldAlert className="size-3 text-amber-300" />
          <span className="hidden xl:inline">{tA('nav.cyber')}</span>
        </button>
        <button
          type="button"
          onClick={() => openTab('setup-auto')}
          className="flex items-center gap-1 rounded-md border border-sky-500/30 bg-sky-500/10 px-2 py-1 text-[11px] font-medium text-sky-200 transition hover:bg-sky-500/20"
          title={tA('nav.setup')}
        >
          <Settings2 className="size-3" />
          <span className="hidden 2xl:inline">{tA('nav.setup')}</span>
        </button>
        <button
          type="button"
          onClick={() => openTab('enterprise')}
          className="flex items-center gap-1 rounded-md border border-violet-500/30 bg-violet-500/10 px-2 py-1 text-[11px] font-medium text-violet-200 transition hover:bg-violet-500/20"
          title={tA('nav.enterprise')}
        >
          <Building2 className="size-3" />
          <span className="hidden 2xl:inline">{tA('nav.enterprise')}</span>
        </button>
        <button
          type="button"
          onClick={() => openTab('security')}
          className="flex items-center gap-1 rounded-md border border-white/15 bg-white/5 px-2 py-1 text-[11px] font-medium text-slate-200 transition hover:bg-white/10"
          title={tA('nav.appsec')}
        >
          <ShieldCheck className="size-3 text-emerald-300" />
          <span className="hidden 2xl:inline">{tA('nav.appsec')}</span>
        </button>
        <button
          type="button"
          onClick={() => openTab('enterprise')}
          className="flex items-center gap-1 rounded-md border border-amber-400/30 bg-amber-500/10 px-2 py-1 text-[11px] font-medium text-amber-200 transition hover:bg-amber-500/20"
          title={tA('nav.plan')}
        >
          <KeyRound className="size-3" />
          <span className="hidden lg:inline">{tA('nav.plan')}</span>
        </button>

        {/* 1-Click Global Language Switcher */}
        <button
          type="button"
          onClick={() => openTab('enterprise')}
          className="flex items-center gap-1 rounded-md border border-emerald-500/40 bg-emerald-500/15 px-2 py-0.5 text-[10.5px] font-semibold text-emerald-200 transition hover:bg-emerald-500/25"
          title="App Móvil PWA & Código QR"
        >
          <Smartphone className="size-3" />
          <span className="hidden lg:inline">Móvil QR</span>
        </button>

        <label
          className="flex items-center gap-1 rounded-md border border-sky-400/40 bg-sky-500/15 px-1.5 py-0.5 text-[11px] text-sky-100 transition hover:bg-sky-500/25"
          title="Change full harness language"
        >
          <Globe className="size-3 text-sky-300" />
          <select
            value={lang}
            onChange={(e) => void setGlobalLanguage(e.target.value as AndromedaLang)}
            aria-label="Global Language"
            className="cursor-pointer bg-transparent text-[11px] font-bold text-sky-100 outline-none"
          >
            {ANDROMEDA_LANGUAGES.map((l) => (
              <option key={l.code} value={l.code} className="bg-[#0b1120] text-white">
                {l.short} · {l.label}
              </option>
            ))}
          </select>
        </label>

        <div className="hidden">
          <FreefallWindowsButton listenGlobalEvent />
        </div>
      </nav>
    </header>
  )
}
